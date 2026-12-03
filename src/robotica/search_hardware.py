"""Cableado del hardware REAL para el modo búsqueda (se importa solo en el robot, nunca en el simulador).

Reutiliza los adaptadores ya verificados: ultrasonido de solo lectura, motores de la Robot HAT V4
(``drive_forward``, ``drive_backward`` y ``stop``), servo de dirección, cámara persistente, servos de
cámara con la verificación en banco, grises + ``CliffDetector`` y el latido del supervisor. Todo el
``robot_hat`` se carga de forma perezosa. Los servos de la cámara se mueven en un hilo propio porque su
rampa duerme entre pasos y bloquearía el bucle de control.
"""

from __future__ import annotations

import threading
from collections.abc import Callable
from pathlib import Path
from typing import Any

from robotica.teleop_safety import HardwareBusy, HardwareGate


class GatedDrive:
    """Motores tras el cerrojo de E/S de la HAT (``HardwareGate`` de la teleoperación). Siempre urgente: un
    movimiento o una parada no se abandonan por una HAT ocupada, solo esperan el tiempo del cerrojo."""

    def __init__(self, drive: Any, gate: HardwareGate) -> None:
        self._drive, self._gate = drive, gate

    def drive_forward(self, speed: float) -> Any:
        return self._gate.call(lambda: self._drive.drive_forward(speed), urgent=True)

    def drive_backward(self, speed: float) -> Any:
        return self._gate.call(lambda: self._drive.drive_backward(speed), urgent=True)

    def stop(self) -> Any:
        return self._gate.call(self._drive.stop, urgent=True)


class GatedSteering:
    def __init__(self, steering: Any, gate: HardwareGate) -> None:
        self._steering, self._gate = steering, gate

    def set_steering(self, angle: float) -> Any:
        return self._gate.call(lambda: self._steering.set_steering(angle), urgent=True)

    def center(self) -> Any:
        return self._gate.call(self._steering.center, urgent=True)


class GatedServo:
    """Servos de la cámara: no urgentes (si la HAT está ocupada, ``HardwareBusy`` y se reintenta luego)."""

    def __init__(self, servo: Any, gate: HardwareGate) -> None:
        self._servo, self._gate = servo, gate

    def set_pan(self, deg: float) -> Any:
        return self._gate.call(lambda: self._servo.set_pan(deg))

    def set_tilt(self, deg: float) -> Any:
        return self._gate.call(lambda: self._servo.set_tilt(deg))

    def park(self) -> Any:
        return self._gate.call(self._servo.park, urgent=True)


def gated_reader(read: Callable[[], Any], gate: HardwareGate) -> Callable[[], Any]:
    """Lectura (ultrasonido, ADC de grises) tras el cerrojo; ocupada = excepción que el runner ya tolera."""
    return lambda: gate.call(read)


class CameraAimer:
    """Apunta la cámara en segundo plano con el último objetivo pedido; si el servo falla, se desactiva."""

    def __init__(self, servo: Any, log: Callable[[str], None]) -> None:
        self._servo, self._log = servo, log
        self._target: tuple[float, float] | None = None
        self._lock = threading.Lock()
        self._wake = threading.Event()
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, name="busqueda-camara", daemon=True)
        self._thread.start()

    def aim(self, pan: float, tilt: float) -> None:
        with self._lock:
            self._target = (pan, tilt)
        self._wake.set()

    def _run(self) -> None:
        while not self._stop.is_set():
            self._wake.wait(0.5)
            self._wake.clear()
            with self._lock:
                target, self._target = self._target, None
            if target is None or self._stop.is_set():
                continue
            try:
                self._servo.set_pan(target[0])
                self._servo.set_tilt(target[1])
            except HardwareBusy:  # la HAT estaba ocupada: se reintenta con el último objetivo pedido
                with self._lock:
                    self._target = self._target or target
                self._wake.set()
                self._stop.wait(0.05)
            except Exception as error:  # noqa: BLE001 - sin servo, la búsqueda sigue con la cámara fija
                self._log(f"AVISO: el servo de la cámara falla ({type(error).__name__}); se queda fija")
                return

    def close(self) -> None:
        self._stop.set()
        self._wake.set()
        self._thread.join(2.0)
        try:
            self._servo.park()
        except Exception as error:  # noqa: BLE001
            self._log(f"aviso: no se pudo aparcar la cámara ({type(error).__name__})")


def distance_cm_reader(args: Any) -> Callable[[], float | None]:
    """Lector del ultrasonido que devuelve cm o None (lectura inválida); no lanza por un eco malo."""
    from robotica import mission_cli
    from robotica.contracts import ObservationQuality

    read = mission_cli._distance_reader(args)  # noqa: SLF001 - mismo lector verificado de la misión

    def reader() -> float | None:
        observation = read()
        valid = observation.quality is ObservationQuality.VALID and observation.value is not None
        return float(observation.value) if valid and observation.value > 0 else None
    return reader


def build_cliff(args: Any, log: Callable[[str], None]) -> tuple[Any, Callable[[], Any] | None]:
    """(detector, lector de grises) con --calibracion-grises; sin ella solo con autorización con nombre."""
    if args.calibracion_grises is None:
        who = (args.sin_precipicio_autorizado_por or "").strip()
        log(f"AVISO: sin protección de precipicio (autorizado por {who or 'NADIE'}): solo ultrasonido y cámara")
        return None, None
    from robotica import mission_cli
    from robotica.grayscale_calibration import load_calibration
    from robotica.mission_floor import make_cliff_detector

    detector, message = make_cliff_detector(load_calibration(args.calibracion_grises))
    if detector is None:
        raise ValueError(f"CLIFF_UNAVAILABLE: {message[:120]}")
    log(message)
    return detector, mission_cli._gray_reader(args)  # noqa: SLF001


def build_camera(args: Any, log: Callable[[str], None], gate: HardwareGate | None = None) -> dict[str, Any]:
    """Cámara persistente, clasificador de fotogramas, guardado de fotos y servos (si se indicaron)."""
    from robotica.camera_grabber import PersistentCamera
    from robotica.floor_classifier import encode_jpeg, frame_classifier
    from robotica.local_inference import classify_photo

    camera = PersistentCamera()
    parts: dict[str, Any] = {
        "grab": camera.grab, "close": [camera.close], "save_photo": encode_jpeg,
        "classify_frame": frame_classifier(args.modelo_dir),
        "classify_photo": lambda photo: classify_photo(args.modelo_dir, photo, min_confidence=args.confianza_minima,
                                                      dark_threshold=args.umbral_oscuridad),
        "aim": None}
    if args.pan_pin and args.tilt_pin:
        try:
            aimer = CameraAimer(GatedServo(_servo(args, log), gate or HardwareGate()), log)
        except Exception:
            camera.close()  # el montaje falló: no dejar la cámara abierta
            raise
        parts["aim"] = aimer.aim
        parts["close"].append(aimer.close)
    return parts


def _servo(args: Any, log: Callable[[str], None]) -> Any:
    from robotica.camera_servo import RobotHatCameraServo
    from robotica.camera_verification import load_camera_verification

    measured = load_camera_verification(args.verificacion_camara, args.pan_pin, args.tilt_pin)
    log(f"cámara: límites medidos pan {measured.pan.limits} tilt {measured.tilt.limits} (según {args.verificacion_camara})")
    return RobotHatCameraServo(
        args.pan_pin, args.tilt_pin, steering_channel=args.servo_direccion, invert_pan=measured.pan.invert,
        invert_tilt=measured.tilt.invert, pan_limits=measured.pan.limits, tilt_limits=measured.tilt.limits)


def build_supervisor(args: Any, log: Callable[[str], None]) -> dict[str, Any]:
    """Latido de control, armado y comprobación del supervisor externo (igual que la misión)."""
    from robotica.heartbeat import HeartbeatWriter, default_run_dir
    from robotica.supervisor_link import check_supervisor

    run_dir = Path(args.run_dir) if args.run_dir else default_run_dir()
    control = HeartbeatWriter("control", run_dir=run_dir)
    unsupervised = args.sin_supervisor_autorizado_por is not None
    if unsupervised:
        from robotica.mission_cli import is_valid_authorizer_name

        if not is_valid_authorizer_name(args.sin_supervisor_autorizado_por):
            raise ValueError("INVALID_AUTHORIZER_NAME")  # nunca se desactiva el supervisor con un nombre vacío
        log(f"AVISO: sin supervisor externo (autorizado por {args.sin_supervisor_autorizado_por.strip()}): "
            "la parada depende solo de este proceso y del interruptor de la HAT")

    def ready() -> tuple[bool, str]:
        if unsupervised:
            return True, "sin supervisor autorizado"
        state = check_supervisor(run_dir)
        return state.ready, state.reason

    def set_armed(armed: bool) -> None:
        if (control.arm if armed else control.disarm)():
            return
        if armed and not unsupervised:
            raise RuntimeError("ARM_FAILED")  # sin «armed» el supervisor no vigila la marcha: no se arranca
        log(f"aviso: no se pudo {'armar' if armed else 'desarmar'} (directorio de latidos)")
    return {"supervisor_ready": ready, "beat_control": control.beat, "set_armed": set_armed}
