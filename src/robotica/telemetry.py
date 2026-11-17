"""Contrato puro de telemetría para el panel local de H3.

Solo normaliza estados ya observados; no abre red, no escribe archivos, no lee
la HAT ni emite órdenes. Una instantánea ``SAFE_STOPPED`` o un estado de
distancia ``FRESH`` no acreditan inmovilidad, corte físico, autorización humana
ni una frecuencia real de actualización del panel.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum

from robotica.contracts import ObservationQuality, SensorObservation
from robotica.mission_state import MissionPhase, MissionStatus
from robotica.sensor_ids import ULTRASONIC_FRONT


class LocalDecision(str, Enum):
    """Resultado explícito de la futura inferencia local; nunca viene de la API."""

    UNKNOWN = "UNKNOWN"
    OK = "OK"
    INCIDENCIA = "INCIDENCIA"


class ApiReportState(str, Enum):
    """Disponibilidad del informe externo, separado de la decisión local."""

    NOT_REQUESTED = "NOT_REQUESTED"
    PENDING = "PENDING"
    AVAILABLE = "AVAILABLE"
    UNAVAILABLE = "UNAVAILABLE"


class DistanceState(str, Enum):
    """Cómo debe mostrar el panel la última observación frontal."""

    FRESH = "FRESH"
    STALE = "STALE"
    INVALID = "INVALID"
    UNKNOWN = "UNKNOWN"


def _require_aware_time(name: str, value: object) -> datetime:
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{name} debe incluir zona horaria")
    return value


def _distance_display(
    observation: SensorObservation,
    *,
    now: datetime,
    max_age: timedelta,
) -> tuple[DistanceState, float | None]:
    if observation.quality is ObservationQuality.INVALID:
        return DistanceState.INVALID, None
    if observation.quality is ObservationQuality.UNKNOWN:
        return DistanceState.UNKNOWN, None
    if observation.value is None or observation.value <= 0:
        return DistanceState.INVALID, None
    if not observation.is_fresh(max_age=max_age, now=now):
        return DistanceState.STALE, None
    return DistanceState.FRESH, float(observation.value)


@dataclass(frozen=True)
class TelemetrySnapshot:
    """Datos inmutables que un adaptador de interfaz podrá publicar sin inferir permiso.

    ``distance_cm`` solo está presente cuando ``distance_state`` es ``FRESH``.
    El panel debe conservar ``distance_observed_at`` incluso si el valor quedó
    antiguo para que quien supervise vea cuándo se midió.
    """

    recorded_at: datetime
    mission_phase: MissionPhase
    mission_reason: str
    local_link_connected: bool
    local_decision: LocalDecision
    api_state: ApiReportState
    distance_state: DistanceState
    distance_cm: float | None
    distance_quality: ObservationQuality
    distance_observed_at: datetime

    def __post_init__(self) -> None:
        _require_aware_time("recorded_at", self.recorded_at)
        _require_aware_time("distance_observed_at", self.distance_observed_at)
        if not isinstance(self.mission_phase, MissionPhase):
            raise ValueError("mission_phase debe ser MissionPhase")
        if not isinstance(self.local_link_connected, bool):
            raise ValueError("local_link_connected debe ser booleano")
        if not isinstance(self.local_decision, LocalDecision):
            raise ValueError("local_decision debe ser LocalDecision")
        if not isinstance(self.api_state, ApiReportState):
            raise ValueError("api_state debe ser ApiReportState")
        if not isinstance(self.distance_state, DistanceState):
            raise ValueError("distance_state debe ser DistanceState")
        if not isinstance(self.distance_quality, ObservationQuality):
            raise ValueError("distance_quality debe ser ObservationQuality")
        if not isinstance(self.mission_reason, str) or not self.mission_reason.strip():
            raise ValueError("mission_reason debe ser texto no vacío")
        if self.distance_state is DistanceState.FRESH:
            if not isinstance(self.distance_cm, float):
                raise ValueError("una distancia reciente requiere valor en cm")
        elif self.distance_cm is not None:
            raise ValueError("una distancia no reciente no conserva valor mostrable")


def build_telemetry(
    *,
    mission: MissionStatus,
    distance: SensorObservation,
    local_decision: LocalDecision,
    api_state: ApiReportState,
    now: datetime,
    max_distance_age: timedelta,
) -> TelemetrySnapshot:
    """Construye una vista fail-closed de estado, enlace, decisión y distancia.

    La función no cambia la misión ni interpreta una respuesta externa como
    decisión local. Un dato futuro, antiguo o de calidad no válida nunca sale
    como una distancia actual.
    """
    _require_aware_time("now", now)
    if not isinstance(mission, MissionStatus):
        raise ValueError("mission debe ser MissionStatus")
    if not isinstance(distance, SensorObservation):
        raise ValueError("distance debe ser SensorObservation")
    if not isinstance(local_decision, LocalDecision):
        raise ValueError("local_decision debe ser LocalDecision")
    if not isinstance(api_state, ApiReportState):
        raise ValueError("api_state debe ser ApiReportState")
    if not isinstance(max_distance_age, timedelta) or max_distance_age <= timedelta(0):
        raise ValueError("max_distance_age debe ser un timedelta positivo")
    if distance.sensor_id != ULTRASONIC_FRONT:
        raise ValueError(f"distance debe venir de {ULTRASONIC_FRONT}")
    if distance.unit != "cm":
        raise ValueError("distance debe estar en cm")

    distance_state, distance_cm = _distance_display(distance, now=now, max_age=max_distance_age)
    return TelemetrySnapshot(
        recorded_at=now,
        mission_phase=mission.phase,
        mission_reason=mission.reason,
        local_link_connected=mission.local_link_connected,
        local_decision=local_decision,
        api_state=api_state,
        distance_state=distance_state,
        distance_cm=distance_cm,
        distance_quality=distance.quality,
        distance_observed_at=distance.observed_at,
    )
