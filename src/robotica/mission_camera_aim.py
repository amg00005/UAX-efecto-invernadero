"""Orientación inicial de la cámara al suelo (``--camara-suelo``) para la foto de la bahía.

Solo mueve los dos servos de la cámara (nunca dirección ni motores), una vez, con el robot parado y
antes de armar. Reutiliza ``RobotHatCameraServo`` con el signo y los límites medidos en banco
(``--verificacion-camara``). Sin la opción no se crea nada.
"""

from __future__ import annotations

import argparse
from typing import Any, Callable

from robotica.camera_servo import CameraServoError, NullCameraServo
from robotica.camera_verification import CameraVerificationError, load_camera_verification


class CameraAimError(RuntimeError):
    """No se pudo orientar la cámara (servo, SDK o verificación en banco)."""


def _real_servo(args: argparse.Namespace) -> Any:
    from robotica.camera_servo import RobotHatCameraServo

    try:
        measured = load_camera_verification(args.verificacion_camara, args.pan_pin, args.tilt_pin)
        return RobotHatCameraServo(
            args.pan_pin, args.tilt_pin, steering_channel=args.servo_direccion,
            invert_pan=measured.pan.invert, invert_tilt=measured.tilt.invert,
            pan_limits=measured.pan.limits, tilt_limits=measured.tilt.limits)
    except (CameraVerificationError, ValueError) as error:
        raise CameraAimError(str(getattr(error, "code", error))) from error


def aim_camera(args: argparse.Namespace, log: Callable[[str], None], *,
               servo_factory: Callable[[argparse.Namespace], Any] | None = None,
               servo_out: list[Any] | None = None) -> dict[str, Any] | None:
    """Fija pan y tilt; devuelve la orientación aplicada (para el log y el sello) o None si no se pidió.

    ``servo_out``: si se pasa una lista, se le añade el servo ya construido y orientado, para que el
    examen con varias vistas lo reutilice (el servo se crea UNA sola vez).
    """
    if not getattr(args, "camara_suelo", False):
        return None
    pan, tilt = float(args.pan_suelo), float(args.tilt_suelo)
    if servo_factory is not None:
        servo = servo_factory(args)
    elif args.simulado:
        servo = NullCameraServo()
    else:
        servo = _real_servo(args)
    try:
        servo.set_pan(pan)
        servo.set_tilt(tilt)
    except (CameraServoError, ValueError) as error:
        raise CameraAimError(f"{type(error).__name__}: {str(error)[:80]}") from error
    if servo_out is not None:
        servo_out.append(servo)
    log(f"cámara al suelo: pan {pan:g}°, tilt {tilt:g}° ({args.pan_pin}/{args.tilt_pin}); robot parado, sin armar")
    return {"pan_deg": pan, "tilt_deg": tilt, "pan_pin": args.pan_pin, "tilt_pin": args.tilt_pin}
