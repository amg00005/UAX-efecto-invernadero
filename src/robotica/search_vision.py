"""Percepción por cámara del modo búsqueda: espacio libre y candidatos a residuo.

Cada ``every`` ciclos se toma un fotograma: ``VisionFreeSpace`` (barato, en el bucle) valora
el suelo libre y un clasificador local marca candidatos a residuo. El clasificador puede ir en
un hilo (en el robot real tarda cientos de ms) o síncrono (simulador y pruebas, deterministas).
Un candidato exige ``confirmations`` observaciones seguidas con confianza suficiente. Si la
cámara o la calibración fallan, no hay visión (``None``): el control sigue más despacio.
"""

from __future__ import annotations

import logging
import threading
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from robotica.camera_grabber import Frame
from robotica.vision_obstacle import VisionAssessment, VisionFreeSpace
from robotica.waste_classes import CLEAN_CLASS

LOGGER = logging.getLogger(__name__)
MAX_RESULT_AGE_S = 1.5


@dataclass(frozen=True)
class Perception:
    vision: VisionAssessment | None
    candidate: bool
    category: str | None
    frame: Frame | None


class SearchPerception:
    def __init__(self, grab_frame: Callable[[], Frame | None], classify_frame: Callable[[Frame], Any] | None, *,
                 monotonic: Callable[[], float], every: int = 3, min_conf: float = 0.75, confirmations: int = 2,
                 threaded: bool = False, log: Callable[[str], None] = lambda text: None,
                 free_space: VisionFreeSpace | None = None) -> None:
        self._grab, self._classify, self._mono = grab_frame, classify_frame, monotonic
        self._every, self._min_conf, self._confirmations = max(1, every), min_conf, max(1, confirmations)
        self._log = log
        self._space = free_space or VisionFreeSpace()
        self._calibrated = False
        self._vision: VisionAssessment | None = None
        self._frame: Frame | None = None
        self._streak, self._category, self._seen_at = 0, None, None
        self._lock = threading.Lock()
        self._threaded, self._worker_busy = threaded, False
        self._classify_failed = False

    @property
    def has_vision(self) -> bool:
        return self._calibrated

    def calibrate(self) -> bool:
        """Calibra el suelo libre con un fotograma; False (y se sigue sin visión) si no es posible."""
        try:
            frame = self._grab()
            if frame is None:
                raise ValueError("la cámara no dio fotograma")
            self._space.calibrate(frame)
        except Exception as error:  # noqa: BLE001 - sin visión, no sin robot
            self._log(f"AVISO: sin visión de obstáculos ({type(error).__name__}: {str(error)[:80]}); "
                      "el robot avanzará más despacio apoyándose en el ultrasonido")
            return False
        self._calibrated = True
        self._frame = frame
        return True

    def last_frame(self) -> Frame | None:
        return self._frame

    def fresh_frame(self) -> Frame | None:
        try:
            frame = self._grab()
        except Exception as error:  # noqa: BLE001
            self._log(f"aviso: fallo de cámara al inspeccionar ({type(error).__name__})")
            frame = None
        return frame or self._frame

    def update(self, cycle: int) -> Perception:
        if cycle % self._every == 0:
            self._observe()
        with self._lock:
            fresh = self._seen_at is not None and self._mono() - self._seen_at <= MAX_RESULT_AGE_S
            candidate = fresh and self._streak >= self._confirmations
            return Perception(self._vision, candidate, self._category if candidate else None, self._frame)

    def _observe(self) -> None:
        try:
            frame = self._grab()
        except Exception as error:  # noqa: BLE001
            self._log(f"aviso: fallo de cámara ({type(error).__name__})")
            frame = None
        if frame is None:
            self._vision = None
            return
        self._frame = frame
        self._vision = self._space.assess(frame) if self._calibrated else None
        if self._classify is None:
            return
        if not self._threaded:
            self._classify_into(frame)
        elif not self._worker_busy:
            self._worker_busy = True
            threading.Thread(target=self._classify_into, args=(frame,), name="busqueda-residuos",
                             daemon=True).start()

    def _classify_into(self, frame: Frame) -> None:
        try:
            result = self._classify(frame)  # type: ignore[misc]
            residue = result.category not in (None, CLEAN_CLASS) and float(result.confidence) >= self._min_conf
            category = result.category
        except Exception as error:  # noqa: BLE001
            residue, category = False, None
            if not self._classify_failed:
                self._classify_failed = True
                self._log(f"aviso: el clasificador de fotogramas falla ({type(error).__name__})")
        with self._lock:
            self._streak = self._streak + 1 if residue else 0
            self._category = category if residue else None
            self._seen_at = self._mono()
            self._worker_busy = False
