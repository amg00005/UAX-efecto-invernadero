"""Adaptador opt-in para los dos motores traseros observados en Robot HAT V4.

No importa el SDK ni crea PWM o motores al importar ni al construir la clase.
Solo una llamada explícita a ``drive_forward`` o ``stop`` carga el SDK. La
calibración procede de la sesión física del 17-11-2026 y debe volver a
confirmarse tras cualquier cambio de cableado o mecánica.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from importlib import import_module
from math import isfinite
from typing import Any


@dataclass(frozen=True)
class RobotHatV4MotionConfiguration:
    left_pwm: str = "P12"
    left_direction_pin: str = "D5"
    left_forward_sign: int = 1
    right_pwm: str = "P13"
    right_direction_pin: str = "D4"
    right_forward_sign: int = -1

    def __post_init__(self) -> None:
        if self.left_forward_sign not in {-1, 1} or self.right_forward_sign not in {-1, 1}:
            raise ValueError("las polaridades deben ser -1 o 1")


class RobotHatV4MotionBackend:
    """Backend directo para una sesión explícita; no sustituye D5."""

    def __init__(
        self,
        *,
        configuration: RobotHatV4MotionConfiguration | None = None,
        sdk_loader: Callable[[], Any] | None = None,
    ) -> None:
        self.configuration = configuration or RobotHatV4MotionConfiguration()
        self._sdk_loader = sdk_loader or (lambda: import_module("robot_hat"))
        self._left_motor: Any | None = None
        self._right_motor: Any | None = None

    def drive_forward(self, speed_fraction: float) -> None:
        if not _valid_fraction(speed_fraction):
            raise ValueError("speed_fraction debe estar en (0, 1]")
        try:
            left, right = self._motors()
            percentage = float(speed_fraction) * 100
            left.speed(self.configuration.left_forward_sign * percentage)
            right.speed(self.configuration.right_forward_sign * percentage)
        except Exception:
            self.stop()
            raise

    def drive_backward(self, speed_fraction: float) -> None:
        """Marcha atrás: mismas polaridades que ``drive_forward`` con el signo opuesto."""
        if not _valid_fraction(speed_fraction):
            raise ValueError("speed_fraction debe estar en (0, 1]")
        try:
            left, right = self._motors()
            percentage = float(speed_fraction) * 100
            left.speed(-self.configuration.left_forward_sign * percentage)
            right.speed(-self.configuration.right_forward_sign * percentage)
        except Exception:
            self.stop()
            raise

    def drive_turn(self, direction: str, speed_fraction: float) -> None:
        """Solicita un giro diferencial; el llamador debe limitar su pulso."""
        if direction not in {"LEFT", "RIGHT"}:
            raise ValueError("direction debe ser LEFT o RIGHT")
        if not _valid_fraction(speed_fraction):
            raise ValueError("speed_fraction debe estar en (0, 1]")
        try:
            left, right = self._motors()
            percentage = float(speed_fraction) * 100
            left_factor, right_factor = (-1, 1) if direction == "LEFT" else (1, -1)
            left.speed(left_factor * self.configuration.left_forward_sign * percentage)
            right.speed(right_factor * self.configuration.right_forward_sign * percentage)
        except Exception:
            self.stop()
            raise

    def stop(self) -> None:
        error: Exception | None = None
        # Bloquear antes de una orden no debe inicializar SDK, PWM ni motores.
        # Si hubo una inicialización parcial, se para todo lo que ya exista.
        for motor in (self._left_motor, self._right_motor):
            if motor is None:
                continue
            try:
                motor.speed(0)
            except Exception as exc:
                error = error or exc
        if error is not None:
            raise error

    def _motors(self) -> tuple[Any, Any]:
        if self._left_motor is not None and self._right_motor is not None:
            return self._left_motor, self._right_motor
        sdk = self._sdk_loader()
        motor = getattr(sdk, "Motor")
        pwm = getattr(sdk, "PWM")
        pin = getattr(sdk, "Pin")
        self._left_motor = motor(pwm(self.configuration.left_pwm), pin(self.configuration.left_direction_pin))
        self._right_motor = motor(pwm(self.configuration.right_pwm), pin(self.configuration.right_direction_pin))
        return self._left_motor, self._right_motor


def _valid_fraction(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and isfinite(float(value)) and 0 < float(value) <= 1
