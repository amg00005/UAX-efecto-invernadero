"""Bucle de control del modo BÚSQUEDA autónoma (explorar, esquivar, inspeccionar, avisar).

Un solo comando: explora buscando basura, esquiva obstáculos con ultrasonido filtrado + cámara
+ grises, y ante un residuo para, inspecciona (modelo local + API en un hilo), anota la incidencia
con foto, informe, ubicación, zona y responsables, espera el «aviso recibido» de la app (con tiempo
máximo) y sigue. Todo movimiento pasa por el StopArbiter y el supervisor, que se comprueban al
principio del ciclo y justo antes de mover. REGLA DE SEGURIDAD: ni la API ni el veredicto
``keep_moving`` pueden desbloquear nada; solo pueden AÑADIR una esquiva. El camino de parada
(árbitro, supervisor, precipicio, BLOQUEADO) nunca los consulta.
"""

from __future__ import annotations

import math
import time
from collections import deque
from collections.abc import Callable
from dataclasses import replace
from typing import Any

from robotica.explore import (A_ADVANCE, A_BACK, A_TURN, RESIDUE_CANDIDATE, S_DODGE, S_END, ExploreCommand, ExploreInputs,
                              Explorer)
from robotica.floor_hazard import HazardLevel
from robotica.obstacle_fusion import ObstacleView, RangeFilter, fuse
from robotica.search_inspect import InspectOutcome
from robotica.search_memory import MotionGuard, ObstacleMemory
from robotica.search_nav import NavAssist, NavSignals
from robotica.search_state import map_pose
from robotica.search_types import (MAX_BACK_SPEED, MAX_FORWARD_SPEED, MAX_STEER_DEG, RESIDUE_AHEAD_CM,
                                    SearchConfig, SearchHooks, SearchStats, _LoopWatchdog, search_explore_config)
from robotica.stop_arbiter import StopArbiter, StopSource

__all__ = ["MAX_BACK_SPEED", "MAX_FORWARD_SPEED", "SearchConfig", "SearchHooks", "SearchRunner", "SearchStats",
           "search_explore_config"]
STOP_ATTEMPTS = 3  # como la misión: el primer intento puede fallar por un bus ocupado
STOP_RETRY_PAUSE_S = 0.02


class SearchRunner:
    def __init__(self, config: SearchConfig, hooks: SearchHooks, arbiter: StopArbiter, *,
                 clock: Callable[[], float] = time.monotonic, wait: Callable[[float], None] = time.sleep,
                 rng: Any = None) -> None:
        self._cfg, self._h, self._arbiter, self._clock, self._wait = config, hooks, arbiter, clock, wait
        explore = replace(config.explore, inspect_max_s=max(config.explore.inspect_max_s, 20.0))
        self._explorer = Explorer(explore, rng=rng)
        self._range = RangeFilter(monotonic=clock)
        self._pending: str | None = None
        self._post_residue: str | None = None
        self._force_dodge = False
        self._known: list[tuple[float, float]] = []
        self._incident_xy: list[tuple[float, float]] = []
        self._incident_times: deque[float] = deque()
        self._last_ack_poll = self._last_sup_poll = float("-inf")
        self._last_steer: float | None = None
        self._last_aim: tuple[float, float] | None = None
        self._guard_blocked = False
        self._guard = MotionGuard(ObstacleMemory())
        self._nav = NavAssist(config.nav, log=hooks.log) if config.nav.enabled else None
        self._maneuver: tuple[str, str] | None = None
        self._applied_pct = 0.0  # velocidad aplicada en el ciclo anterior (%), para el monitor de progreso
        self._nav_extra: dict[str, Any] = {}
        self._degraded_logged = False
        self.stop_confirmed = True
        self._cliff_failures = 0
        self._halted = False
        self._link_seen = False
        self.stats = SearchStats()
        self.outcome = "NOT_STARTED"
        self._watchdog = _LoopWatchdog(config.watchdog_s, self._watchdog_fired)
        setter = getattr(self._h.inspector, "set_suppress", None)
        if setter is not None:
            setter(self._suppress_incident)  # la política vive aquí

    # ---- ciclo de vida ----
    def run(self) -> str:
        try:
            self._start()
            self.outcome = self._loop()
        except Exception as error:  # noqa: BLE001 - cualquier fallo: parada enclavada
            self.outcome = self._fail(f"{type(error).__name__}: {str(error)[:80]}")
        finally:
            self._shutdown()
        return self.outcome

    def emergency_stop(self) -> bool:
        """Para los motores YA (hasta STOP_ATTEMPTS intentos); True si se confirmó. Lo llaman las señales."""
        for attempt in range(STOP_ATTEMPTS):
            try:
                self._h.drive.stop()
                self.stop_confirmed = True
                return True
            except Exception as error:  # noqa: BLE001
                self._h.log(f"AVISO: fallo al parar (intento {attempt + 1}): {type(error).__name__}")
                if attempt + 1 < STOP_ATTEMPTS:
                    time.sleep(STOP_RETRY_PAUSE_S)
        self.stop_confirmed = False
        return False

    def _start(self) -> None:
        h = self._h
        if h.perception.calibrate():
            h.log("visión calibrada con el suelo libre actual")
        if h.set_armed:
            h.set_armed(True)
        self._watchdog.start()
        h.state_writer.publish(self._pose(), "ARRANCANDO", None, force=True)

    def _shutdown(self) -> None:
        self._watchdog.stop()
        self.emergency_stop()  # motores primero
        for step in (lambda: self._h.steering.center(), lambda: self._h.set_armed and self._h.set_armed(False)):
            try:
                step()
            except Exception as error:  # noqa: BLE001
                self._h.log(f"AVISO al cerrar: {type(error).__name__}")
        self._h.state_writer.publish(self._pose(), "PARADO", self._pending, force=True,
                                         extra=self._nav_extra)

    # ---- bucle ----
    def _loop(self) -> str:
        n = 0
        while True:
            began = self._clock()
            self._watchdog.touch()
            if self._stop_requested(began):
                return self._halt()
            if self._h.on_cycle:
                self._h.on_cycle()
            cmd = self._cycle(began, n)
            if cmd.action == S_END:
                return self._finish(cmd)
            self._apply(cmd)
            n += 1
            self._wait(max(0.0, self._cfg.period_s - (self._clock() - began)))

    def _stop_requested(self, now: float) -> bool:
        h = self._h
        if self._arbiter():
            return True
        if h.beat_control:
            h.beat_control()
        if h.notify_watchdog:
            h.notify_watchdog()
        if h.supervisor_ready and now - self._last_sup_poll >= self._cfg.supervisor_poll_s:
            self._last_sup_poll = now
            ready, why = h.supervisor_ready()
            if not ready:
                self._arbiter.request(StopSource.SUPERVISOR, why)
        self._check_link()
        return self._arbiter()

    def _check_link(self) -> None:
        age = self._h.link_age() if self._h.link_age else None
        if age is not None:
            self._link_seen = True
        if self._link_seen and (age is None or age > self._cfg.link_timeout_s):
            self._arbiter.request(StopSource.LINK_LOST, "latido del panel perdido")

    def _halt(self) -> str:
        self.emergency_stop()
        if not self._halted:
            self._halted = True
            self._say("PARADA")
        latched = self._arbiter.latched
        return f"STOPPED:{latched.source.value if latched else 'DESCONOCIDO'}"

    def _fail(self, reason: str) -> str:
        self.emergency_stop()
        self._arbiter.request(StopSource.INTERNAL_ERROR, reason)
        self._h.log(f"FALLO: {reason}: parada enclavada")
        if not self._halted:
            self._halted = True
            self._say("PARADA")
        return f"ERROR:{reason}"

    def _watchdog_fired(self) -> None:
        self.emergency_stop()
        self._arbiter.request(StopSource.INTERNAL_ERROR, "WATCHDOG_BUCLE")

    def _finish(self, cmd: ExploreCommand) -> str:
        self.emergency_stop()
        if cmd.speech:
            self._say(cmd.speech)
        deadline = self._clock() + 30.0
        while self._h.inspector.busy and self._clock() < deadline and not self._arbiter():
            self._watchdog.touch()  # esperar la inspección no es un bucle colgado
            outcome = self._h.inspector.poll()
            if outcome is not None:
                self._handle_outcome(outcome, self._pose())
            self._wait(self._cfg.period_s)
        return f"FIN:{cmd.reason}"

    # ---- un ciclo ----
    def _cycle(self, now: float, n: int) -> ExploreCommand:
        h, pose = self._h, self._pose()
        est = self._range.update(self._safe_distance())
        seen = h.perception.update(n)
        view = fuse(est, seen.vision, self._cliff_state(), stop_cm=self._cfg.stop_cm, slow_cm=self._cfg.slow_cm,
                    vision_stop_score=self._cfg.vision_stop_score)
        self._poll_ack(now)
        outcome = h.inspector.poll()
        if outcome is not None:
            self._handle_outcome(outcome, pose)
        self._guard.memory.observe(now, pose, view.distance_cm, seen.vision, self._pan())
        signals = self._nav_signals(now, pose, est, seen, view)
        cmd = self._explorer_step(now, view, seen.candidate, pose, signals)
        self._after_command(cmd, view, pose)
        self._track_maneuver(cmd)
        cmd = self._guard.review(now, pose, cmd)
        self._applied_pct = self._applied_percent(cmd)
        self._publish(cmd, view, seen.vision, pose, now)
        return cmd

    # ---- navegación (mapa, progreso, lado libre, frontera, ultrasonido degradado) ----
    def _nav_signals(self, now: float, pose: tuple[float, float, float], est: Any, seen: Any, view: ObstacleView
                     ) -> NavSignals:
        """Señales para el Explorer. Nunca lanza: sin información (None/False) si algo falla."""
        nav = self._cfg.nav
        blocked = (self._guard.consecutive_stops >= nav.guard_block_cycles
                   or self._guard.consecutive_vetoes >= nav.guard_veto_cycles)
        if blocked:
            self._guard.reset_vetoes()
            self.stats.guard_blocks += 1
        self._guard_blocked = blocked
        if self._nav is None:
            return NavSignals()
        signals = self._nav.observe(
            now, pose, distance_cm=view.distance_cm, quality=view.range_quality, invalid_streak=est.invalid_streak,
            vision=seen.vision, frame=getattr(seen, "frame", None), applied_speed_pct=self._applied_pct,
            memory_points=lambda: self._guard.memory.points(now))
        self.stats.nav_errors, self.stats.max_nav_cost_s = self._nav.errors, self._nav.max_cost_s
        self.stats.degraded_cycles += 1 if signals.range_degraded else 0
        self._note_degraded(signals.range_degraded)
        return signals

    def _note_degraded(self, degraded: bool) -> None:
        if degraded != self._degraded_logged:  # sin evento de voz adecuado en voice.py: solo registro
            self._degraded_logged = degraded
            self._h.log("ultrasonido poco fiable: la visión manda, más lento" if degraded
                        else "ultrasonido recuperado")

    def _track_maneuver(self, cmd: ExploreCommand) -> None:
        key = (cmd.state, cmd.action)
        if key != self._maneuver:
            self._maneuver = key
            if self._nav is not None:
                self._nav.reset_progress()

    def _applied_percent(self, cmd: ExploreCommand) -> float:
        if cmd.action != A_ADVANCE or cmd.speed <= 0:
            return 0.0
        return 100.0 * min(MAX_FORWARD_SPEED, max(self._cfg.min_drive, cmd.speed))

    def _explorer_step(self, now: float, view: ObstacleView, candidate: bool, pose: tuple[float, float, float],
                       signals: NavSignals = NavSignals()) -> ExploreCommand:
        residue = self._post_residue
        self._post_residue = None
        if self._h.inspector.busy:
            residue = RESIDUE_CANDIDATE
        elif residue is None and candidate and not self._near_known(pose):
            residue = RESIDUE_CANDIDATE
        forced = self._force_dodge and self._pending is None and not self._h.inspector.busy
        cmd = self._explorer.step(ExploreInputs(
            now, view, residue, self._pending is not None, None, forced, stuck_hint=signals.stuck_hint,
            guard_blocked=self._guard_blocked, free_side=signals.free_side,
            preferred_heading_deg=signals.preferred_heading_deg, range_degraded=signals.range_degraded))
        if forced and cmd.state == S_DODGE:
            self._force_dodge = False  # la esquiva pedida ya empezó (solo se AÑADE; nunca desbloquea)
        return cmd

    def _after_command(self, cmd: ExploreCommand, view: ObstacleView, pose: tuple[float, float, float]) -> None:
        stats = self.stats
        stats.cycles += 1
        stats.states[cmd.state] = stats.states.get(cmd.state, 0) + 1
        if cmd.speech in ("OBSTACULO", "PRECIPICIO"):
            stats.dodges += 1
        if cmd.speech == "ATASCADO":
            stats.unstuck += 1
        stats.recoveries = max(stats.recoveries, cmd.recoveries)
        if cmd.clear_memory:  # paso «olvidar» de la recuperación: fuera la memoria cercana (y los vetos acumulados)
            forgotten = self._guard.memory.forget_near(pose, self._cfg.nav.forget_radius_cm)
            self._guard.reset_vetoes()
            self._h.log(f"recuperación: olvido {forgotten} puntos de memoria cercana")
        if cmd.reason.startswith("SIN_AVISO"):
            self._h.log("sin 'aviso recibido' a tiempo: sigo buscando")
            self._pending = None
        if cmd.speech == "INSPECCIONANDO" and not self._h.inspector.busy:
            self.emergency_stop()
            self._say("INSPECCIONANDO")
            self._h.inspector.start(self._h.perception.fresh_frame(), pose, distance_cm=view.distance_cm,
                                    floor_doubt=view.cliff is not None)
        elif cmd.speech and cmd.speech not in ("INSPECCIONANDO", "FIN"):
            self._say(cmd.speech)

    def _safe_distance(self) -> float | None:
        try:
            value = self._h.read_distance()
        except Exception as error:  # noqa: BLE001 - un eco roto es un dato inválido, no una parada
            self._h.log(f"aviso: fallo leyendo el ultrasonido ({type(error).__name__})")
            return None
        return value

    def _cliff_state(self) -> str | None:
        h = self._h
        if h.read_grayscale is None or h.cliff is None:
            return None
        try:
            h.cliff, verdict = h.cliff.update(tuple(h.read_grayscale()))
        except Exception as error:  # noqa: BLE001
            self._cliff_failures += 1
            if self._cliff_failures in (1, self._cfg.max_cliff_failures):  # sin inundar el log a 20 Hz
                self._h.log(f"aviso: fallo en los grises ({type(error).__name__}), {self._cliff_failures} seguidos")
            if self._cliff_failures >= self._cfg.max_cliff_failures:
                return "SENSOR_DE_SUELO_SIN_LECTURA"  # sin sensor no hay protección: se trata como precipicio
            return None
        self._cliff_failures = 0
        return verdict.reason if verdict.level is HazardLevel.STOP else None

    # ---- inspección ----
    def _handle_outcome(self, out: InspectOutcome, pose: tuple[float, float, float]) -> None:
        self._known.append((pose[0], pose[1]))
        if out.api_failed:
            self.stats.api_failures += 1
            self._say("API_FALLO")
        if not out.keep_moving:
            self._force_dodge = True  # solo puede AÑADIR una esquiva
        if not out.marked:
            self._post_residue = "DESCARTADO"
            if "suprimida" in out.note:
                self.stats.suppressed += 1
            self._h.log(f"inspección: no se marca ({out.note or (out.verdict.reason if out.verdict else '')})")
            return
        self.stats.incidents += 1
        self._incident_xy.append(_projected(pose))
        self._incident_times.append(self._clock())
        self._say("BASURA", categoria=out.verdict.category if out.verdict else None)
        self._say("INFORME_ENVIADO")
        self._post_residue = "CONFIRMADO"
        self._pending = out.incident_id if self._cfg.wait_for_ack else None
        self._h.log(f"incidencia {out.incident_id} ({out.verdict.decision_label if out.verdict else '?'})")

    def _suppress_incident(self, pose: tuple[float, float, float]) -> str | None:
        now = self._clock()
        while self._incident_times and now - self._incident_times[0] > 60.0:
            self._incident_times.popleft()
        if len(self._incident_times) >= self._cfg.max_incidents_per_min:
            return f"más de {self._cfg.max_incidents_per_min} incidencias por minuto"
        gap = self._cfg.min_incident_gap_cm
        spot = _projected(pose)
        if any(_dist((spot[0], spot[1], 0.0), xy) < gap for xy in (*self._incident_xy, *self._registry_spots())):
            return f"ya hay una incidencia a menos de {gap:.0f} cm"
        return None

    def _registry_spots(self) -> list[tuple[float, float]]:
        """Residuos estimados de las incidencias abiertas del registro (incluye otras ejecuciones)."""
        getter = getattr(self._h.inspector, "recorded_locations", None)
        if getter is None:
            return []
        try:
            return [_projected(pose) for pose in getter()]
        except Exception as error:  # noqa: BLE001 - un registro ilegible no puede parar la búsqueda
            self._h.log(f"aviso: no se pudo leer el registro de incidencias ({type(error).__name__})")
            return []

    def _near_known(self, pose: tuple[float, float, float]) -> bool:
        radius = self._cfg.ignore_radius_cm
        return any(_dist(pose, xy) < radius for xy in self._known)

    def _poll_ack(self, now: float) -> None:
        if self._pending is None or now - self._last_ack_poll < self._cfg.ack_poll_s:
            return
        self._last_ack_poll = now
        try:
            if self._h.is_acknowledged(self._pending):
                self._pending = None
        except Exception as error:  # noqa: BLE001 - no poder leer la app = no hay aviso todavía
            self._h.log(f"aviso: no se pudo leer el estado de la app ({type(error).__name__})")

    # ---- actuadores ----
    def _apply(self, cmd: ExploreCommand) -> None:
        if self._arbiter():  # última comprobación justo antes de mover
            self.emergency_stop()
            return
        try:
            self._drive(cmd)
            self._aim(cmd)
        except Exception as error:  # noqa: BLE001 - un fallo de backend = parada enclavada
            raise RuntimeError(f"FALLO_ACTUADOR {type(error).__name__}: {str(error)[:60]}") from error

    def _drive(self, cmd: ExploreCommand) -> None:
        h, cfg = self._h, self._cfg
        moves = cmd.action in (A_ADVANCE, A_BACK, A_TURN) and cmd.speed > 0
        steer = max(-MAX_STEER_DEG, min(MAX_STEER_DEG, cmd.steer_deg))
        if self._last_steer is None or abs(steer - self._last_steer) >= 0.5:
            h.steering.set_steering(steer)
            self._last_steer = steer
        if not moves:
            h.drive.stop()
            h.odometry.update(0.0, steer, False)
            return
        if cmd.action == A_BACK:
            back = min(cmd.speed, MAX_BACK_SPEED)
            h.drive.drive_backward(back)
            h.odometry.update(back, steer, True, reverse=True)  # velocidad con signo: la marcha atrás se integra
            return
        speed = min(MAX_FORWARD_SPEED, max(cfg.min_drive, cmd.speed))
        h.drive.drive_forward(speed)
        h.odometry.update(speed, steer, True)

    def _aim(self, cmd: ExploreCommand) -> None:
        aim = self._h.aim_camera
        if aim is None or cmd.camera is None:
            return
        if self._last_aim is None or max(abs(cmd.camera[0] - self._last_aim[0]),
                                         abs(cmd.camera[1] - self._last_aim[1])) >= 2.0:
            self._last_aim = cmd.camera
            aim(*cmd.camera)

    # ---- utilidades ----
    def _pan(self) -> float:
        return self._last_aim[0] if self._last_aim is not None else 0.0

    def _pose(self) -> tuple[float, float, float]:
        snap = self._h.odometry.snapshot()
        return map_pose(snap.x, snap.y, snap.theta_deg)

    def _say(self, event: str, **params: object) -> None:
        try:
            self._h.voice.say(event, **params)
        except Exception as error:  # noqa: BLE001 - la voz nunca para el control
            self._h.log(f"aviso: voz {event} falló ({type(error).__name__})")

    def _publish(self, cmd: ExploreCommand, view: ObstacleView, vision: Any, pose: tuple[float, float, float],
                 now: float) -> None:
        h = self._h
        self._refresh_nav_extra(now)
        self._write_state(pose, cmd.state)
        if h.publish is None:
            return
        h.publish({
            "mission_phase": "BUSQUEDA", "mission_reason": cmd.reason[:120], "phase_label": cmd.state,
            "exploracion": {"estado": cmd.state, "motivo": cmd.reason[:160]},
            "odometria": {"x_cm": pose[0], "y_cm": pose[1], "rumbo_deg": pose[2]},
            "distancia": {"cm": view.distance_cm, "calidad": view.range_quality},
            "obstaculo": {"veredicto": view.verdict, "factor": round(view.speed_factor, 2)},
            "vision": {"bloqueado": None if vision is None else vision.blocked,
                       "score": None if vision is None else round(vision.score, 2)},
            "navegacion": dict(self._nav_extra),
            "incidencia_pendiente": self._pending})

    def _write_state(self, pose: tuple[float, float, float], state: str) -> None:
        try:
            self._h.state_writer.publish(pose, state, self._pending, extra=self._nav_extra)
        except Exception as error:  # noqa: BLE001 - publicar telemetría nunca para el control
            self._h.log(f"aviso: no se pudo publicar el estado ({type(error).__name__})")

    def _refresh_nav_extra(self, now: float) -> None:
        """Telemetría de navegación; el mapa (y la fracción explorada, que recorre la rejilla) a ~1 Hz."""
        stats = self.stats
        extra = {"recuperaciones": stats.recoveries, "ultrasonido_degradado": self._degraded_logged,
                 "guardian_vetos": self._guard.vetoes}
        if self._nav is not None:
            snapshot = self._nav.map_snapshot(now)
            if snapshot is not None:
                stats.explored_fraction = self._nav.explored_fraction()
                self._publish_map(snapshot)
            extra["explorado"] = stats.explored_fraction
            extra["mapa"] = "robot_mapa.json"
        self._nav_extra = extra

    def _publish_map(self, snapshot: dict[str, Any]) -> None:
        publisher = getattr(self._h.state_writer, "publish_map", None)
        if publisher is None:
            return
        try:
            publisher(snapshot)
        except Exception as error:  # noqa: BLE001
            self._h.log(f"aviso: no se pudo publicar el mapa ({type(error).__name__})")


def _projected(pose: tuple[float, float, float]) -> tuple[float, float]:
    """Dónde estará el residuo (la cámara lo ve delante): la pose del mapa más RESIDUE_AHEAD_CM de rumbo."""
    heading = math.radians(pose[2])  # rumbo horario, y a la derecha: x = cos, y = sin
    return pose[0] + RESIDUE_AHEAD_CM * math.cos(heading), pose[1] + RESIDUE_AHEAD_CM * math.sin(heading)


def _dist(pose: tuple[float, float, float], xy: tuple[float, float]) -> float:
    return ((pose[0] - xy[0]) ** 2 + (pose[1] - xy[1]) ** 2) ** 0.5

