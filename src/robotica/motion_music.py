"""Música mientras el robot se mueve (adelante o atrás); se corta al parar.

Solo es ambientación: nunca interviene en el movimiento ni en la seguridad. Cualquier fallo
(reproductor ausente, archivo inválido, altavoz) se registra una vez y la música queda apagada.

Reproductores (subprocess con lista de argumentos, sin shell):
  - .mp3 → ``mpg123 -q --loop -1`` (bucle infinito; ``sudo apt install mpg123``)
  - .wav → ``aplay -q`` (se relanza al terminar mientras siga en marcha)

El archivo lo pone el equipo en la Pi (no se versiona: ``musica/`` está en .gitignore).
Se activa con ``--musica RUTA`` o con ``UAX_MUSICA=RUTA`` en ``datos/sesion.env``.
"""

from __future__ import annotations

import atexit
import logging
import shutil
import subprocess
from pathlib import Path
from typing import Any, Callable

LOGGER = logging.getLogger(__name__)

PLAYERS: dict[str, tuple[str, ...]] = {
    ".mp3": ("mpg123", "-q", "--loop", "-1"),
    ".wav": ("aplay", "-q"),
}
KILL_AFTER_S = 0.5


def _enable_speaker() -> None:
    from robot_hat.utils import enable_speaker  # import perezoso: solo en la Pi

    enable_speaker()


class MotionMusic:
    """Arranca el reproductor al empezar a moverse y lo para al detenerse."""

    def __init__(self, path: str | Path, *, popen: Callable[..., Any] = subprocess.Popen,
                 which: Callable[[str], str | None] = shutil.which,
                 enable_speaker: Callable[[], None] = _enable_speaker,
                 register_exit: Callable[[Callable[[], None]], Any] = atexit.register) -> None:
        self._path = Path(path)
        self._popen = popen
        self._proc: Any | None = None
        self._dying: list[Any] = []
        self._moving = False
        self._command = self._resolve_command(which)
        if self._command is not None:
            try:
                enable_speaker()
            except Exception as error:  # noqa: BLE001 - el altavoz no debe tumbar la misión
                LOGGER.warning("música: no se pudo activar el altavoz de la HAT (%s); se intenta igual",
                               type(error).__name__)
            register_exit(self.close)

    @property
    def available(self) -> bool:
        return self._command is not None

    def _resolve_command(self, which: Callable[[str], str | None]) -> list[str] | None:
        if not self._path.is_file():
            LOGGER.warning("música desactivada: no existe %s", self._path)
            return None
        player = PLAYERS.get(self._path.suffix.lower())
        if player is None:
            LOGGER.warning("música desactivada: formato %s no admitido (usa .mp3 o .wav)", self._path.suffix)
            return None
        binary = which(player[0])
        if binary is None:
            LOGGER.warning("música desactivada: falta %s (sudo apt install %s)", player[0], player[0])
            return None
        return [binary, *player[1:], str(self._path)]

    def set_moving(self, moving: bool) -> None:
        """Llamado por el backend de motores en cada orden; nunca lanza."""
        try:
            self._reap()
            self._moving = bool(moving)
            if self._command is None:
                return
            if self._moving:
                if self._proc is None or self._proc.poll() is not None:
                    self._proc = self._popen(self._command, stdin=subprocess.DEVNULL,
                                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            else:
                self._stop_player()
        except Exception as error:  # noqa: BLE001 - la música nunca afecta al movimiento
            LOGGER.warning("música desactivada tras un fallo: %s", type(error).__name__)
            self._command = None
            self._stop_player()

    def close(self) -> None:
        self._moving = False
        self._stop_player()
        for proc in self._dying:
            try:
                proc.wait(timeout=KILL_AFTER_S)
            except Exception:  # noqa: BLE001
                try:
                    proc.kill()
                except Exception:  # noqa: BLE001
                    LOGGER.warning("música: no se pudo terminar el reproductor")
        self._dying = []

    def _stop_player(self) -> None:
        proc, self._proc = self._proc, None
        if proc is None or proc.poll() is not None:
            return
        try:
            proc.terminate()  # sin esperar: el hilo de control no se bloquea
        except Exception:  # noqa: BLE001
            LOGGER.warning("música: no se pudo parar el reproductor")
        self._dying.append(proc)

    def _reap(self) -> None:
        self._dying = [proc for proc in self._dying if proc.poll() is None]


def build_motion_music(path: str | Path | None) -> MotionMusic | None:
    """MotionMusic si hay ruta y el reproductor está disponible; si no, None."""
    if not path:
        return None
    music = MotionMusic(path)
    return music if music.available else None
