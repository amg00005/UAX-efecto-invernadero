"""Localiza y fusiona avistamientos de residuos sin controlar el robot."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Iterable

from robotica.floor_projection import CameraCalibration


@dataclass(frozen=True)
class MapPose:
    x_cm: float
    y_cm: float
    heading_deg: float


@dataclass(frozen=True)
class Sighting:
    x_cm: float
    y_cm: float
    uncertainty_cm: float


def locate_residue(u: float, v: float, pan_deg: float, tilt_deg: float, pose: MapPose,
                   calibration: CameraCalibration, odometry_uncertainty_cm: float) -> Sighting:
    """Convierte un centro de detección a coordenadas globales, y positiva a la derecha."""
    floor = calibration.pixel_to_floor(u, v, pan_deg=pan_deg, tilt_deg=tilt_deg)
    if floor is None:
        raise ValueError("el píxel no intersecta el suelo")
    angle = math.radians(pose.heading_deg)
    x = pose.x_cm + floor[0] * math.cos(angle) - floor[1] * math.sin(angle)
    y = pose.y_cm + floor[0] * math.sin(angle) + floor[1] * math.cos(angle)
    uncertainty = max(0.0, odometry_uncertainty_cm) + 0.08 * math.hypot(*floor)
    return Sighting(round(x, 3), round(y, 3), round(uncertainty, 3))


def merge_sightings(sightings: Iterable[Sighting], *, threshold_cm: float = 30.0) -> tuple[Sighting, bool]:
    """Fusiona avistamientos próximos con pesos inversos a la incertidumbre."""
    values = tuple(sightings)
    if not values:
        raise ValueError("hace falta al menos un avistamiento")
    same = all(math.hypot(value.x_cm - values[0].x_cm, value.y_cm - values[0].y_cm) <= threshold_cm for value in values[1:])
    if not same:
        return values[0], False
    weights = [1 / max(value.uncertainty_cm, 0.1) ** 2 for value in values]
    total = sum(weights)
    x = sum(value.x_cm * weight for value, weight in zip(values, weights)) / total
    y = sum(value.y_cm * weight for value, weight in zip(values, weights)) / total
    return Sighting(round(x, 3), round(y, 3), round(math.sqrt(1 / total), 3)), True
