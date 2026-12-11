"""Voz de la misión de línea (H4): traduce los eventos de la misión a frases de `voice.PHRASES`.

`MissionVoice` se engancha en `MissionHooks.on_event`. Solo encola (Voice.say no bloquea) y
nunca lanza: la voz no puede parar ni retrasar el control.
"""

from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)

# Coincidencia exacta del evento completo.
_EXACT: dict[str, str] = {
    "OBSTACLE_HOLD": "OBSTACULO_PARO",
    "RESUMED": "SIGO",
    "STATION_REACHED": "BAHIA",
    "STATION_BY_OBSTACLE": "BAHIA",
    "LOCAL_DECISION:OK": "ZONA_LIMPIA",
    "LOCAL_DECISION:INCIDENCIA": "INCIDENCIA",
    "SAFE_STOPPED:MISSION_COMPLETE": "FIN_MISION",
    "STOPPED:MISSION_COMPLETE": "FIN_MISION",  # así lo guarda el historial (_record)
}

# Por prefijo, en orden (el primero que coincide gana).
_PREFIX: tuple[tuple[str, str], ...] = (
    ("START_ACCEPTED:", "MISION_EN_MARCHA"),
    ("START_REJECTED:", "NO_ARRANCO"),
    ("BLOCKED:LINE_LOST", "LINEA_PERDIDA"),
    ("BLOCKED:", "PARADA"),
    ("SAFE_STOPPED:", "PARADA"),
    ("STOPPED:", "PARADA"),
)


def voice_event_for(event: object) -> str | None:
    """Evento de voz para un evento de la misión, o None si no se dice nada."""
    if not isinstance(event, str) or not event:
        return None
    exact = _EXACT.get(event)
    if exact is not None:
        return exact
    for prefix, voice_event in _PREFIX:
        if event.startswith(prefix):
            return voice_event
    return None


class MissionVoice:
    """Callable para `MissionHooks.on_event`: dice la frase del evento si la hay."""

    def __init__(self, voice: Any) -> None:
        self._voice = voice

    def __call__(self, event: str) -> None:
        voice_event = voice_event_for(event)
        if voice_event is None:
            return
        try:
            self._voice.say(voice_event)
        except Exception as error:  # noqa: BLE001 - la voz nunca para el control
            logger.warning("voz %s falló (%s)", voice_event, type(error).__name__)
