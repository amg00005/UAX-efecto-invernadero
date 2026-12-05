"""Detección lógica de atasco: motores mandando avanzar sin que cambie la distancia.

Si se ordena avance y la distancia del ultrasonido no varía al menos
``min_change_cm`` durante ``window_s`` segundos, se considera atasco (choque,
rampa o rueda patinando). Solo se vigila por debajo de ``max_range_cm``: más
lejos, el ultrasonido puede leer siempre lo mismo aunque el robot avance, y eso
no es evidencia de atasco.

Es una regla lógica: la parada la ejecuta el ``StopArbiter``, no esta clase.
"""

from __future__ import annotations

from collections.abc import Callable
import math
import time


class StallDetector:
    def __init__(
        self,
        *,
        window_s: float,
        min_change_cm: float,
        max_range_cm: float,
        monotonic: Callable[[], float] = time.monotonic,
    ) -> None:
        for name, value in (
            ("window_s", window_s),
            ("min_change_cm", min_change_cm),
            ("max_range_cm", max_range_cm),
        ):
            if not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
                raise ValueError(f"{name} debe ser un número positivo")
        self._window_s = float(window_s)
        self._min_change_cm = float(min_change_cm)
        self._max_range_cm = float(max_range_cm)
        self._monotonic = monotonic
        self._reference_cm: float | None = None
        self._since: float | None = None

    def reset(self) -> None:
        """Olvida la referencia: se llama al parar, al rearmar o al empezar una ronda."""
        self._reference_cm = None
        self._since = None

    def update(self, *, driving: bool, distance_cm: float | None) -> bool:
        """Devuelve True si hay atasco con esta nueva lectura."""
        if not driving:
            self.reset()
            return False
        if distance_cm is None or not math.isfinite(distance_cm) or distance_cm > self._max_range_cm:
            # Sin lectura fiable no hay evidencia de atasco ni de avance.
            self.reset()
            return False
        now = self._monotonic()
        if self._reference_cm is None or abs(distance_cm - self._reference_cm) >= self._min_change_cm:
            # Primera lectura o el robot se ha movido: nueva referencia.
            self._reference_cm = distance_cm
            self._since = now
            return False
        assert self._since is not None
        return now - self._since >= self._window_s