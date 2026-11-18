"""Buzón seguro entre hilos entre el panel web y el bucle de la misión.

El panel solo deposita **intenciones** (``INICIO``, ``PARADA``) y latidos, y lee
la última instantánea publicada. Nunca envía órdenes de motor. ``PARADA`` se
aplica en el acto sobre el árbitro de paradas, sin esperar al bucle de la
misión; ``INICIO`` queda en cola para que la misión lo valide.

Este módulo no abre red, no toca hardware y no escribe archivos.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
import re
import threading
import time
from typing import Any

from robotica.stop_arbiter import StopArbiter, StopSource

_ID_PATTERN = re.compile(r"[A-Za-z0-9_-]{1,64}")
MAX_PENDING_STARTS = 4


@dataclass(frozen=True)
class StartRequest:
    intent_id: str
    received_monotonic: float


@dataclass(frozen=True)
class BusReply:
    accepted: bool
    reason: str


class ControlBus:
    def __init__(self, *, arbiter: StopArbiter, monotonic: Callable[[], float] = time.monotonic) -> None:
        self._arbiter = arbiter
        self._monotonic = monotonic
        self._lock = threading.Lock()
        self._snapshot: dict[str, Any] = {"mission_phase": "IDLE", "mission_reason": "NOT_STARTED"}
        self._pending_starts: list[StartRequest] = []
        self._last_heartbeat: float | None = None

    # --- lado del panel -------------------------------------------------
    def submit_start(self, intent_id: str) -> BusReply:
        if not isinstance(intent_id, str) or not _ID_PATTERN.fullmatch(intent_id):
            return BusReply(False, "INVALID_INTENT_ID")
        with self._lock:
            if len(self._pending_starts) >= MAX_PENDING_STARTS:
                return BusReply(False, "TOO_MANY_PENDING_STARTS")
            self._pending_starts.append(StartRequest(intent_id, self._monotonic()))
        return BusReply(True, "START_QUEUED")

    def submit_stop(self, intent_id: str) -> BusReply:
        """La parada se aplica aunque el identificador sea inválido."""
        valid = isinstance(intent_id, str) and _ID_PATTERN.fullmatch(intent_id) is not None
        self._arbiter.request(StopSource.PANEL, f"PANEL_STOP:{intent_id}" if valid else "PANEL_STOP")
        return BusReply(True, "STOP_LATCHED")

    def heartbeat(self) -> BusReply:
        with self._lock:
            self._last_heartbeat = self._monotonic()
        return BusReply(True, "HEARTBEAT_RECORDED")

    def latest(self) -> dict[str, Any]:
        with self._lock:
            return dict(self._snapshot)

    # --- lado de la misión ----------------------------------------------
    def publish(self, snapshot: Mapping[str, Any]) -> None:
        with self._lock:
            self._snapshot = dict(snapshot)

    def take_start_requests(self) -> tuple[StartRequest, ...]:
        with self._lock:
            pending, self._pending_starts = tuple(self._pending_starts), []
            return pending

    def heartbeat_age(self) -> float | None:
        """Segundos desde el último latido del panel, o ``None`` si nunca llegó."""
        with self._lock:
            last = self._last_heartbeat
        return None if last is None else max(0.0, self._monotonic() - last)
