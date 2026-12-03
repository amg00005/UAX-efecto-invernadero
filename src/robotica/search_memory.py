"""Memoria corta de obstáculos y vigilante de la huella del chasis (modo búsqueda).

El ultrasonido y la cámara solo ven un cono delante; al girar o esquivar, los costados y las
esquinas del chasis barren zonas que ya nadie mira. Aquí se guardan unos segundos los puntos que
se vieron (en la pose estimada de la odometría, convención del MAPA: x, y a la derecha, rumbo
horario) y ``MotionGuard`` comprueba que la huella barrida por el chasis al ejecutar una orden
(modelo de bicicleta) no pasa a menos de un margen de ellos. Si pasa, prueba otra dirección, la
marcha atrás o reduce la velocidad. El punto de la pose es el eje trasero. Solo AÑADE cautela:
nunca desbloquea nada ni consulta a la API.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace

from robotica.explore import A_ADVANCE, A_BACK, A_STOP, A_TURN, ExploreCommand

WHEELBASE_CM = 9.5
SENSOR_AHEAD_CM = 12.0  # del eje trasero al ultrasonido
BODY_REAR_CM, BODY_FRONT_CM, BODY_HALF_W_CM = -10.0, 15.0, 8.5  # chasis ~25 x 17 cm (con holgura)
SIDE_COLUMN_DEG = 30.0  # rumbo de las columnas laterales de la cámara respecto a su eje
MIN_SIDE_FRACTION = 0.05
MAX_STEER_DEG = 25.0
WING_CM = 4.0  # un eco es un punto: se supone el obstáculo al menos así de ancho a cada lado

Pose = tuple[float, float, float]


@dataclass(frozen=True)
class MemoryConfig:
    ttl_s: float = 6.0  # puntos de la cámara (aproximados)
    ttl_range_s: float = 40.0  # puntos del ultrasonido (medidos): duran más
    margin_cm: float = 5.0  # separación mínima exigida entre la huella y un punto recordado
    slow_margin_cm: float = 8.0  # por debajo se reduce la velocidad
    slow_factor: float = 0.8
    look_ahead_cm: float = 10.0
    step_cm: float = 2.0
    max_points: int = 120
    max_range_cm: float = 130.0  # puntos más lejos del robot no cuentan
    back_speed: float = 0.3
    min_speed: float = 0.2
    hard_margin_cm: float = 3.5  # si ninguna opción llega al margen, la mejor que supere esto (despacio)


def _rect_distance(px: float, py: float) -> float:
    dx = max(BODY_REAR_CM - px, 0.0, px - BODY_FRONT_CM)
    dy = max(-BODY_HALF_W_CM - py, 0.0, py - BODY_HALF_W_CM)
    return math.hypot(dx, dy)


def _advance(pose: Pose, steer_deg: float, ds: float) -> Pose:
    """Pose tras recorrer ``ds`` cm (negativo = marcha atrás) con la dirección dada (+ = derecha = rumbo horario)."""
    x, y, heading = pose
    dtheta = ds * math.tan(math.radians(steer_deg)) / WHEELBASE_CM
    mid = math.radians(heading) + dtheta / 2.0
    return x + ds * math.cos(mid), y + ds * math.sin(mid), heading + math.degrees(dtheta)


class ObstacleMemory:
    def __init__(self, config: MemoryConfig = MemoryConfig()) -> None:
        self._cfg = config
        self._points: list[tuple[float, float, float]] = []  # x, y, caducidad

    def __len__(self) -> int:
        return len(self._points)

    def add(self, now: float, x: float, y: float, *, ttl_s: float | None = None) -> None:
        if not (math.isfinite(x) and math.isfinite(y)):
            return
        kept = [p for p in self._points if p[2] >= now and math.hypot(p[0] - x, p[1] - y) > 3.0]
        kept.append((x, y, now + (self._cfg.ttl_s if ttl_s is None else ttl_s)))
        self._points = kept[-self._cfg.max_points:]

    def observe(self, now: float, pose: Pose, distance_cm: float | None, vision: object, pan_deg: float,
                blocked_default_cm: float = 30.0) -> None:
        """Guarda lo que ven el ultrasonido (delante) y la cámara (centro y laterales, con su orientación)."""
        x, y, heading = pose
        sx, sy = _advance(pose, 0.0, SENSOR_AHEAD_CM)[:2]
        if distance_cm is not None and 0.0 < distance_cm < self._cfg.max_range_cm:
            self._add_wide(now, sx, sy, heading, distance_cm)
        if vision is None:
            return
        facing = heading + pan_deg  # el servo positivo mira a la derecha (horario)
        if getattr(vision, "blocked", None) is True:
            near = distance_cm if distance_cm is not None else blocked_default_cm
            self._add_polar(now, sx, sy, facing, min(near, blocked_default_cm * 1.5))
        for fraction, sign in ((getattr(vision, "left", 0.0), -1.0), (getattr(vision, "right", 0.0), 1.0)):
            if fraction >= MIN_SIDE_FRACTION:
                self._add_polar(now, sx, sy, facing + sign * SIDE_COLUMN_DEG, max(25.0, 70.0 - 120.0 * fraction))

    def _add_wide(self, now: float, sx: float, sy: float, bearing_deg: float, dist: float) -> None:
        rad = math.radians(bearing_deg)
        px, py = sx + dist * math.cos(rad), sy + dist * math.sin(rad)
        for offset in (-WING_CM, 0.0, WING_CM):
            self.add(now, px - offset * math.sin(rad), py + offset * math.cos(rad), ttl_s=self._cfg.ttl_range_s)

    def _add_polar(self, now: float, sx: float, sy: float, bearing_deg: float, dist: float,
                   ttl_s: float | None = None) -> None:
        rad = math.radians(bearing_deg)
        self.add(now, sx + dist * math.cos(rad), sy + dist * math.sin(rad), ttl_s=ttl_s)

    def clearance(self, now: float, pose: Pose, steer_deg: float, reverse: bool) -> tuple[float, float]:
        """(separación mínima a lo largo de la trayectoria, separación en el sitio actual), en cm."""
        cfg = self._cfg
        live = [(px, py) for px, py, t in self._points if t >= now
                and math.hypot(px - pose[0], py - pose[1]) <= cfg.max_range_cm]
        if not live:
            return math.inf, math.inf
        sign = -1.0 if reverse else 1.0
        best, start = math.inf, math.inf
        for i in range(int(cfg.look_ahead_cm / cfg.step_cm) + 1):
            cx, cy, ch = _advance(pose, steer_deg, sign * i * cfg.step_cm)
            c, s = math.cos(math.radians(ch)), math.sin(math.radians(ch))
            here = min(_rect_distance((px - cx) * c + (py - cy) * s, -(px - cx) * s + (py - cy) * c)
                       for px, py in live)
            best = min(best, here)
            start = here if i == 0 else start
        return best, start


class MotionGuard:
    """Revisa cada orden de movimiento contra la memoria; devuelve la orden segura (o la misma)."""

    def __init__(self, memory: ObstacleMemory, config: MemoryConfig = MemoryConfig()) -> None:
        self.memory, self._cfg = memory, config
        self.vetoes = 0

    def review(self, now: float, pose: Pose, cmd: ExploreCommand) -> ExploreCommand:
        if cmd.action not in (A_ADVANCE, A_TURN, A_BACK) or cmd.speed <= 0.0 or len(self.memory) == 0:
            return cmd
        steer = max(-MAX_STEER_DEG, min(MAX_STEER_DEG, cmd.steer_deg))
        reverse = cmd.action == A_BACK
        wanted, start = self.memory.clearance(now, pose, steer, reverse)
        if self._ok(wanted, start):
            return self._slowed(cmd, wanted)
        choice = self._alternative(now, pose, steer, reverse)
        self.vetoes += 1
        if choice is None:
            return replace(cmd, action=A_STOP, speed=0.0, steer_deg=0.0,
                           reason="memoria: la huella rozaría un obstáculo recordado; parado")
        new_steer, new_reverse, clearance = choice
        speed = self._cfg.back_speed if new_reverse else max(self._cfg.min_speed, cmd.speed)
        action = A_BACK if new_reverse else (A_ADVANCE if cmd.action == A_ADVANCE else A_TURN)
        return self._slowed(replace(cmd, action=action, speed=speed, steer_deg=new_steer,
                                    reason=f"memoria: cambio de maniobra para no rozar ({cmd.reason[:60]})"), clearance)

    def _ok(self, clearance: float, start: float) -> bool:
        return clearance >= self._cfg.margin_cm or (start < self._cfg.margin_cm and clearance >= start - 0.05)

    def _slowed(self, cmd: ExploreCommand, clearance: float) -> ExploreCommand:
        if clearance < self._cfg.slow_margin_cm and cmd.action != A_BACK:
            return replace(cmd, speed=max(self._cfg.min_speed, cmd.speed * self._cfg.slow_factor))
        return cmd

    def _alternative(self, now: float, pose: Pose, steer: float, reverse: bool
                     ) -> tuple[float, bool, float] | None:
        sgn = 1.0 if steer >= 0 else -1.0
        options = [(-steer, reverse), (sgn * 15.0, reverse), (-sgn * 15.0, reverse), (0.0, reverse),
                   (-steer, not reverse), (steer, not reverse), (0.0, not reverse)]
        best: tuple[float, bool, float] | None = None
        for alt_steer, alt_rev in options:
            clearance, start = self.memory.clearance(now, pose, alt_steer, alt_rev)
            if self._ok(clearance, start):
                return alt_steer, alt_rev, clearance
            if clearance >= self._cfg.hard_margin_cm and (best is None or clearance > best[2]):
                best = (alt_steer, alt_rev, clearance)
        return best
