"""Opciones, validación y montaje de la vigilancia del suelo para ``mission_cli``.

Con ``--vigilancia-camara off`` (por defecto) y ``--precipicio-grises off`` no se crea
nada: ni servo, ni cámara, ni hilo. El precipicio por grises es independiente de la
cámara (solo necesita el modo línea y su calibración). Si la calibración no permite
separar suelo, línea/marca y hueco, el precipicio queda en ``off`` con un aviso claro
(no es fatal: la misión sigue como sin esa protección).
"""

from __future__ import annotations

import argparse
import re
from dataclasses import dataclass
from typing import Any, Callable

from robotica.mission_floor import CLIFF_MODES, WATCH_MODES, FloorConfig, SpeedProbe, make_cliff_detector

CAMERA_PIN = re.compile(r"P(?:[0-9]|1[01])")
STEERING_PIN = "P1"  # medido el 24 nov: P1 es la dirección; P0 y P2 mueven la cámara
MAX_PAN_SWEEP_DEG = 35.0
TILT_RANGE_DEG = (-35.0, 20.0)
DEFAULT_TILT_DEG = -30.0
DEFAULT_PAN_SWEEP_DEG = 30.0
DEFAULT_GRACE_S = 2.0
DEFAULT_RESIDUE_CONF = 0.75
DEFAULT_CONFIRMATIONS = 2


def _pin(text: str) -> str:
    value = text.strip().upper()
    if not CAMERA_PIN.fullmatch(value):
        raise argparse.ArgumentTypeError("debe ser un canal PWM P0..P11")
    return value


def add_floor_options(p: argparse.ArgumentParser, bounded: Callable[[float, float], Callable[[str], float]]) -> None:
    g = p.add_argument_group(
        "vigilancia del suelo con la cámara",
        "mientras el robot anda la cámara barre el suelo buscando residuos y peligros; "
        "off (por defecto) no crea nada")
    g.add_argument("--vigilancia-camara", choices=WATCH_MODES, default="off",
                   help="observar: solo registra; avisar: además avisa y va más despacio; "
                        "exigir: si la vigilancia se pierde más de --vigilancia-gracia-s, PARA (FLOOR_WATCH_LOST)")
    g.add_argument("--pan-pin", type=_pin, default=None, metavar="P0|P2",
                   help="canal del servo de giro de la cámara (medido con scripts/check_camera_servo.sh); "
                        "exige --camara-verificada; nunca P1 (dirección)")
    g.add_argument("--tilt-pin", type=_pin, default=None, metavar="P0|P2",
                   help="canal del servo de inclinación de la cámara; distinto de --pan-pin; exige --camara-verificada")
    g.add_argument("--camara-verificada", action="store_true",
                   help="declara que canales, signo y límites de los servos de la cámara se midieron en banco")
    g.add_argument("--tilt-suelo", type=bounded(*TILT_RANGE_DEG), default=DEFAULT_TILT_DEG, metavar="GRADOS",
                   help=f"inclinación de la cámara hacia el suelo ({TILT_RANGE_DEG[0]:g} a {TILT_RANGE_DEG[1]:g}; "
                        f"por defecto {DEFAULT_TILT_DEG:g})")
    g.add_argument("--barrido-pan", type=bounded(0, MAX_PAN_SWEEP_DEG), default=DEFAULT_PAN_SWEEP_DEG,
                   metavar="GRADOS", help="amplitud del barrido lateral (0 = fija al frente; por defecto 30)")
    g.add_argument("--umbral-residuo-ruta", type=bounded(0.5, 0.99), default=DEFAULT_RESIDUE_CONF, metavar="CONF",
                   help="confianza mínima para dar un residuo en la ruta por visto (por defecto 0,75)")
    g.add_argument("--confirmaciones-residuo", type=int, choices=range(1, 6), default=DEFAULT_CONFIRMATIONS,
                   metavar="1-5", help="observaciones seguidas que confirman un residuo en la ruta (por defecto 2)")
    g.add_argument("--precipicio-grises", choices=CLIFF_MODES, default="off",
                   help="hueco/borde por los tres sensores de grises (solo --modo linea con calibración válida): "
                        "avisar: evento y velocidad reducida; parar: PARA (CLIFF_DETECTED)")
    g.add_argument("--vigilancia-gracia-s", type=bounded(0.5, 10), default=DEFAULT_GRACE_S, metavar="S",
                   help="margen de arranque y tiempo sin vigilancia sana tolerado antes de actuar (por defecto 2)")


def add_floor_sim_options(g: Any, bounded: Callable[[float, float], Callable[[str], float]]) -> None:
    g.add_argument("--sim-hueco-cm", type=bounded(0, 1000), action="append", default=None, metavar="CM",
                   help="hueco simulado (15 cm de largo) a esta distancia recorrida; repetible")
    g.add_argument("--sim-residuo-ruta-cm", type=bounded(0, 1000), action="append", default=None, metavar="CM",
                   help="residuo simulado en la ruta, visible por la cámara del suelo cerca de esta distancia; repetible")
    g.add_argument("--sim-fallo-camara-s", type=bounded(0, 600), default=None, metavar="S",
                   help="la cámara del suelo simulada deja de dar imagen S s después de la primera captura")


def check_floor(args: argparse.Namespace) -> str | None:
    """Motivo (código) si las opciones de vigilancia no son válidas; None si lo son."""
    pins = [pin for pin in (args.pan_pin, args.tilt_pin) if pin is not None]
    mode = args.vigilancia_camara
    if pins and mode == "off":
        return "CAMERA_PINS_REQUIRE_FLOOR_WATCH"
    if pins and not args.camara_verificada:
        return "CAMERA_PINS_REQUIRE_CAMERA_VERIFIED"
    steering = {STEERING_PIN, str(args.servo_direccion).upper()}
    if any(pin in steering for pin in pins):
        return "CAMERA_PIN_IS_STEERING"
    if len(pins) == 2 and args.pan_pin == args.tilt_pin:
        return "CAMERA_PINS_MUST_DIFFER"
    if mode != "off" and not args.simulado:
        if len(pins) != 2:
            return "FLOOR_WATCH_REQUIRES_PAN_AND_TILT_PINS"
        if args.modelo_dir is None:
            return "FLOOR_WATCH_REQUIRES_LOCAL_MODEL"
    if mode != "off":
        try:
            scan_pattern(args)
            FloorConfig(mode=mode, grace_s=args.vigilancia_gracia_s, min_conf=args.umbral_residuo_ruta,
                        confirmations=args.confirmaciones_residuo)
        except ValueError:
            return "FLOOR_WATCH_CONFIG_INVALID"
    return None


def scan_pattern(args: argparse.Namespace) -> Any:
    from robotica.floor_scan import ScanConfig, ScanPattern

    sweep = float(args.barrido_pan)
    return ScanPattern(ScanConfig(tilt_deg=float(args.tilt_suelo), pan_positions=(-sweep, 0.0, sweep, 0.0)))


@dataclass(frozen=True)
class FloorSetup:
    watch: Any
    cliff: Any
    config: FloorConfig | None
    probe: SpeedProbe


def build_floor(args: argparse.Namespace, sim_world: Any, log: Callable[[str], None]) -> FloorSetup:
    """Piezas de la vigilancia según las opciones; con todo en off no se crea nada."""
    probe = SpeedProbe()
    cliff = _build_cliff(args, log) if args.precipicio_grises != "off" else None
    watch = _build_watch(args, sim_world, probe) if args.vigilancia_camara != "off" else None
    if watch is None and cliff is None:
        return FloorSetup(None, None, None, probe)
    config = FloorConfig(
        mode=args.vigilancia_camara if watch is not None else "off",
        cliff_mode=args.precipicio_grises if cliff is not None else "off",
        grace_s=args.vigilancia_gracia_s, min_conf=args.umbral_residuo_ruta,
        confirmations=args.confirmaciones_residuo)
    return FloorSetup(watch, cliff, config, probe)


def _build_cliff(args: argparse.Namespace, log: Callable[[str], None]) -> Any:
    if args.modo != "linea":
        log("AVISO: --precipicio-grises solo funciona con --modo linea (necesita la calibración de grises); "
            "queda desactivado")
        return None
    from robotica.grayscale_calibration import load_calibration

    try:
        calibration = load_calibration(args.calibracion_grises)
    except Exception as error:  # noqa: BLE001 - ya validada en _check_line_setup; aquí solo degradar
        log(f"AVISO: --precipicio-grises desactivado: calibración ilegible ({type(error).__name__})")
        return None
    detector, message = make_cliff_detector(calibration)
    if detector is None:
        log(f"AVISO: --precipicio-grises desactivado: la calibración no separa suelo, línea y hueco ({message})")
    else:
        log(message)
    return detector


def _build_watch(args: argparse.Namespace, sim_world: Any, probe: SpeedProbe) -> Any:
    from robotica.floor_watch import FloorWatch, WatchConfig

    if sim_world is not None:
        from robotica.camera_servo import NullCameraServo
        from robotica.simulation import SimFloorGrabber, sim_floor_classify

        servo, grabber, classify = NullCameraServo(), SimFloorGrabber(sim_world), sim_floor_classify
    else:
        from robotica.camera_grabber import PersistentCamera
        from robotica.camera_servo import RobotHatCameraServo
        from robotica.floor_classifier import frame_classifier

        servo = RobotHatCameraServo(args.pan_pin, args.tilt_pin, steering_channel=args.servo_direccion)
        grabber, classify = PersistentCamera(), frame_classifier(args.modelo_dir)
    return FloorWatch(servo, grabber, classify, scan_pattern(args),
                      WatchConfig(dark_threshold=float(args.umbral_oscuridad)), speed_source=probe)
