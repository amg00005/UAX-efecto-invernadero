"""Cronometra la pérdida de enlace a partir de los registros de la misión.

Mide desde el último latido del panel hasta que el software decide parar.
No mide el frenado físico de las ruedas: eso solo se ve en el vídeo.
"""

from __future__ import annotations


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