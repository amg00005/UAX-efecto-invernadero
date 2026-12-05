"""Cronometra la pérdida de enlace a partir de los registros de la misión.

Mide desde el último latido del panel hasta que el software decide parar.
No mide el frenado físico de las ruedas: eso solo se ve en el vídeo.
"""

from __future__ import annotations
import json


def parse_line(line: str) -> tuple[str, str] | None:
    """Devuelve (hora, evento) si la línea es '[HH:MM:SS.mmm] EVENTO'; si no, None."""
    if not line.startswith("["):
        return None
    cierre = line.find("]")
    if cierre == -1:
        return None
    hora = line[1:cierre]
    evento = line[cierre + 1:].strip()
    return hora, evento

def link_loss_seconds(lines: list[str]) -> float | None:
    """Segundos desde el último latido hasta la parada por LINK_LOST, o None."""
    for line in lines:
        if not line.startswith("{"):
            continue
        try:
            data = json.loads(line)
        except json.JSONDecodeError:
            continue
        final = data.get("final", {})
        if final.get("stop_source") != "LINK_LOST":
            return None
        reason = final.get("stop_reason") or ""
        _, _, number = reason.partition(":")
        try:
            return float(number)
        except ValueError:
            return None
    return None