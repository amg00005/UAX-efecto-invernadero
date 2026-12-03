"""Explorador autónomo: máquina de estados pura y determinista (sin hardware).

Un ``step(inputs) -> ExploreCommand`` por ciclo. El tiempo llega en ``inputs.now`` y
el azar de un ``random.Random`` inyectable. No hay efectos secundarios: el runner
aplica el comando a través del StopArbiter (esto nunca mueve nada por sí mismo).

Convención de ``steer_deg``: negativo = izquierda, positivo = derecha.
Estados: AVANZAR, ESQUIVAR (PARAR -> RETROCEDER corto -> GIRAR), INSPECCIONAR,
ESPERAR_AVISO y FIN (solo tiempo máximo u orden externa). La espera de aviso no consume
``max_s`` y vence a los ``ack_timeout_s`` (SIN_AVISO: sigue buscando).
Antiatasco en rueda (nunca termina): esquiva normal -> maniobra en 3 puntos -> giro largo ->
rumbo opuesto -> olvidar (``clear_memory``) -> espera corta -> vuelta a empezar.
Un BLOQUEADO suelto se confirma en 2 ciclos (salvo precipicio o < stop_cm/2). ``speech`` va en una cola.
"""

from __future__ import annotations

import random
from collections import deque
from dataclasses import dataclass, replace

from robotica.obstacle_fusion import VERDICT_BLOCKED, ObstacleView

S_ADVANCE = "AVANZAR"
S_DODGE = "ESQUIVAR"
S_INSPECT = "INSPECCIONAR"
S_WAIT = "ESPERAR_AVISO"
S_END = "FIN"

A_ADVANCE, A_BACK, A_TURN, A_STOP = "AVANZAR", "RETROCEDER", "GIRAR", "PARAR"
P_STOP, P_BACK, P_TURN = "PARAR", "RETROCEDER", "GIRAR"
RESIDUE_CANDIDATE = "CANDIDATO"
MAX_BACK_S = 1.0  # no hay sensor detrás: cada tramo de retroceso nunca pasa de 1 s
RECENT_DODGE_S = 12.0  # una esquiva tan reciente cuenta como «el mismo apuro»
MAX_REBACKS = 3  # veces que una misma esquiva puede volver a retroceder (maniobra en varios tiempos)
MAX_STEER_DEG = 30.0
CONFIRM_SPEED_FACTOR = 0.2  # velocidad mientras se confirma un posible obstáculo
KIND_LONG, KIND_OPPOSITE = "largo", "opuesto"
KIND_THREE, KIND_FORGET, KIND_WAIT = "tres_puntos", "olvido", "espera"
RECOVERY_CYCLE = (KIND_THREE, KIND_LONG, KIND_OPPOSITE, KIND_FORGET, KIND_WAIT)
KIND_LABEL = {None: "giro de esquiva", KIND_LONG: "giro largo antiatasco",
              KIND_OPPOSITE: "cambio de rumbo opuesto", KIND_THREE: "maniobra en 3 puntos",
              KIND_FORGET: "giro tras olvidar memoria cercana", KIND_WAIT: "giro tras espera corta"}
SIGN_EPS = 1e-6
BLIND_CLOSE_SCORE = 0.8  # = vision_stop_score del runner: obstáculo casi llenando la imagen
OPPOSITE_TURN_FACTOR = 1.5
SIDE_SLOW_FACTOR = 0.6  # más despacio mientras algo estorba por un lado: da tiempo a separarse
SIDE_AVOID = 0.2  # fracción de «no suelo» lateral que hace separarse sin parar
SIDE_LEFT, SIDE_RIGHT = "IZQUIERDA", "DERECHA"


@dataclass(frozen=True)
class ExploreConfig:
    cruise: float = 0.5
    max_s: float = 300.0
    max_stuck: int = 4  # esquivas dentro de stuck_window_s que disparan giro largo / FIN
    stuck_window_s: float = 30.0
    straight_min_s: float = 3.0
    straight_max_s: float = 8.0
    curve_min_s: float = 0.8
    curve_max_s: float = 1.5
    curve_steer_deg: float = 15.0
    sweep_period_s: float = 6.0
    pan_deg: float = 8.0  # barrido corto: la visión de obstáculos mira al frente
    floor_tilt_deg: float = -20.0
    stop_s: float = 0.2
    back_s: float = 0.6
    back_speed: float = 0.3  # tope duro del runner: 0,35
    max_back_budget_s: float = 3.0  # marcha atrás acumulada máxima por ventana stuck_window_s (no hay sensor detrás)
    unstick_back_s: float = 2.0  # marcha atrás seguida al soltarse de un atasco (SIN_PROGRESO / SIN_AVANCE_CONFIRMADO)
    unstick_budget_s: float = 6.0  # presupuesto propio de esa marcha atrás por ventana stuck_window_s
    turn_min_s: float = 0.8
    turn_max_s: float = 2.0
    turn_steer_deg: float = 30.0
    turn_speed: float = 0.3
    long_turn_s: float = 3.0
    inspect_max_s: float = 10.0
    inspect_cooldown_s: float = 3.0
    stop_cm: float = 20.0  # < stop_cm/2 frena sin esperar confirmación
    too_close_cm: float = 17.0  # más cerca: la esquiva empieza marcha atrás en vez de girar hacia delante
    escalation_rounds: int = 1  # en desuso: el atasco ya no termina (se conserva por compatibilidad)
    recovery_wait_s: float = 0.5  # espera corta del ciclo de recuperación (antes 1,5 s: tiempo parado sin motivo)
    soft_stop_s: float = 0.0  # parada al abrir una esquiva con el obstáculo aún lejos (cuenta como parado sin motivo)
    look_s: float = 0.3  # «mirar antes de girar»: parada breve con la cámara apuntando al lado del giro (vista degradada)
    blind_turn_factor: float = 0.6  # giro hacia delante sin vista concluyente del lado: más despacio
    creep_turn_factor: float = 0.5  # giro lento hacia delante pegado a un obstáculo sin presupuesto de marcha atrás
    degraded_speed_factor: float = 0.7  # crucero con ultrasonido degradado (visión principal)
    degraded_pan_deg: float = 20.0  # barrido de cámara más amplio con ultrasonido degradado
    progress_s: float = 5.0
    progress_max_cm: float = 150.0
    progress_min_cm: float = 3.0  # variación de distancia que cuenta como avance
    progress_min_odo_cm: float = 2.0
    ack_timeout_s: float = 60.0
    search_speech_s: float = 20.0

    def __post_init__(self) -> None:
        if not 0.0 < self.cruise <= 1.0:
            raise ValueError("cruise debe estar en (0, 1]")
        if self.max_s <= 0 or self.max_stuck < 2 or self.sweep_period_s <= 0:
            raise ValueError("max_s > 0, max_stuck >= 2 y sweep_period_s > 0")
        if not (0 < self.straight_min_s <= self.straight_max_s and 0 < self.turn_min_s <= self.turn_max_s
                and 0 < self.curve_min_s <= self.curve_max_s):
            raise ValueError("los rangos de duración deben cumplir 0 < mínimo <= máximo")
        if self.max_back_budget_s < 0.0:
            raise ValueError("max_back_budget_s >= 0")
        if not 0.0 < self.degraded_speed_factor <= 1.0 or self.recovery_wait_s < 0.0:
            raise ValueError("degraded_speed_factor en (0, 1] y recovery_wait_s >= 0")
        if not 0.0 <= self.degraded_pan_deg <= 35.0:
            raise ValueError("degraded_pan_deg debe estar en [0, 35]")
        for steer in (self.curve_steer_deg, self.turn_steer_deg):
            if not 0.0 <= steer <= MAX_STEER_DEG:
                raise ValueError("los ángulos de dirección deben estar en [0, 30]")


@dataclass(frozen=True)
class ExploreInputs:
    now: float
    view: ObstacleView
    residue: str | None
    ack_pending: bool
    progress_hint: float | None = None  # cm recorridos (odometría) desde el ciclo anterior
    forced_dodge: bool = False  # la API pide esquivar esta zona: gira sin retroceder a ciegas
    stuck_hint: bool | None = None  # True: monitor externo confirma que no avanza; None: sin información
    guard_blocked: bool = False  # el guardián de chasis vetó el avance varios ciclos: esquivar ya
    free_side: float | None = None  # histograma polar: -1 izquierda, +1 derecha, 0 sin hueco delante
    preferred_heading_deg: float | None = None  # rumbo relativo al objetivo (<0 izquierda), en grados
    range_degraded: bool = False  # ultrasonido poco fiable: la visión manda (más lento, barrido amplio)


@dataclass(frozen=True)
class ExploreCommand:
    action: str
    speed: float
    steer_deg: float
    camera: tuple[float, float] | None
    state: str
    reason: str
    speech: str | None = None  # evento de voz, solo en transiciones
    clear_memory: bool = False  # el runner debe olvidar la memoria cercana (paso «olvidar»)
    recoveries: int = 0  # recuperaciones iniciadas hasta ahora (telemetría)


class Explorer:
    def __init__(self, config: ExploreConfig = ExploreConfig(), *, rng: random.Random | None = None) -> None:
        self._cfg = config
        self._rng = rng if rng is not None else random.Random()
        self._state = S_ADVANCE
        self._start: float | None = None
        self._start_time = 0.0
        self._paused = 0.0
        self._wait_start: float | None = None
        self._ack_ignored = False
        self._fin_reason = ""
        self._speech_q: deque[str] = deque()  # eventos de voz pendientes: uno por ciclo, sin pisarse
        self._prefix = ""
        self._last_search = 0.0
        self._seg_end, self._seg_steer, self._seg_straight = 0.0, 0.0, False
        self._phase, self._phase_end = P_STOP, 0.0
        self._rebacks = 0
        self._waited = False
        self._stop_s = 0.0
        self._turn_steer, self._turn_s, self._turn_kind = 0.0, 0.0, None
        self._look = False  # esta esquiva se decide sin ultrasonido fiable: mirar antes de girar
        self._looked = False
        self._last_sign = 1.0
        self._blocks: deque[float] = deque()
        self._escalation = 0
        self._recoveries = 0
        self._force_back = False
        self._back_log: deque[tuple[float, float]] = deque()  # (inicio, duración) de cada tramo atrás concedido
        self._unstick_log: deque[tuple[float, float]] = deque()  # ídem, de los tramos para soltarse de un atasco
        self._unstick = False  # la esquiva actual es por falta de avance (rueda bloqueada, no obstáculo visto)
        self._last_block = float("-inf")
        self._block_pending = False
        self._prog_t: float | None = None
        self._prog_cm: float | None = None
        self._prog_odo = 0.0
        self._inspect_start = 0.0
        self._inspect_blocked_until = float("-inf")

    # ---- API ----
    def step(self, inputs: ExploreInputs) -> ExploreCommand:
        if self._start is None:
            self._start = self._start_time = self._last_search = inputs.now
            self._say("EN_MARCHA")
        cmd = self._step(inputs)
        speech = self._speech_q.popleft() if self._speech_q else None
        prefix, self._prefix = self._prefix, ""
        cmd = replace(cmd, reason=prefix + cmd.reason) if prefix else cmd
        cmd = replace(cmd, recoveries=self._recoveries)
        return replace(cmd, speech=speech) if speech else cmd

    def _step(self, inputs: ExploreInputs) -> ExploreCommand:
        now = inputs.now
        if self._state == S_END:
            return self._end_command(self._fin_reason)
        if inputs.ack_pending:
            waiting = self._wait(now)
            if waiting is not None:
                return waiting
        else:
            self._ack_ignored = False
            self._resume_after_wait(now, "AVISO_RECIBIDO")
        if now - self._start_time - self._paused >= self._cfg.max_s:
            return self._finish(f"TIEMPO_AGOTADO: {self._cfg.max_s:.0f} s de exploración")
        inspect = self._inspect(inputs)
        if inspect is not None:
            return inspect
        return self._dodge(inputs) if self._state == S_DODGE else self._advance(inputs)

    def _say(self, event: str) -> None:
        self._speech_q.append(event)

    # ---- espera de aviso y fin ----
    def _wait(self, now: float) -> ExploreCommand | None:
        if self._ack_ignored:
            return None
        if self._wait_start is None:
            self._wait_start = now
            self._say("ESPERANDO_AVISO")
            self._reset_progress()
        if now - self._wait_start >= self._cfg.ack_timeout_s:
            self._resume_after_wait(now, None)
            self._ack_ignored = True
            self._prefix = "SIN_AVISO: "
            return None
        self._state = S_WAIT
        return ExploreCommand(S_WAIT, 0.0, 0.0, None, S_WAIT, "parado: esperando 'aviso recibido' de la incidencia")

    def _resume_after_wait(self, now: float, speech: str | None) -> None:
        if self._wait_start is None:
            return
        self._paused += now - self._wait_start
        self._wait_start = None
        self._state = S_ADVANCE
        self._seg_end = 0.0
        if speech:
            self._say(speech)

    def _end_command(self, reason: str) -> ExploreCommand:
        return ExploreCommand(S_END, 0.0, 0.0, None, S_END, reason)

    def _finish(self, reason: str) -> ExploreCommand:
        self._state, self._fin_reason = S_END, reason
        self._speech_q.clear()  # FIN tiene prioridad: el runner no pide más ciclos
        self._say("FIN")
        return self._end_command(reason)

    # ---- inspección ----
    def _inspect_command(self, reason: str) -> ExploreCommand:
        return ExploreCommand(S_INSPECT, 0.0, 0.0, (0.0, self._cfg.floor_tilt_deg), S_INSPECT, reason)

    def _inspect(self, inputs: ExploreInputs) -> ExploreCommand | None:
        now, candidate = inputs.now, inputs.residue == RESIDUE_CANDIDATE
        if self._state == S_INSPECT:
            if candidate and now - self._inspect_start < self._cfg.inspect_max_s:
                return self._inspect_command("inspeccionando candidato: parado, cámara apuntando")
            if candidate:
                self._inspect_blocked_until = now + self._cfg.inspect_cooldown_s
            self._state = S_ADVANCE
            return None
        if candidate and self._state != S_DODGE and now >= self._inspect_blocked_until:
            self._state, self._inspect_start = S_INSPECT, now
            self._say("INSPECCIONANDO")
            self._reset_progress()
            return self._inspect_command("candidato a residuo: paro para inspeccionar")
        return None

    # ---- avance ----
    def _camera(self, now: float, degraded: bool = False) -> tuple[float, float]:
        phase = ((now - (self._start or 0.0)) % self._cfg.sweep_period_s) / self._cfg.sweep_period_s
        pan = self._cfg.degraded_pan_deg if degraded else self._cfg.pan_deg
        return (pan * (2.0 * abs(2.0 * phase - 1.0) - 1.0), self._cfg.floor_tilt_deg)

    def _curve_sign(self, vision: object) -> float:
        left, right = getattr(vision, "left", 0.0), getattr(vision, "right", 0.0)
        if abs(left - right) > 0.1:
            return 1.0 if left > right else -1.0  # curvar hacia el lado más despejado
        return self._rng.choice((-1.0, 1.0))

    def _next_segment(self, now: float, vision: object = None, heading: float | None = None) -> None:
        cfg, rng = self._cfg, self._rng
        if self._seg_straight:
            steer = (max(-MAX_STEER_DEG, min(MAX_STEER_DEG, heading)) if heading is not None
                     else self._curve_sign(vision) * cfg.curve_steer_deg)
            self._seg_straight, self._seg_steer = False, steer
            self._seg_end = now + rng.uniform(cfg.curve_min_s, cfg.curve_max_s)
        else:
            self._seg_straight, self._seg_steer = True, 0.0
            self._seg_end = now + rng.uniform(cfg.straight_min_s, cfg.straight_max_s)

    def _reset_progress(self) -> None:
        self._prog_t, self._prog_cm, self._prog_odo = None, None, 0.0

    def _no_progress(self, inputs: ExploreInputs) -> bool:
        now, view, hint = inputs.now, inputs.view, inputs.progress_hint
        if view.speed_factor <= 0.0:
            self._reset_progress()
            return False
        if self._prog_t is None:
            self._prog_t, self._prog_cm, self._prog_odo = now, view.distance_cm, 0.0
            return False
        self._prog_odo += abs(hint) if hint is not None else 0.0
        if now - self._prog_t < self._cfg.progress_s:
            return False
        ref, dist, cfg = self._prog_cm, view.distance_cm, self._cfg
        if hint is not None:
            stuck = self._prog_odo < cfg.progress_min_odo_cm
        elif inputs.range_degraded:
            stuck = False  # sin odometría y con ultrasonido poco fiable no se decide por distancia
        else:
            stuck = (dist is not None and ref is not None and dist < cfg.progress_max_cm
                     and abs(dist - ref) <= cfg.progress_min_cm)
        self._reset_progress()
        return stuck

    def _is_immediate(self, view: ObstacleView) -> bool:
        near = view.distance_cm is not None and view.distance_cm < self._cfg.stop_cm / 2.0
        return view.cliff is not None or near

    def _confirming(self, view: ObstacleView, now: float, degraded: bool = False) -> ExploreCommand:
        self._block_pending = True
        return ExploreCommand(A_ADVANCE, self._cfg.cruise * CONFIRM_SPEED_FACTOR, 0.0, self._camera(now, degraded),
                              S_ADVANCE, f"posible obstáculo: confirmo en el siguiente ciclo ({view.reason})")

    def _advance(self, inputs: ExploreInputs) -> ExploreCommand:
        now, view, cfg = inputs.now, inputs.view, self._cfg
        if inputs.forced_dodge:
            return self._start_dodge(inputs, "API_PIDE_ESQUIVAR")
        if inputs.guard_blocked:
            self._block_pending = False
            return self._start_dodge(inputs, "GUARDIAN_BLOQUEA")
        if now - self._last_block >= cfg.stuck_window_s:
            self._escalation = 0
        if inputs.stuck_hint is True:  # evidencia directa de no avanzar: vale aunque el veredicto sea intermitente
            self._block_pending = False
            self._reset_progress()
            return self._start_dodge(inputs, "SIN_AVANCE_CONFIRMADO")
        if view.verdict == VERDICT_BLOCKED:
            if self._block_pending or self._is_immediate(view):
                self._block_pending = False
                return self._start_dodge(inputs, "obstáculo")
            return self._confirming(view, now, inputs.range_degraded)
        self._block_pending = False
        no_progress = self._no_progress(inputs)
        if no_progress:
            return self._start_dodge(inputs, "SIN_PROGRESO")
        if now >= self._seg_end:
            self._next_segment(now, view.vision, inputs.preferred_heading_deg)
        if now - self._last_search >= cfg.search_speech_s:
            self._last_search = now
            self._say("BUSCANDO")
        self._state = S_ADVANCE
        steer, kind = self._advance_steer(view)
        reason = f"explorando ({kind}); {view.verdict} x{view.speed_factor:.2f}: {view.reason}"
        factor = view.speed_factor * (SIDE_SLOW_FACTOR if kind.startswith("separándome") else 1.0)
        if inputs.range_degraded:
            factor *= cfg.degraded_speed_factor
        return ExploreCommand(A_ADVANCE, cfg.cruise * factor, steer, self._camera(now, inputs.range_degraded),
                              S_ADVANCE, reason)

    def _advance_steer(self, view: ObstacleView) -> tuple[float, str]:
        vision = view.vision
        if vision is not None and vision.blocked is True and vision.side_hint in (SIDE_LEFT, SIDE_RIGHT):
            sign = -1.0 if vision.side_hint == SIDE_LEFT else 1.0
            return sign * self._cfg.curve_steer_deg, "evitando lo que ve la cámara"
        if vision is not None and vision.blocked is not True and max(vision.left, vision.right) >= SIDE_AVOID:
            sign = 1.0 if vision.left > vision.right else -1.0  # algo cerca de un lado: separarse de él
            return sign * self._cfg.curve_steer_deg, "separándome de lo que ve la cámara a un lado"
        return self._seg_steer, ("recto" if self._seg_steer == 0.0 else "curva suave")

    # ---- esquiva ----
    def _pick_sign(self, view: ObstacleView, recent: bool = False, free_side: float | None = None) -> float:
        if free_side is not None and abs(free_side) > SIGN_EPS:
            return 1.0 if free_side > 0 else -1.0  # el histograma polar manda sobre todo lo demás
        hint = view.vision.side_hint if view.vision is not None else None
        # Si acaba de esquivar, seguir girando al mismo lado: alternar lados en un rincón deja al coche bailando.
        if recent:
            return self._last_sign
        if hint == SIDE_LEFT:
            return -1.0
        return 1.0 if hint == SIDE_RIGHT else self._rng.choice((-1.0, 1.0))

    def _escalate(self, now: float) -> str | None:
        """Tipo de recuperación en rueda (RECOVERY_CYCLE) si hay demasiadas esquivas seguidas."""
        cfg = self._cfg
        while self._blocks and now - self._blocks[0] > cfg.stuck_window_s:
            self._blocks.popleft()
        if len(self._blocks) < cfg.max_stuck:
            return None
        self._blocks.clear()
        self._escalation += 1
        return RECOVERY_CYCLE[(self._escalation - 1) % len(RECOVERY_CYCLE)]

    def _plan_dodge(self, inputs: ExploreInputs, cause: str, kind: str | None, recent: bool) -> str | None:
        """Fija signo, duración y retroceso de la esquiva; devuelve el tipo final (3 puntos si no hay hueco)."""
        cfg, view, free = self._cfg, inputs.view, inputs.free_side
        unseen = cause in ("SIN_PROGRESO", "SIN_AVANCE_CONFIRMADO", "GUARDIAN_BLOQUEA")
        if kind is None and free is not None and abs(free) <= SIGN_EPS and (unseen or self._too_close(view)):
            kind = KIND_THREE  # sin hueco delante y pegado o atascado: atrás y adelante; si no, esquiva normal
        flip = kind == KIND_OPPOSITE or (unseen and free is None)
        sign = -self._last_sign if flip else self._pick_sign(view, recent, free)
        # Nunca marcha atrás a ciegas si la API pide esquivar; el tope MAX_BACK_S se aplica al retroceder.
        self._force_back = (unseen or kind == KIND_THREE) and not inputs.forced_dodge
        self._last_sign, self._turn_kind = sign, kind
        self._turn_steer = sign * cfg.turn_steer_deg
        self._turn_s = {KIND_LONG: cfg.long_turn_s, KIND_OPPOSITE: cfg.long_turn_s * OPPOSITE_TURN_FACTOR
                        }.get(kind, 0.0) or self._rng.uniform(cfg.turn_min_s, cfg.turn_max_s)
        self._unstick = cause in ("SIN_PROGRESO", "SIN_AVANCE_CONFIRMADO") and not inputs.forced_dodge
        self._look, self._looked = (inputs.range_degraded or view.distance_cm is None) and not inputs.forced_dodge, False
        self._stop_s = self._initial_stop_s(view, kind)
        return kind

    def _initial_stop_s(self, view: ObstacleView, kind: str | None) -> float:
        """Parada al abrir la esquiva: larga solo con el obstáculo pegado; breve para mirar si la vista es dudosa."""
        cfg = self._cfg
        if kind == KIND_WAIT:
            return cfg.recovery_wait_s
        if self._is_immediate(view) or self._too_close(view):
            return cfg.stop_s
        return cfg.look_s if self._look else cfg.soft_stop_s

    def _start_dodge(self, inputs: ExploreInputs, cause: str) -> ExploreCommand:
        now, view = inputs.now, inputs.view
        recent = now - self._last_block < RECENT_DODGE_S
        self._last_block = now
        self._blocks.append(now)
        escalated_kind = self._escalate(now)
        kind = self._plan_dodge(inputs, cause, escalated_kind, recent)
        self._state, self._phase, self._phase_end = S_DODGE, P_STOP, now + self._stop_s
        self._rebacks, self._waited = 0, False
        self._reset_progress()
        stuck = escalated_kind is not None or cause in ("SIN_PROGRESO", "SIN_AVANCE_CONFIRMADO", "GUARDIAN_BLOQUEA")
        self._recoveries += 1 if stuck else 0
        self._say("ATASCADO" if stuck else ("PRECIPICIO" if view.cliff else "OBSTACULO"))
        forget = kind == KIND_FORGET
        why = f"{cause}: paro ({view.reason})" + ("; recuperación: olvido de memoria cercana" if forget else "")
        if kind == KIND_WAIT:
            why = f"{cause}: espera corta de recuperación ({view.reason})"
        return ExploreCommand(A_STOP, 0.0, 0.0, None, S_DODGE, why, clear_memory=forget)

    def _grant_back(self, now: float) -> float:
        """Segundos de marcha atrás concedidos ahora (0 si se agotó el presupuesto de la ventana).

        Soltarse de un atasco por falta de avance usa un presupuesto propio y tramos de hasta ``unstick_back_s``
        (una rueda trabada necesita ~2 s seguidos); el resto, el tramo corto de siempre (<= MAX_BACK_S)."""
        cfg = self._cfg
        log, budget, step = ((self._unstick_log, cfg.unstick_budget_s, cfg.unstick_back_s) if self._unstick
                             else (self._back_log, cfg.max_back_budget_s, min(cfg.back_s, MAX_BACK_S)))
        while log and now - log[0][0] > cfg.stuck_window_s:
            log.popleft()
        grant = min(step, budget - sum(duration for _, duration in log))
        if grant <= SIGN_EPS:
            return 0.0
        log.append((now, grant))
        return grant

    def _dodge(self, inputs: ExploreInputs) -> ExploreCommand:
        now, cfg = inputs.now, self._cfg
        if self._phase == P_STOP and now >= self._phase_end:
            # Se gira hacia delante; solo se retrocede (a ciegas) si el obstáculo está pegado.
            needs_back = self._force_back or self._too_close(inputs.view)
            granted = self._grant_back(now) if needs_back else 0.0
            if granted > 0.0:
                self._phase, self._phase_end = P_BACK, now + granted
            elif needs_back and inputs.view.cliff is not None and not self._waited:
                # Precipicio y sin marcha atrás: espera corta parado (nunca avanzar). Pegado a un obstáculo se gira
                # despacio en vez de esperar (la espera solo sumaba tiempo parado sin motivo).
                self._waited, self._phase_end = True, now + cfg.recovery_wait_s
            else:
                self._begin_turn(inputs, now)
        if self._phase == P_BACK and now >= self._phase_end:
            self._begin_turn(inputs, now)
        if self._phase == P_TURN and self._too_close(inputs.view) and self._rebacks < MAX_REBACKS:
            # Un coche no gira parado: si sigue bloqueado, otro tramo atrás con la dirección contraria.
            granted = self._grant_back(now)
            if granted > 0.0:
                self._rebacks += 1
                self._phase, self._phase_end = P_BACK, now + granted
        if self._phase == P_TURN and now >= self._phase_end:
            self._state = S_ADVANCE
            cmd = self._advance(inputs)
            if cmd.state == S_ADVANCE and not self._speech_q:
                self._say("SIGO")
            return cmd
        if self._phase == P_STOP:
            why = ("esquivando: mirando hacia el lado del giro antes de girar" if self._look
                   else "esquivando: parado antes de maniobrar")
            return ExploreCommand(A_STOP, 0.0, 0.0, self._look_camera(), S_DODGE, why)
        if self._phase == P_BACK:
            # Marcha atrás con la dirección CONTRARIA: así el morro gira hacia el lado de la esquiva.
            return ExploreCommand(A_BACK, cfg.back_speed, -self._turn_steer, self._look_camera(), S_DODGE,
                                  f"esquivando: retroceso corto (<= {MAX_BACK_S} s, sin sensor trasero)")
        return self._turn_command(inputs.view, now)

    def _look_camera(self) -> tuple[float, float] | None:
        """Cámara hacia el lado del giro (+ = derecha) mientras la esquiva se decide sin ultrasonido fiable."""
        if not self._look:
            return None
        sign = 1.0 if self._turn_steer > 0 else -1.0
        return (sign * self._cfg.degraded_pan_deg, self._cfg.floor_tilt_deg)

    def _begin_turn(self, inputs: ExploreInputs, now: float) -> None:
        """Empieza el giro. Con vista degradada, si la cámara (apuntando al lado del giro) ve obstáculo, gira al otro."""
        self._phase, self._phase_end = P_TURN, now + self._turn_s
        vision = inputs.view.vision
        if self._look and not self._looked and vision is not None and vision.blocked is True:
            self._turn_steer, self._last_sign = -self._turn_steer, -self._last_sign
            self._prefix = "lado del giro ocupado según la cámara: "
        self._looked = True

    def _too_close(self, view: ObstacleView) -> bool:
        close = view.distance_cm is not None and view.distance_cm < self._cfg.too_close_cm
        vision = view.vision
        # Sin ultrasonido, la cámara llena de obstáculo (score alto) es la única señal de «pegado».
        blind_close = (view.distance_cm is None and vision is not None and vision.blocked is True
                       and vision.score >= BLIND_CLOSE_SCORE)
        return view.cliff is not None or close or blind_close

    def _can_creep(self, view: ObstacleView, now: float) -> bool:
        """Pegado pero sin marcha atrás posible (presupuesto o tramos agotados): girar muy despacio, no quedarse parado."""
        log, budget = ((self._unstick_log, self._cfg.unstick_budget_s) if self._unstick
                       else (self._back_log, self._cfg.max_back_budget_s))
        remaining = budget - sum(d for t, d in log if now - t <= self._cfg.stuck_window_s)
        exhausted = remaining <= SIGN_EPS or self._rebacks >= MAX_REBACKS
        near = view.distance_cm is not None and view.distance_cm < self._cfg.stop_cm / 2.0
        return exhausted and view.cliff is None and view.distance_cm is not None and not near  # sin eco no se repta

    def _turn_command(self, view: ObstacleView, now: float) -> ExploreCommand:
        cfg = self._cfg
        side = "derecha" if self._turn_steer > 0 else "izquierda"
        speed = cfg.turn_speed * (CONFIRM_SPEED_FACTOR * 3 if view.verdict == VERDICT_BLOCKED else 1.0)
        if self._look and (view.vision is None or view.vision.blocked is None):
            speed *= cfg.blind_turn_factor  # lado no observado: no avanzar a ciegas a la misma velocidad
        if self._too_close(view):
            # Pegado a un obstáculo o con precipicio: nunca hacia delante a velocidad normal; sin marcha atrás
            # disponible solo se repta despacio (el giro parado no mueve el coche y acababa en un atasco).
            speed = cfg.turn_speed * cfg.creep_turn_factor if self._can_creep(view, now) else 0.0
        return ExploreCommand(A_TURN, speed, self._turn_steer, self._look_camera(), S_DODGE,
                              f"{KIND_LABEL[self._turn_kind]} hacia la {side}")
