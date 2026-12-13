"""Reanudar la ronda tras perder el enlace con el móvil, sin terminal ni sudo.

Al perder el latido del panel el robot para igual que siempre (LINK_LOST en
``link_timeout_s``), desarma y queda en PAUSA DE ENLACE. Si la parada se confirmó, no se
enclava el supervisor externo por este motivo (el robot ya está desarmado y parado: el
supervisor no exige latidos sin ``armed``). Cuando el latido vuelve y se mantiene
``LINK_RESUME_STABLE_S`` seguidos, una persona pulsa INICIO en el panel y la misma ronda
sigue desde donde estaba (nuevo tramo con su presupuesto ``drive_s``).

Nunca se reanuda solo: hace falta un INICIO nuevo, posterior a la pérdida, con el
supervisor listo y sin batería baja. Cualquier otra parada durante la pausa (PARADA del
panel, tecla, botón, Ctrl+C, supervisor) termina la misión como antes y entonces sí se
pasa la parada al supervisor. Como mucho ``link_resume_max`` reanudaciones por ronda.
"""

from __future__ import annotations

from typing import Any

from robotica.mission_state import MissionIntent, MissionIntentOperation, SupervisedMissionState
from robotica.stop_arbiter import StopSource

LINK_RESUME_STABLE_S = 1.0  # latido estable antes de aceptar el INICIO de reanudación
LINK_LOST_OUTCOME = "STOPPED:LINK_LOST"
# El panel marca así el INICIO pulsado mientras muestra la pausa (botón REANUDAR): un INICIO
# de antes de la pérdida que llegue tarde (retransmisión) no reanuda.
RESUME_ID_PREFIX = "reanudar-"


class LinkResumeMixin:
    """Requiere de MissionRunner: _config, _arbiter, _bus, _hooks, _live, _state, _monotonic,
    _wall_clock, _wait, _should_exit, _event, _reject, _publish, _drive_and_stop,
    _safe_supervisor, _battery_is_low, _sample_battery_idle, _accepted_start_ids."""

    _link_resumes: int = 0
    _link_seen: int = 0  # eventos del árbitro al empezar el tramo

    def _link_pause_allowed(self, stopped: bool) -> bool:
        """En el cierre del tramo: ¿esta parada por enlace puede quedar en pausa?

        Solo si desde que empezó el tramo NO hubo ninguna otra petición de parada (una
        PARADA del panel, tecla o botón que llegue justo tras la pérdida de enlace manda).
        """
        latched = self._arbiter.latched
        return (stopped and latched is not None and latched.source is StopSource.LINK_LOST
                and self._other_stop_since(self._link_seen) is None
                and self._link_resumes < self._config.link_resume_max
                and self._config.patrol is None)

    def _drive_with_link_resume(self) -> str:
        self._link_resumes = 0
        while True:
            self._link_seen = len(self._arbiter.history())
            outcome = self._drive_and_stop()
            if outcome != LINK_LOST_OUTCOME or not self._live.link_paused:
                return outcome
            if self._wait_link_resume():
                self._link_resumes += 1
                self._reset_after_link_resume()
                continue
            self._live.link_paused = self._live.link_resume_ready = False
            source = self._final_pause_source()
            self._safe_external_stop(source.value, confirmada=True)  # ahora sí, como siempre
            return f"STOPPED:{source.value}"

    def _final_pause_source(self) -> StopSource:
        """La parada que terminó la pausa (PARADA, tecla, supervisor...) o LINK_LOST si nadie reanudó."""
        other = self._other_stop_since(self._link_seen)
        if other is not None:
            return other
        if self._should_exit():
            self._arbiter.request(StopSource.OPERATOR_SIGNAL, "PROCESS_EXIT_DURING_LINK_PAUSE")
            return StopSource.OPERATOR_SIGNAL
        return StopSource.LINK_LOST

    def _reset_after_link_resume(self) -> None:
        """Estado del tramo limpio antes de volver a conducir (como entre bahías de la patrulla)."""
        live = self._live
        live.drive_ended = None
        live.motion_label = None
        live.hold_since = None
        live.station_hold_s = None
        live.hold_was_obstacle = False
        live.command = None
        live.link_lost_age_s = None
        live.stop_applied_ms = None

    def _wait_link_resume(self) -> bool:
        paused_at = self._monotonic()
        seen = self._link_seen
        self._event("LINK_LOST_PAUSED")
        stable_since: float | None = None
        while not self._should_exit():
            self._hooks.beat_control()
            self._hooks.notify_watchdog()
            if self._other_stop_since(seen) is not None:
                return False
            now = self._monotonic()
            age = self._bus.heartbeat_age()
            alive = age is not None and age <= self._config.link_timeout_s
            stable_since = (stable_since if stable_since is not None else now) if alive else None
            stable = stable_since is not None and now - stable_since >= LINK_RESUME_STABLE_S
            self._live.link_resume_ready = stable
            for request in self._bus.take_start_requests():
                if self._try_link_resume(request, paused_at, stable and self._link_alive_now()):
                    return True
            self._sample_battery_idle()
            self._publish()
            self._wait(self._config.tick_s)
        return False

    def _other_stop_since(self, seen: int) -> StopSource | None:
        """Primera petición de parada distinta de LINK_LOST desde ``seen`` (o None)."""
        for event in self._arbiter.history()[seen:]:
            if event.source is not StopSource.LINK_LOST:
                return event.source
        return None

    def _link_alive_now(self) -> bool:
        age = self._bus.heartbeat_age()
        return age is not None and age <= self._config.link_timeout_s

    def _try_link_resume(self, request: Any, paused_at: float, stable: bool) -> bool:
        intent_id = request.intent_id
        if request.received_monotonic < paused_at:
            return self._reject(intent_id, "STALE_START")
        if not str(intent_id).startswith(RESUME_ID_PREFIX):
            return self._reject(intent_id, "NOT_A_RESUME")
        if intent_id in self._accepted_start_ids:
            return self._reject(intent_id, "INTENT_ID_USED")
        if not stable:
            return self._reject(intent_id, "LINK_NOT_STABLE")
        if self._config.require_supervisor:
            ready, reason = self._safe_supervisor()
            if not ready:
                return self._reject(intent_id, f"SUPERVISOR_NOT_READY:{reason}")
        if self._config.reject_start_on_low_battery and self._battery_is_low():
            return self._reject(intent_id, "BATTERY_LOW")
        # Liberación atómica: si entre tanto llegó una PARADA (panel, tecla, botón, supervisor)
        # no se libera nada y la pausa termina en parada.
        if not self._arbiter.release_if_only(StopSource.LINK_LOST, self._link_seen,
                                             confirmed_by=f"panel:{intent_id}"):
            return self._reject(intent_id, "STOP_REQUESTED_DURING_PAUSE")
        self._accepted_start_ids.add(intent_id)
        self._state = SupervisedMissionState(clock=self._wall_clock)
        self._state.submit(MissionIntent(intent_id, MissionIntentOperation.START, self._wall_clock(),
                                         _start_ttl()))
        self._live.link_paused = False
        self._live.link_resume_ready = False
        self._live.link_lost_age_s = None
        self._event(f"LINK_RESUMED:{intent_id}")
        return True


def _start_ttl():
    from robotica.mission_runner import START_TTL

    return START_TTL
