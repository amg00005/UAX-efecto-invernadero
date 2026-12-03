"""Clasificador ligero de espacio libre basado en histogramas de luminancia.

No sustituye a ``VisionFreeSpace``: devuelve ``None`` sin un modelo válido.
La carga de modelos NPZ usa numpy de forma opcional; la inferencia del modelo
ya cargado usa solo biblioteca estándar.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path

from robotica.camera_grabber import Frame


@dataclass(frozen=True)
class FreeSpaceModel:
    free_mean: tuple[float, ...]
    blocked_mean: tuple[float, ...]
    bins: int

    def __post_init__(self) -> None:
        if self.bins < 2 or len(self.free_mean) != self.bins or len(self.blocked_mean) != self.bins:
            raise ValueError("modelo de histogramas inválido")


def histogram(frame: Frame, bins: int) -> tuple[float, ...]:
    """Histograma RGB medio normalizado; una característica por intervalo."""
    if bins < 2:
        raise ValueError("bins debe ser >= 2")
    counts = [0] * bins
    for index in range(0, len(frame.rgb), 3):
        luma = (299 * frame.rgb[index] + 587 * frame.rgb[index + 1] + 114 * frame.rgb[index + 2]) // 1000
        counts[min(bins - 1, luma * bins // 256)] += 1
    total = frame.width * frame.height
    return tuple(count / total for count in counts)


def _distance(left: tuple[float, ...], right: tuple[float, ...]) -> float:
    return math.sqrt(sum((a - b) ** 2 for a, b in zip(left, right)))


def predict_free_space(frame: Frame | None, model: FreeSpaceModel | None) -> tuple[bool | None, float]:
    """Devuelve (bloqueado, confianza) o (None, 0) si no hay modelo/caso útil."""
    if frame is None or model is None:
        return None, 0.0
    features = histogram(frame, model.bins)
    free, blocked = _distance(features, model.free_mean), _distance(features, model.blocked_mean)
    total = free + blocked
    if total <= 1e-12:
        return None, 0.0
    is_blocked = blocked < free
    return is_blocked, round(abs(free - blocked) / total, 3)


def load_npz(path: Path) -> FreeSpaceModel:
    """Carga un modelo exportado por la herramienta; numpy es opcional."""
    try:
        import numpy as np
    except ImportError as error:
        raise RuntimeError("falta numpy: instala el extra opcional de IA para cargar .npz") from error
    with np.load(path, allow_pickle=False) as data:
        return FreeSpaceModel(tuple(float(x) for x in data["free_mean"]),
                              tuple(float(x) for x in data["blocked_mean"]), int(data["bins"]))
