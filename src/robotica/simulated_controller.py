"""Controlador de rondas exclusivamente l\u00f3gico para las simulaciones de H2.

No importa SDK del fabricante, GPIO ni HAT. Sus resultados son registros de
estado para pruebas: no accionan motores, no prueban una parada f\u00edsica y no
autorizan una ronda real.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime

from robotica.contracts import (
    CommandOperation,
    CommandResult,
    ControllerPhase,
    ControllerStatus,
    RoundRequest,
)


class SimulatedRoundController:
    """M\u00e1quina de estados determinista para probar el puerto ``RoundController``.

    ``clock`` se inyecta para que el vencimiento se pueda probar sin esperas.
    La inhibici\u00f3n tambi\u00e9n es exclusivamente l\u00f3gica y no representa ning\u00fan
    rel\u00e9, corte de alimentaci\u00f3n ni confirmaci\u00f3n de inmovilidad.
    """

    def __init__(self, *, clock: Callable[[], datetime]) -> None:
        self._clock = clock
        self._phase = ControllerPhase.IDLE
        self._active_request: RoundRequest | None = None
        self._started_at: datetime | None = None
        self._inhibited = False
        self._history: list[CommandResult] = []
        self._now()  # Falla pronto si el reloj no devuelve una hora con zona.

    @property
    def history(self) -> tuple[CommandResult, ...]:
        """Instant\u00e1nea inmutable de los resultados l\u00f3gicos registrados."""
        return tuple(self._history)

    def set_inhibited(self, inhibited: bool) -> None:
        """Activa o retira una inhibici\u00f3n puramente l\u00f3gica.

        Activarla descarta cualquier solicitud activa para que el estado no pueda
        aparentar una ronda autorizada. Un STOP ya solicitado no se puede retirar.
        """
        if not isinstance(inhibited, bool):
            raise ValueError("inhibited debe ser booleano")
        if self._phase is ControllerPhase.STOPPED:
            return
        self._inhibited = inhibited
        if inhibited:
            self._active_request = None
            self._started_at = None
            self._phase = ControllerPhase.INHIBITED
        elif self._phase is ControllerPhase.INHIBITED:
            self._phase = ControllerPhase.IDLE

    def request_round(self, request: RoundRequest) -> CommandResult:
        """Acepta una solicitud si el estado l\u00f3gico permite registrarla."""
        if not isinstance(request, RoundRequest):
            raise ValueError("request debe ser RoundRequest")
        now = self._now()
        self._expire_if_needed(now)

        if self._phase is ControllerPhase.STOPPED:
            return self._record(CommandOperation.REQUEST_ROUND, request.request_id, False, "STOPPED", now)
        if self._inhibited:
            return self._record(CommandOperation.REQUEST_ROUND, request.request_id, False, "INHIBITED", now)
        if self._phase is ControllerPhase.ACTIVE:
            return self._record(CommandOperation.REQUEST_ROUND, request.request_id, False, "ROUND_ACTIVE", now)

        self._active_request = request
        self._started_at = now
        self._phase = ControllerPhase.ACTIVE
        return self._record(CommandOperation.REQUEST_ROUND, request.request_id, True, "ACCEPTED", now)

    def cancel_round(self, *, request_id: str, reason: str) -> CommandResult:
        """Cancela solo la solicitud activa con el identificador indicado."""
        now = self._now()
        self._expire_if_needed(now)
        if not isinstance(request_id, str) or not request_id.strip():
            raise ValueError("request_id debe ser texto no vac\u00edo")
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("reason debe ser texto no vac\u00edo")

        if self._phase is ControllerPhase.ACTIVE and self._active_request is not None:
            if self._active_request.request_id == request_id:
                self._active_request = None
                self._started_at = None
                self._phase = ControllerPhase.IDLE
                return self._record(CommandOperation.CANCEL_ROUND, request_id, True, reason, now)
        return self._record(CommandOperation.CANCEL_ROUND, request_id, False, "NO_ACTIVE_MATCH", now)

    def get_status(self) -> ControllerStatus:
        """Devuelve una fase l\u00f3gica; no afirma nada sobre el robot f\u00edsico."""
        now = self._now()
        self._expire_if_needed(now)
        active_id = self._active_request.request_id if self._phase is ControllerPhase.ACTIVE else None
        return ControllerStatus(
            active_request_id=active_id,
            logical_stop_requested=self._phase is ControllerPhase.STOPPED,
            phase=self._phase,
            observed_at=now,
        )

    def stop(self, *, reason: str | None = None) -> CommandResult:
        """Registra siempre un STOP l\u00f3gico global, incluso si ya estaba parado."""
        if reason is None:
            reason = "STOP_REQUESTED"
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("reason debe ser texto no vac\u00edo")
        now = self._now()
        self._active_request = None
        self._started_at = None
        self._inhibited = False
        self._phase = ControllerPhase.STOPPED
        return self._record(CommandOperation.STOP, None, True, reason, now)

    def _expire_if_needed(self, now: datetime) -> None:
        if self._phase is not ControllerPhase.ACTIVE or self._active_request is None:
            return
        assert self._started_at is not None
        if now - self._started_at >= self._active_request.ttl:
            self._active_request = None
            self._started_at = None
            self._phase = ControllerPhase.EXPIRED

    def _now(self) -> datetime:
        now = self._clock()
        if not isinstance(now, datetime) or now.tzinfo is None or now.utcoffset() is None:
            raise ValueError("clock debe devolver datetime con zona horaria")
        return now

    def _record(
        self,
        operation: CommandOperation,
        correlation_id: str | None,
        accepted: bool,
        reason: str,
        recorded_at: datetime,
    ) -> CommandResult:
        result = CommandResult(operation, correlation_id, accepted, reason, recorded_at)
        self._history.append(result)
        return result
