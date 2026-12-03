"""Guardia externa que solo puede detener un backend de motores inyectado.

No importa ``robot_hat`` ni ordena marcha. La integración física debe aportar un
backend con ``stop()`` y arrancar este proceso separado del controlador.
"""
from __future__ import annotations

import argparse
import importlib
import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Protocol

from robotica.heartbeat import boot_clock


class StopBackend(Protocol):
    def stop(self) -> None: ...


@dataclass(frozen=True)
class GuardiaConfig:
    pid: int
    heartbeat_path: Path
    log_path: Path
    max_heartbeat_age_s: float = 0.5


@dataclass(frozen=True)
class GuardiaResult:
    stopped: bool
    reason: str
    heartbeat_age_s: float | None


def _pid_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return True


def _heartbeat_age(path: Path, now: float) -> tuple[float | None, str | None]:
    try:
        value = float(path.read_text(encoding="ascii").strip())
    except (OSError, ValueError):
        return None, "HEARTBEAT_INVALID"
    age = now - value
    return (age, None) if age >= 0 else (None, "HEARTBEAT_INVALID")


class GuardiaMotores:
    """Comprueba una vez; solo detiene al detectar muerte o bloqueo."""
    def __init__(self, config: GuardiaConfig, backend: StopBackend, *,
                 process_alive: Callable[[int], bool] = _pid_alive,
                 clock: Callable[[], float] = boot_clock) -> None:
        if config.pid < 1 or config.max_heartbeat_age_s <= 0:
            raise ValueError("configuración de guardia inválida")
        self._config, self._backend = config, backend
        self._process_alive, self._clock = process_alive, clock

    def check_once(self) -> GuardiaResult:
        if not self._process_alive(self._config.pid):
            return self._stop("PROCESS_DEAD", None)
        age, error = _heartbeat_age(self._config.heartbeat_path, self._clock())
        if error is not None:
            return self._stop(error, None)
        if age is not None and age > self._config.max_heartbeat_age_s:
            return self._stop("HEARTBEAT_STALE", age)
        return GuardiaResult(False, "HEARTBEAT_FRESH", age)

    def _stop(self, reason: str, age: float | None) -> GuardiaResult:
        try:
            self._backend.stop()
            recorded = f"{self._clock():.3f} {reason}\n"
            self._config.log_path.parent.mkdir(parents=True, exist_ok=True)
            with self._config.log_path.open("a", encoding="utf-8") as handle:
                handle.write(recorded)
            return GuardiaResult(True, reason, age)
        except Exception as error:  # noqa: BLE001 - registrar que la parada no llegó
            return GuardiaResult(False, f"STOP_FAILED:{type(error).__name__}", age)


def _load_backend(reference: str) -> StopBackend:
    module_name, separator, factory_name = reference.partition(":")
    if not separator:
        raise ValueError("backend debe tener formato modulo:factoría")
    factory = getattr(importlib.import_module(module_name), factory_name)
    backend = factory()
    if not callable(getattr(backend, "stop", None)):
        raise ValueError("el backend no expone stop()")
    return backend


def main() -> int:
    parser = argparse.ArgumentParser(description="Guardia externa de parada; nunca ordena marcha.")
    parser.add_argument("--pid", type=int, required=True)
    parser.add_argument("--heartbeat", type=Path, required=True)
    parser.add_argument("--registro", type=Path, required=True)
    parser.add_argument("--backend", required=True, help="módulo:factoría de backend con stop()")
    parser.add_argument("--intervalo-s", type=float, default=0.1)
    args = parser.parse_args()
    guardia = GuardiaMotores(GuardiaConfig(args.pid, args.heartbeat, args.registro), _load_backend(args.backend))
    while True:
        result = guardia.check_once()
        if result.stopped:
            print(result.reason)
            return 0
        time.sleep(args.intervalo_s)


if __name__ == "__main__":
    raise SystemExit(main())
