"""Reanudar la ronda tras perder el enlace con el móvil, sin terminal ni sudo.

Al perder el latido del panel el robot para igual que siempre (LINK_LOST en
``link_timeout_s``), desarma y queda en PAUSA DE ENLACE. Si la parada se confirmó, no se
enclava el supervisor externo por este motivo (el robot ya está desarmado y parado: el
supervisor no exige latidos sin ``armed``). Cuando el latido vuelve y se mantiene
``LINK_RESUME_STABLE_S`` seguidos, una persona pulsa INICIO en el panel y la misma ronda
sigue desde donde estaba (nuevo tramo con su presupuesto ``drive_s``).

SORTEO: SORTEAR aceptado cierra el tramo de línea (motores a 0, desarma) y abre un tramo con la política de maniobra
(``AvoidManeuverPolicy``) en el mismo bucle; si ve la línea, otro tramo con política de línea nueva. PAUSA durante la
maniobra: se corta, y al REANUDAR el tramo siguiente es de LÍNEA con política nueva (si el obstáculo sigue delante
vuelve a examinar y preguntar con el robot parado; si no, la línea perdida acaba en parada segura).

Nunca se reanuda solo: hace falta un INICIO nuevo, posterior a la pérdida, con el
supervisor listo y sin batería baja. Cualquier otra parada durante la pausa (PARADA del
panel, tecla, botón, Ctrl+C, supervisor) termina la misión como antes y entonces sí se
pasa la parada al supervisor. Como mucho ``link_resume_max`` reanudaciones por ronda.

La misma maquinaria sirve para la PAUSA MANUAL del panel (fuente ``PANEL``): el tramo termina con los
motores a 0 y el robot desarmado, SIN enclavar el árbitro ni avisar al supervisor, y espera un INICIO con
id ``reanudar-``. Diferencias con la pausa por enlace: no hay límite de pausas; la reanudación exige el
latido estable ahora mismo (como siempre) y que no haya ninguna parada pedida; CUALQUIER parada (incluida
LINK_LOST) termina la misión. ``drive_s`` no se consume durante la pausa (el tiempo ya gastado se arrastra
en ``_carried_drive_s``); el tramo nuevo empieza con política nueva (como tras perder el enlace).
"""

from __future__ import annotations

from typing import Any

from robotica.mission_commands import CTX_PAUSED
from robotica.mission_state import MissionIntent, MissionIntentOperation, SupervisedMissionState
from robotica.stop_arbiter import StopSource

LINK_RESUME_STABLE_S = 1.0  # latido estable antes de aceptar el INICIO de reanudación
LINK_LOST_OUTCOME = "STOPPED:LINK_LOST"
# El panel marca así el INICIO pulsado mientras muestra la pausa (botón REANUDAR): un INICIO
# de antes de la pérdida que llegue tarde (retransmisión) no reanuda.
RESUME_ID_PREFIX = "reanudar-"
MANUAL_PAUSE_OUTCOME = "PAUSED:MANUAL"
AVOID_REQUESTED_OUTCOME = "AVOID:REQUESTED"  # SORTEAR aceptado: cerrar el tramo de línea, abrir el de maniobra
AVOID_FINISHED_OUTCOME = "AVOID:FINISHED"  # la maniobra vio la línea: cerrar el tramo, abrir uno de línea
PAUSE_LINK = "LINK"
PAUSE_PANEL = "PANEL"


class LinkResumeMixin:
    """Requiere de MissionRunner: _config, _arbiter, _bus, _hooks, _live, _state, _monotonic,
    _wall_clock, _wait, _should_exit, _event, _reject, _publish, _drive_and_stop,
    _safe_supervisor, _battery_is_low, _sample_battery_idle, _accepted_start_ids, y de CommandsMixin /
    ExamMixin / ExtrasMixin (_handle_commands, _exam_busy, _exam_reset_for_new_leg, _sample_sensors_idle)."""

    _link_resumes: int = 0
    _line_probe: Any = None  # política solo para clasificar grises al arrancar/reanudar
    _link_seen: int = 0  # eventos del árbitro al empezar el tramo

    def _link_pause_allowed(self, stopped: bool) -> bool:
        """En el cierre del tramo: ¿esta parada por enlace puede quedar en pausa?

        Solo si desde que empezó el tramo NO hubo ninguna otra petición de parada (una
        PARADA del panel, tecla o botón que llegue justo tras la pérdida de enlace manda).
        """
        latched = self._arbiter.latched
        return (stopped and latched is not None and latched.source is StopSource.LINK_LOST
                and self._other_stop_since(self._link_seen) is None
                and self._link_resumes < self._config.link_resume_max
                and self._config.patrol is None)

    def _drive_with_link_resume(self) -> str:
        self._link_resumes = 0
        self._carried_drive_s = 0.0
        avoid_policy = None  # política de maniobra del tramo en curso (None = tramo de línea)
        while True:
            self._link_seen = len(self._arbiter.history())
            outcome = self._drive_and_stop(policy=avoid_policy)
            if avoid_policy is not None:
                self._end_avoid_leg(outcome)
                avoid_policy = None
                if outcome == AVOID_FINISHED_OUTCOME:
                    continue  # tramo nuevo con política de línea nueva
            elif outcome == AVOID_REQUESTED_OUTCOME:
                avoid_policy = self._begin_avoid_leg()
                continue  # sin política (fallo) el árbitro ya tiene una parada y el tramo siguiente termina
            source = self._pause_source(outcome)
            if source is None:
                return self._unpaused_outcome(outcome)
            if self._wait_pause_resume(source):
                if source == PAUSE_LINK:
                    self._link_resumes += 1
                self._reset_after_link_resume()
                continue
            self._live.link_paused = self._live.link_resume_ready = self._live.paused = False
            stop_source = self._final_pause_source(source)
            self._safe_external_stop(stop_source.value, confirmada=True)  # ahora sí, como siempre
            return f"STOPPED:{stop_source.value}"

    def _pause_source(self, outcome: str) -> str | None:
        if outcome == LINK_LOST_OUTCOME and self._live.link_paused:
            return PAUSE_LINK
        if outcome == MANUAL_PAUSE_OUTCOME and self._live.paused and not self._arbiter():
            return PAUSE_PANEL
        return None

    def _unpaused_outcome(self, outcome: str) -> str:
        """Resultado del tramo cuando no queda en pausa (una PARADA que llegó justo con la PAUSA manda)."""
        if outcome != MANUAL_PAUSE_OUTCOME:
            return outcome
        self._live.paused = False
        latched = self._arbiter.latched
        return f"STOPPED:{latched.source.value}" if latched is not None else "INTERNAL_ERROR"

    def _final_pause_source(self, pause: str = PAUSE_LINK) -> StopSource:
        """La parada que terminó la pausa (PARADA, tecla, supervisor...) o LINK_LOST si nadie reanudó."""
        other = self._other_stop_since(self._link_seen, pause)
        if other is not None:
            return other
        if self._should_exit():
            self._arbiter.request(StopSource.OPERATOR_SIGNAL, "PROCESS_EXIT_DURING_PAUSE")
            return StopSource.OPERATOR_SIGNAL
        return StopSource.LINK_LOST if pause == PAUSE_LINK else StopSource.OPERATOR_SIGNAL

    def _reset_after_link_resume(self) -> None:
        """Estado del tramo limpio antes de volver a conducir (como entre bahías de la patrulla)."""
        live = self._live
        live.drive_ended = None
        live.motion_label = None
        live.hold_since = None
        live.station_hold_s = None
        live.hold_was_obstacle = False
        live.command = None
        live.link_lost_age_s = None
        live.stop_applied_ms = None
        live.paused = False
        self._exam_reset_for_new_leg()

    def _wait_pause_resume(self, source: str) -> bool:
        paused_at = self._monotonic()
        seen = self._link_seen
        if source == PAUSE_LINK:
            self._event("LINK_LOST_PAUSED")
        alive_before = self._link_alive_now()
        # Pausa manual: el latido ya era bueno al pausar, no hace falta esperar otro segundo.
        stable_since: float | None = paused_at - LINK_RESUME_STABLE_S if source == PAUSE_PANEL and alive_before else None
        while not self._should_exit():
            self._hooks.beat_control()
            self._hooks.notify_watchdog()
            if self._other_stop_since(seen, source) is not None:
                return False
            now = self._monotonic()
            alive = self._link_alive_now()
            if source == PAUSE_PANEL and alive_before and not alive:
                self._record("PAUSE_LINK_LOST")
            alive_before = alive
            stable_since = (stable_since if stable_since is not None else now) if alive else None
            stable = stable_since is not None and now - stable_since >= LINK_RESUME_STABLE_S
            self._live.link_resume_ready = stable
            for request in self._bus.take_start_requests():
                if self._try_link_resume(request, paused_at, stable and self._link_alive_now(), source):
                    return True
            self._handle_commands(CTX_PAUSED)
            self._sample_battery_idle()
            self._sample_sensors_idle()
            self._publish()
            self._wait(self._config.tick_s)
        return False

    def _other_stop_since(self, seen: int, pause: str = PAUSE_LINK) -> StopSource | None:
        """Primera petición de parada desde ``seen``: en pausa de enlace, distinta de LINK_LOST; en manual, cualquiera."""
        for event in self._arbiter.history()[seen:]:
            if pause == PAUSE_PANEL or event.source is not StopSource.LINK_LOST:
                return event.source
        return None

    def _line_under_robot(self, resume: bool = False) -> bool:
        """Modo línea: lectura fresca de grises en reposo; False si ningún canal ve LÍNEA.

        LINE o MARK cuentan como «sobre la cinta». Sin ``read_grayscale``, sin la opción, sin política que
        clasifique o sin clasificación posible no se puede juzgar: True. Al REANUDAR basta que la última
        lectura en marcha viera cinta (el robot no se mueve en pausa).
        """
        if not self._config.require_line_at_start or self._hooks.read_grayscale is None:
            return True
        probe = self._line_probe
        if probe is None:
            try:
                probe = self._line_probe = self._policy_factory()
            except Exception:  # noqa: BLE001 - sin sonda no se juzga
                return True
        classify = getattr(probe, "classify_gray", None)
        if not callable(classify):
            return True
        try:
            gray = tuple(self._hooks.read_grayscale())
            classes = classify(gray)
        except Exception as error:  # noqa: BLE001 - no se ve nada: no se arranca
            self._hooks.log(f"comprobación de línea fallida: {type(error).__name__}")
            return False
        self._last_gray = gray
        if classes is None:
            self._hooks.log("comprobación de línea: sin clasificación posible, se permite")
            return True
        if any(c in ("LINE", "MARK") for c in classes):
            return True
        return bool(resume and self._last_gray_seen_line)

    def _link_alive_now(self) -> bool:
        age = self._bus.heartbeat_age()
        return age is not None and age <= self._config.link_timeout_s

    def _try_link_resume(self, request: Any, paused_at: float, stable: bool, source: str = PAUSE_LINK) -> bool:
        intent_id = request.intent_id
        if request.received_monotonic < paused_at:
            return self._reject(intent_id, "STALE_START")
        if not str(intent_id).startswith(RESUME_ID_PREFIX):
            return self._reject(intent_id, "NOT_A_RESUME")
        if intent_id in self._accepted_start_ids:
            return self._reject(intent_id, "INTENT_ID_USED")
        if not stable:
            return self._reject(intent_id, "LINK_NOT_STABLE")
        if self._exam_busy():
            return self._reject(intent_id, "EXAM_IN_PROGRESS")  # la foto se toma con los motores parados
        if self._config.require_supervisor:
            ready, reason = self._safe_supervisor()
            if not ready:
                return self._reject(intent_id, f"SUPERVISOR_NOT_READY:{reason}")
        if self._config.reject_start_on_low_battery and self._battery_is_low():
            return self._reject(intent_id, "BATTERY_LOW")
        if not self._line_under_robot(resume=True):
            return self._reject(intent_id, "NO_LINE_UNDER_ROBOT")
        if not self._release_pause(source, intent_id):
            return self._reject(intent_id, "STOP_REQUESTED_DURING_PAUSE")
        self._accepted_start_ids.add(intent_id)
        self._state = SupervisedMissionState(clock=self._wall_clock)
        self._state.submit(MissionIntent(intent_id, MissionIntentOperation.START, self._wall_clock(),
                                         _start_ttl()))
        self._live.link_paused = False
        self._live.paused = False
        self._live.link_resume_ready = False
        self._live.link_lost_age_s = None
        self._event(f"LINK_RESUMED:{intent_id}" if source == PAUSE_LINK else f"PAUSE_RESUMED:{intent_id}")
        return True

    def _release_pause(self, source: str, intent_id: str) -> bool:
        """Liberación atómica: si entre tanto llegó una PARADA no se libera nada y la pausa termina en parada."""
        if source == PAUSE_LINK:
            return self._arbiter.release_if_only(StopSource.LINK_LOST, self._link_seen,
                                                 confirmed_by=f"panel:{intent_id}")
        return not self._arbiter() and self._other_stop_since(self._link_seen, PAUSE_PANEL) is None


def _start_ttl():
    from robotica.mission_runner import START_TTL

    return START_TTL
