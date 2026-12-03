"""Configuración, enganches (hooks), estadísticas y watchdog del modo búsqueda (separado de search_runner)."""

from __future__ import annotations

import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from robotica.explore import ExploreConfig
from robotica.search_inspect import Inspector
from robotica.search_state import RobotStateWriter
from robotica.search_vision import SearchPerception

MAX_FORWARD_SPEED = 0.6
STOP_CM = 30.0  # más margen que la misión: la dirección de un coche necesita sitio para esquivar
TOO_CLOSE_CM = 22.0
MAX_BACK_SPEED = 0.35
MAX_STEER_DEG = 25.0
RESIDUE_AHEAD_CM = 65.0  # el clasificador lo confirma a 25-90 cm (medido en el simulador): punto medio
FORCED_DODGE_CLIFF = "SUELO_DUDOSO: la API pide esquivar esta zona"


def search_explore_config(*, cruise: float, max_s: float, ack_timeout_s: float = 60.0) -> ExploreConfig:
    """Explorador del modo búsqueda: más tolerante al atasco que el de ``ExploreConfig`` (FIN solo si todo falla)."""
    return ExploreConfig(cruise=cruise, max_s=max_s, ack_timeout_s=ack_timeout_s, max_stuck=6,
                         escalation_rounds=3, stuck_window_s=40.0, stop_cm=STOP_CM, too_close_cm=TOO_CLOSE_CM)


@dataclass(frozen=True)
class NavConfig:
    """Ayudas de navegación que se cablean al Explorer (``search_nav``). Todas degradan a «sin información»."""

    enabled: bool = True
    guard_block_cycles: int = 6  # PARADAS seguidas del guardián de chasis (sin alternativa) antes de pedir esquivar (~0,3 s)
    guard_veto_cycles: int = 40  # vetos seguidos (aunque haya alternativa) antes de pedir esquivar (~2 s dando vueltas)
    forget_radius_cm: float = 60.0  # radio de la memoria cercana que se olvida con ``clear_memory``
    heading_refresh_s: float = 1.0  # cada cuánto se recalcula la frontera objetivo (se cachea; se alarga si es lenta)
    free_side_refresh_s: float = 0.2  # cada cuánto se recalcula el lado libre (histograma polar)
    stuck_min_speed_pct: float = 25.0  # por debajo (avance lento cerca de obstáculos) el monitor no decide: poca señal visual
    free_side_min_points: int = 6  # menos puntos recordados que estos: el histograma no es fiable (sin información)
    degraded_on_cycles: int = 30  # lecturas inválidas seguidas del ultrasonido para declarar «degradado» (~1,5 s)
    degraded_off_cycles: int = 15  # lecturas válidas seguidas para volver a la normalidad (histéresis)
    map_width_cm: float = 1000.0
    map_height_cm: float = 1000.0
    map_cell_cm: int = 10
    map_progress_timeout_s: float = 15.0  # sin acercarse a una frontera en este tiempo se descarta
    map_update_s: float = 0.1  # el mapa se alimenta como mucho a este ritmo (la Pi es ~10x más lenta)
    map_publish_s: float = 1.0  # el mapa se publica a ~1 Hz
    map_max_cells: int = 400  # celdas del mapa publicado (acotado: ~8 KiB)
    low_obstacle_cm: float = 30.0  # distancia supuesta de un obstáculo bajo visto solo por la cámara
    cost_budget_s: float = 0.01  # coste máximo por ciclo de la navegación; si se supera, se espacian los cálculos
    log_every: int = 100  # los fallos repetidos de un módulo se registran 1 de cada ``log_every``

    def __post_init__(self) -> None:
        if self.guard_block_cycles < 1 or self.guard_veto_cycles < 1 or self.degraded_on_cycles < 1 or self.degraded_off_cycles < 1:
            raise ValueError("los umbrales en ciclos deben ser >= 1")
        if self.map_max_cells < 0 or self.log_every < 1:
            raise ValueError("map_max_cells >= 0 y log_every >= 1")


@dataclass(frozen=True)
class SearchConfig:
    explore: ExploreConfig = ExploreConfig()
    nav: NavConfig = NavConfig()
    period_s: float = 0.05
    stop_cm: float = 30.0
    slow_cm: float = 65.0
    vision_stop_score: float = 0.8
    min_drive: float = 0.2  # por debajo los motores reales no mueven el coche
    wait_for_ack: bool = True
    ack_poll_s: float = 0.5
    supervisor_poll_s: float = 0.05  # una lectura por ciclo (barata)
    watchdog_s: float = 0.5  # los accesos lentos van en hilos aparte: el bucle debe latir bastante antes
    link_timeout_s: float = 3.0
    ignore_radius_cm: float = 70.0
    max_incidents_per_min: int = 6
    max_cliff_failures: int = 20  # ciclos seguidos sin leer los grises: se deja de fiar y se bloquea
    min_incident_gap_cm: float = 40.0  # entre residuos estimados; >= 30 cm pedidos

    def __post_init__(self) -> None:
        if self.explore.cruise > MAX_FORWARD_SPEED:
            raise ValueError(f"la velocidad de crucero no puede superar {MAX_FORWARD_SPEED}")
        if self.period_s <= 0 or self.max_incidents_per_min < 1:
            raise ValueError("period_s > 0 y max_incidents_per_min >= 1")


@dataclass
class SearchHooks:
    read_distance: Callable[[], float | None]
    drive: Any  # drive_forward, drive_backward, stop
    steering: Any  # set_steering, center
    perception: SearchPerception
    inspector: Inspector
    voice: Any
    odometry: Any
    state_writer: RobotStateWriter
    is_acknowledged: Callable[[str], bool] = lambda incident_id: True
    supervisor_ready: Callable[[], tuple[bool, str]] | None = None
    link_age: Callable[[], float | None] | None = None
    read_grayscale: Callable[[], Any] | None = None
    cliff: Any = None
    aim_camera: Callable[[float, float], None] | None = None
    beat_control: Callable[[], Any] | None = None
    set_armed: Callable[[bool], Any] | None = None
    notify_watchdog: Callable[[], Any] | None = None
    on_cycle: Callable[[], Any] | None = None
    publish: Callable[[dict], Any] | None = None
    log: Callable[[str], None] = lambda text: None


@dataclass
class SearchStats:
    cycles: int = 0
    dodges: int = 0
    incidents: int = 0
    suppressed: int = 0
    unstuck: int = 0
    api_failures: int = 0
    recoveries: int = 0  # recuperaciones de atasco iniciadas por el Explorer
    explored_fraction: float = 0.0
    degraded_cycles: int = 0  # ciclos con el ultrasonido declarado poco fiable
    nav_errors: int = 0  # excepciones de los módulos de navegación (degradadas a «sin información»)
    guard_blocks: int = 0  # veces que el guardián bloqueó varios ciclos seguidos
    max_nav_cost_s: float = 0.0
    states: dict[str, int] = field(default_factory=dict)


class _LoopWatchdog:
    """Si el bucle no avanza en ``limit_s`` (tiempo real): para los motores y enclava la parada."""

    def __init__(self, limit_s: float, on_timeout: Callable[[], None]) -> None:
        self._limit, self._on_timeout = limit_s, on_timeout
        self._stamp = time.monotonic()
        self._done = threading.Event()
        self._thread = threading.Thread(target=self._run, name="busqueda-watchdog", daemon=True)

    def start(self) -> None:
        self._stamp = time.monotonic()
        self._thread.start()

    def touch(self) -> None:
        self._stamp = time.monotonic()

    def stop(self) -> None:
        self._done.set()

    def _run(self) -> None:
        while not self._done.wait(0.1):
            if time.monotonic() - self._stamp > self._limit:
                self._done.set()
                self._on_timeout()
