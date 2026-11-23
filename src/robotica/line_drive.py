"""Modo LINEA: seguir la línea con los grises sin perder la prioridad del obstáculo.

En cada ciclo, en este orden:

1. **Obstáculo** (``AutonomyPolicy`` en modo ``ESPERAR``): si pide parar, se para,
   sea cual sea la línea. Reanuda solo cuando la vía sigue libre el tiempo de
   confirmación; al reanudar se reinicia el seguimiento de línea para no arrastrar
   tiempos de la espera.
2. **Línea** (``LineFollowPolicy``): dirección según la posición de la línea y
   velocidad reducida en curva.
3. **Bahía**: si la línea indica ``STATION``, se para (estado ``STATION``) y la
   misión pasa a inspeccionar.

Si la línea se pierde más de lo permitido, el estado pasa a ``BLOCKED`` (la misión
enclava la parada; no busca girando). Una lectura de grises no válida para el robot
en ese ciclo. El tiempo sin ver la línea lo cuenta esta clase aparte, y solo se
reinicia cuando la línea se vuelve a ver de verdad: ni las lecturas inválidas ni las
esperas por obstáculo lo ponen a cero, así que parpadeos del sensor fuera de la línea
no pueden alargar el avance a ciegas más allá de ``max_lost_s``. Sin marcha atrás. Es lógica pura: no lee sensores ni mueve motores.
"""

from __future__ import annotations

from dataclasses import replace

from robotica.autonomy import (
    MIN_SPEED, AutonomyConfig, AutonomyPolicy, DriveCommand, DriveMode, MotionState,
)
from robotica.line_follow import LineFollowPolicy, LineState

GrayReadings = tuple[float | None, float | None, float | None]


class LineDrivePolicy:
    def __init__(self, autonomy: AutonomyConfig, line: LineFollowPolicy) -> None:
        if not isinstance(autonomy, AutonomyConfig):
            raise ValueError("autonomy debe ser AutonomyConfig")
        if not isinstance(line, LineFollowPolicy):
            raise ValueError("line debe ser LineFollowPolicy")
        # La espera ante obstáculo usa siempre ESPERAR: en la pista no se esquiva.
        self._obstacle = AutonomyPolicy(replace(autonomy, mode=DriveMode.ESPERAR))
        self._line = line
        self._cruise = autonomy.cruise_speed
        self._was_stopped = True
        self._blocked_reason: str | None = None
        # La bahía también queda enclavada: reanudar exige una política nueva.
        self._station_reason: str | None = None
        self._max_unseen_s = line.config.max_lost_s
        self._unseen_since_s: float | None = None

    def step(self, distance_cm: float | None, now_s: float, gray: GrayReadings | None = None) -> DriveCommand:
        if self._blocked_reason is not None:
            return DriveCommand(0.0, 0.0, MotionState.BLOCKED, self._blocked_reason)
        if self._station_reason is not None:
            return DriveCommand(0.0, 0.0, MotionState.STATION, self._station_reason)
        obstacle = self._obstacle.step(distance_cm, now_s)
        if obstacle.speed <= 0:
            self._was_stopped = True
            return DriveCommand(0.0, 0.0, obstacle.state, obstacle.reason)
        if self._was_stopped:
            self._line.reset()
            self._was_stopped = False
        left, center, right = gray if gray is not None else (None, None, None)
        line = self._line.step(left, center, right, now_s)
        if self._line_unseen_too_long(line, now_s):
            self._blocked_reason = "LINE_NOT_SEEN_TIMEOUT"
            return DriveCommand(0.0, 0.0, MotionState.BLOCKED, self._blocked_reason)
        return self._from_line(line)

    def _line_unseen_too_long(self, line, now_s: float) -> bool:
        if line.state is LineState.FOLLOWING:
            self._unseen_since_s = None
            return False
        if self._unseen_since_s is None:
            self._unseen_since_s = now_s
        return now_s - self._unseen_since_s > self._max_unseen_s

    def _from_line(self, line) -> DriveCommand:
        if line.state is LineState.STATION:
            self._station_reason = line.reason or "STATION_REACHED"
            return DriveCommand(0.0, 0.0, MotionState.STATION, self._station_reason)
        if line.speed_factor <= 0:
            if line.state is LineState.LINE_LOST:
                self._blocked_reason = line.reason or "LINE_LOST"
                return DriveCommand(0.0, 0.0, MotionState.BLOCKED, self._blocked_reason)
            return DriveCommand(0.0, 0.0, MotionState.HOLD, line.reason or "GRAYSCALE_INVALID")
        # Por debajo de MIN_SPEED los motores no vencen la carga: no se baja de ahí.
        speed = max(MIN_SPEED, self._cruise * line.speed_factor)
        return DriveCommand(min(speed, self._cruise), line.steer_deg, MotionState.CRUISE, line.reason)
