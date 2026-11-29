"""Lanzador de la misión H3: panel web, conducción autónoma, parada e IA local.

Uso típico en la Pi (con el supervisor instalado y el token en el entorno)::

    export UAX_PANEL_TOKEN='una-clave-larga'
    sh scripts/mission.sh --ultrasonido D2:D3 --modo esperar --duracion-s 8 \\
        --modelo-dir models/actual --cableado-verificado --zona-despejada-confirmada \\
        --interruptor-hat-accesible --avance-fisico-supervisado

Después se abre ``http://<IP-de-la-Pi>:8080/?clave=<token>`` en el móvil y se
pulsa INICIO. PARADA, la pérdida del latido del móvil o Ctrl+C detienen el
robot. Es control lógico: la parada que no depende de este proceso es el
supervisor externo y la física es el interruptor de la HAT.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import signal
import socket
import sys
import threading
import time
from typing import Any, Sequence

from robotica.autonomy import AutonomyConfig, DriveMode, MAX_SPEED
from robotica.control_bus import ControlBus
from robotica.mission_runner import MissionConfig, MissionHooks, MissionRunner
from robotica.stop_arbiter import StopArbiter, StopSource
from robotica.stop_sources import start_stop_sources, stop_all
from robotica.telemetry import TelemetryRecorder

TOKEN_ENV = "UAX_PANEL_TOKEN"
MIN_TOKEN_LENGTH = 16
CLEAN_OUTCOMES = {"ROUTE_COMPLETED", "EXITED_BEFORE_START"}
MISSION_PHOTO_RESOLUTION = (1296, 972)  # igual que el dataset por defecto


def _pins(value: str) -> tuple[str, str]:
    from robotica.robot_hat_backend import ultrasonic_key

    trigger, separator, echo = value.partition(":")
    if not separator:
        raise argparse.ArgumentTypeError("usar TRIGGER:ECHO, por ejemplo D2:D3")
    try:
        ultrasonic_key(trigger, echo)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(str(exc)) from None
    return trigger, echo


def _bounded(minimum: float, maximum: float):
    def parse(text: str) -> float:
        try:
            number = float(text)
        except ValueError as exc:
            raise argparse.ArgumentTypeError("debe ser un número") from exc
        if number != number or not minimum <= number <= maximum:
            raise argparse.ArgumentTypeError(f"debe estar entre {minimum:g} y {maximum:g}")
        return number
    return parse


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="mission.sh", description="Misión H3 supervisada desde el panel web.")
    p.add_argument("--ultrasonido", required=True, type=_pins, metavar="TRIGGER:ECHO")
    p.add_argument("--modo", choices=("esperar", "sortear", "linea"), default="esperar",
                   help="esperar: recto, para ante el obstáculo y reanuda al retirarlo; sortear: lo rodea; "
                        "linea: sigue la línea con los grises, espera ante el obstáculo y termina en la bahía")
    p.add_argument("--calibracion-grises", type=Path, default=Path("calibracion_grises.json"),
                   help="JSON de scripts/calibrate_grayscale.sh (modo linea)")
    p.add_argument("--grises", default="A0,A1,A2", metavar="IZQ,CEN,DER",
                   help="canales ADC de los grises izquierdo, central y derecho (orientación verificada en banco)")
    p.add_argument("--duracion-s", type=_bounded(1, 30), default=8.0,
                   help="tiempo de recorrido (1-30 s); a ~7 cm/s, 30 s son ~2 m: debe caber en la zona despejada")
    p.add_argument("--estacion-por-obstaculo", type=_bounded(1, 30), default=None, metavar="SEGUNDOS",
                   help="solo --modo esperar: si el robot espera ante un obstáculo (dentro del umbral de parada, "
                        "con sensor válido) SEGUNDOS seguidos (1-30), se da por alcanzada la bahía e inspecciona")
    p.add_argument("--exigir-estacion", action="store_true",
                   help="si se agota --duracion-s sin llegar a la bahía, para sin inspeccionar (STATION_NOT_REACHED)")
    p.add_argument("--rondas", type=int, choices=range(1, 11), default=1, metavar="1-10",
                   help="rondas en el mismo proceso; cada una exige un INICIO nuevo del panel y solo se encadenan "
                        "tras una parada limpia (una parada enclavada termina todo). Desde la ronda 2 hay que "
                        "recolocar el robot y pulsar R en esta terminal antes del INICIO (exige teclado activo)")
    p.add_argument("--velocidad", type=float, choices=(0.20, 0.25, 0.30), default=MAX_SPEED)
    p.add_argument("--umbral-parada-cm", type=_bounded(10, 100), default=25.0)
    p.add_argument("--umbral-esquiva-cm", type=_bounded(15, 150), default=45.0)
    p.add_argument("--umbral-libre-cm", type=_bounded(15, 300), default=60.0)
    p.add_argument("--lado-esquiva", choices=("izquierda", "derecha"), default="izquierda")
    p.add_argument("--angulo-esquiva", type=_bounded(5, 25), default=20.0)
    p.add_argument("--servo-direccion", default="P1",
                   help="canal del servo de dirección (medido el 24 nov: P1; P0 y P2 mueven la cámara)")
    p.add_argument("--offset-direccion", type=_bounded(-15, 15), default=0.0)
    p.add_argument("--invertir-direccion", dest="invertir_direccion", action="store_true", default=True,
                   help="dirección invertida (por defecto, medido en el robot); aceptado por compatibilidad")
    p.add_argument("--no-invertir-direccion", dest="invertir_direccion", action="store_false",
                   help="desactiva la inversión de la dirección")
    p.add_argument("--servo-verificado", action="store_true",
                   help="declara que canal, signo y centrado del servo de dirección se midieron en banco; "
                        "sin esta opción la dirección no se usa y solo se admite --modo esperar")
    p.add_argument("--panel-host", default="0.0.0.0")
    p.add_argument("--panel-puerto", type=int, default=8080)
    p.add_argument("--modelo-dir", type=Path, help="carpeta con model.tflite y labels.txt")
    p.add_argument("--fotos-dir", type=Path, default=Path("capturas/mision"))
    p.add_argument("--confianza-minima", type=_bounded(0.5, 0.99), default=0.7)
    p.add_argument("--fotos-estacion", type=int, choices=range(1, 6), default=3, metavar="1-5",
                   help="fotos en la bahía; OK solo si todas salen limpias (3 por defecto)")
    p.add_argument("--estacion", default="BAHIA-1", help="identificador de la bahía para el registro")
    p.add_argument("--incidencias", type=Path, default=Path("datos/incidencias.jsonl"),
                   help="registro de incidencias (JSON Lines; datos/ no se sube a Git)")
    p.add_argument("--api-externa", action="store_true",
                   help="tras la inspección envía el informe a la API multimodal externa en segundo plano "
                        "(configuración y clave por variables de entorno; desactivada por defecto)")
    p.add_argument("--registro-api", type=Path, default=Path("datos/informes_api.jsonl"),
                   help="registro de informes de la API (JSON Lines; datos/ no se sube a Git)")
    p.add_argument("--api-reintento-s", type=_bounded(5, 120), default=15.0, metavar="5-120",
                   help="segundos entre reintentos del informe a la API tras TIMEOUT, NETWORK_ERROR o HTTP 5xx")
    p.add_argument("--api-reintentos-min", type=int, choices=range(0, 31), default=10, metavar="0-30",
                   help="minutos que se reintenta el informe en segundo plano (0 desactiva los reintentos)")
    p.add_argument("--telemetria-dir", type=Path, default=Path("datos/telemetria"),
                   help="registro de telemetría por ronda (JSON Lines, >= 2 Hz; datos/ no se sube a Git)")
    p.add_argument("--bateria-baja-v", type=_bounded(3, 12), default=7.0, metavar="VOLTIOS",
                   help="por debajo de esta tensión el panel avisa de batería baja (solo avisa; no para)")
    p.add_argument("--run-dir", type=Path, help="directorio de latidos (por defecto UAX_RUN_DIR o /run/uax-robot)")
    p.add_argument("--sin-supervisor-autorizado-por", metavar="NOMBRE",
                   help="no exige el supervisor externo (la parada dependerá solo de este proceso y del "
                        "interruptor de la HAT); hay que nombrar a quien lo autoriza")
    p.add_argument("--sin-parada-teclado", dest="parada_teclado", action="store_false",
                   help="desactiva la parada con ESPACIO, P o S en la terminal (activa por defecto)")
    p.add_argument("--parada-boton-hat", action="store_true",
                   help="el botón USR de la HAT (GPIO25, solo lectura con pinctrl) también para el robot")
    p.add_argument("--nivel-activo-boton-hat", choices=("lo", "hi"), default="lo",
                   help="nivel del botón USR al pulsarlo (sin verificar en banco: comprobar con pinctrl get 25)")
    p.add_argument("--parada-boton-hat-estricta", action="store_true",
                   help="si el botón no se puede leer, el robot no se mueve (fail_closed)")
    for flag in ("--cableado-verificado", "--zona-despejada-confirmada",
                 "--interruptor-hat-accesible", "--avance-fisico-supervisado"):
        p.add_argument(flag, action="store_true")
    return p


def _validate(args: argparse.Namespace) -> str | None:
    if not all((args.cableado_verificado, args.zona_despejada_confirmada,
                args.interruptor_hat_accesible, args.avance_fisico_supervisado)):
        return "SUPERVISED_PHYSICAL_CONFIRMATION_REQUIRED"
    if args.modo in ("sortear", "linea") and not args.servo_verificado:
        return f"{args.modo.upper()}_REQUIRES_VERIFIED_STEERING_SERVO"
    if args.estacion_por_obstaculo is not None and args.modo != "esperar":
        return "STATION_BY_OBSTACLE_REQUIRES_WAIT_MODE"
    if args.exigir_estacion and args.estacion_por_obstaculo is None and args.modo != "linea":
        return "REQUIRE_STATION_NEEDS_STATION_SOURCE"
    if args.rondas > 1 and not args.parada_teclado:
        return "RONDAS_REQUIRE_KEYBOARD"  # la confirmación de cada ronda nueva es la tecla R
    if args.modo == "linea":
        problem = _check_line_setup(args)
        if problem:
            return problem
    if args.sin_supervisor_autorizado_por is not None and not re.fullmatch(
            r"[^\W\d_][\w .'-]{1,40}", args.sin_supervisor_autorizado_por.strip()):
        return "INVALID_AUTHORIZER_NAME"
    if not 1 <= args.panel_puerto <= 65535:
        return "INVALID_PANEL_PORT"
    token = os.environ.get(TOKEN_ENV, "")
    if len(token.strip()) < MIN_TOKEN_LENGTH:
        return f"{TOKEN_ENV}_MISSING_OR_SHORT"
    try:
        _autonomy(args)
    except ValueError:
        return "INCOHERENT_THRESHOLDS"
    if args.api_externa:
        if args.modelo_dir is None:
            return "API_REQUIRES_LOCAL_MODEL"  # el informe sale de la foto de la inspección
        problem = _check_api_config()
        if problem:
            return problem
    if args.modelo_dir is not None:
        return _check_model(args.modelo_dir)
    return None


def _load_api_config():
    """ApiConfig del entorno; ValueError si es inválida, None si falta."""
    from robotica.external_client import load_api_config

    return load_api_config()


def _check_api_config() -> str | None:
    try:
        config = _load_api_config()
    except ValueError:
        return "API_CONFIG_INVALID"
    except ImportError:
        return "API_NOT_CONFIGURED"
    return None if config is not None else "API_NOT_CONFIGURED"


def _api_hooks(args: argparse.Namespace) -> dict:
    """send_report y log_api; la clave vive solo dentro de ApiConfig, nunca se imprime."""
    from functools import partial

    from robotica.external_client import ApiReportLog, send_report

    config = _load_api_config()
    log = ApiReportLog(args.registro_api)
    return {
        "send_report": partial(send_report, config=config),
        "log_api": partial(log.record, provider=config.provider, model=config.model),
        "api_timeout_s": config.timeout_s,
    }


def _check_model(model_dir: Path) -> str | None:
    """Carga el modelo antes de arrancar: un error se ve ahora, no al final de la misión."""
    from robotica.local_inference import load_classifier

    try:
        load_classifier(model_dir)
    except Exception as error:
        return f"LOCAL_MODEL_NOT_LOADABLE:{type(error).__name__}"
    return None


def _gray_channels(args: argparse.Namespace) -> tuple[str, str, str]:
    channels = tuple(part.strip().upper() for part in args.grises.split(","))
    if len(channels) != 3 or len(set(channels)) != 3 or not all(re.fullmatch(r"A[0-7]", c) for c in channels):
        raise ValueError("--grises debe ser tres canales distintos A0-A7, p. ej. A0,A1,A2")
    return channels  # type: ignore[return-value]


def _check_line_setup(args: argparse.Namespace) -> str | None:
    """Calibración y canales válidos antes de construir nada de hardware."""
    from robotica.grayscale_calibration import load_calibration
    from robotica.line_follow import LineFollowPolicy

    try:
        _gray_channels(args)
    except ValueError:
        return "INVALID_GRAYSCALE_CHANNELS"
    try:
        calibration = load_calibration(args.calibracion_grises)
        LineFollowPolicy(calibration)
    except Exception as error:
        return f"GRAYSCALE_CALIBRATION_INVALID:{type(error).__name__}"
    # Calibrar con unos canales y leer otros invertiría la dirección.
    if tuple(c.channel.upper() for c in calibration.channels) != _gray_channels(args):
        return "GRAYSCALE_CHANNELS_MISMATCH"
    return None


def _line_policy_factory(args: argparse.Namespace):
    from robotica.grayscale_calibration import load_calibration
    from robotica.line_drive import LineDrivePolicy
    from robotica.line_follow import LineFollowPolicy

    calibration = load_calibration(args.calibracion_grises)
    autonomy = _autonomy(args)
    return lambda: LineDrivePolicy(autonomy, LineFollowPolicy(calibration))


def _gray_reader(args: argparse.Namespace):
    from robotica.contracts import ObservationQuality
    from robotica.hardware_sensors import ReadOnlyHardwareSensorReader, SensorBinding
    from robotica.robot_hat_backend import RobotHatV4ReadOnlyBackend, adc_key
    from robotica.sensor_ids import GRAYSCALE_CENTER, GRAYSCALE_LEFT, GRAYSCALE_RIGHT

    ids = (GRAYSCALE_LEFT, GRAYSCALE_CENTER, GRAYSCALE_RIGHT)
    bindings = [SensorBinding(sensor_id, adc_key(channel), "adc_raw", True)
                for sensor_id, channel in zip(ids, _gray_channels(args))]
    reader = ReadOnlyHardwareSensorReader(RobotHatV4ReadOnlyBackend(), bindings,
                                          clock=lambda: datetime.now(timezone.utc))

    def read() -> tuple:
        values = []
        for sensor_id in ids:
            observation = reader.read(sensor_id)
            valid = observation.quality is ObservationQuality.VALID and observation.value is not None
            values.append(float(observation.value) if valid else None)
        return tuple(values)
    return read


def _without_supervisor(args: argparse.Namespace) -> bool:
    return args.sin_supervisor_autorizado_por is not None


def _autonomy(args: argparse.Namespace) -> AutonomyConfig:
    return AutonomyConfig(
        mode={"sortear": DriveMode.SORTEAR, "linea": DriveMode.LINEA}.get(args.modo, DriveMode.ESPERAR),
        stop_cm=args.umbral_parada_cm, avoid_cm=args.umbral_esquiva_cm, clear_cm=args.umbral_libre_cm,
        cruise_speed=args.velocidad, avoid_speed=args.velocidad,
        avoid_side="LEFT" if args.lado_esquiva == "izquierda" else "RIGHT",
        avoid_steer_deg=args.angulo_esquiva,
    )


class _SystemdNotifier:
    """sd_notify mínimo: READY=1 al arrancar y WATCHDOG=1 en cada ciclo."""

    def __init__(self) -> None:
        address = os.environ.get("NOTIFY_SOCKET", "")
        self._address = ("\0" + address[1:]) if address.startswith("@") else address

    def send(self, message: str) -> None:
        if not self._address or not hasattr(socket, "AF_UNIX"):
            return
        try:
            with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as sock:
                sock.sendto(message.encode("ascii"), self._address)
        except OSError:
            pass


def _log(text: str) -> None:
    stamp = datetime.now(timezone.utc).strftime("%H:%M:%S.%f")[:-3]
    print(f"[{stamp}] {text}", file=sys.stderr, flush=True)


BATTERY_READ_TIMEOUT_S = 0.5


def _battery_reader(log=_log):
    """Lectura perezosa de la tensión de la batería; None si no se puede (se avisa una sola vez)."""
    state: dict[str, Any] = {"fn": None, "resolved": False, "warned": False}

    def warn(text: str) -> None:
        if not state["warned"]:
            state["warned"] = True
            log(text)

    def resolve():
        for module_name in ("robot_hat.utils", "robot_hat"):
            try:
                module = __import__(module_name, fromlist=["get_battery_voltage"])
                function = getattr(module, "get_battery_voltage", None)
            except Exception:
                continue
            if callable(function):
                return function
        return None

    def read() -> float | None:
        if not state["resolved"]:
            state["resolved"], state["fn"] = True, resolve()
            if state["fn"] is None:
                warn("batería: robot_hat no ofrece get_battery_voltage; no se mostrará la tensión")
        if state["fn"] is None:
            return None
        # La lectura (I2C) se hace con el robot parado, pero si robot_hat se colgara
        # bloquearía la espera de INICIO: se limita a BATTERY_READ_TIMEOUT_S y, si
        # vence, la lectura de batería se desactiva para el resto de la ejecución.
        box: dict[str, Any] = {}

        def call() -> None:
            try:
                box["value"] = float(state["fn"]())
            except Exception as error:  # noqa: BLE001 - se informa una vez
                box["error"] = error

        worker = threading.Thread(target=call, name="bateria", daemon=True)
        worker.start()
        worker.join(BATTERY_READ_TIMEOUT_S)
        if worker.is_alive():
            state["fn"] = None
            warn("batería: la lectura no respondió a tiempo; se desactiva la lectura de batería")
            return None
        if "error" in box:
            warn(f"batería: lectura fallida ({type(box['error']).__name__}); no se mostrará la tensión")
            return None
        return box.get("value")
    return read


def _build_hooks(args: argparse.Namespace, notifier: _SystemdNotifier) -> tuple[MissionHooks, Any]:
    from robotica.heartbeat import HeartbeatWriter, default_run_dir, request_external_stop
    from robotica.supervisor_link import check_supervisor

    run_dir = args.run_dir or default_run_dir()
    control = HeartbeatWriter("control", run_dir=run_dir)
    panel_beat = HeartbeatWriter("panel", run_dir=run_dir)

    def supervisor_ready() -> tuple[bool, str]:
        state = check_supervisor(run_dir)
        return state.ready, state.reason

    def set_armed(armed: bool) -> None:
        ok = (control.arm if armed else control.disarm)()
        if ok:
            return
        if armed and not _without_supervisor(args):
            # Sin "armed" el supervisor no vigilaría la marcha: no se arranca.
            raise RuntimeError("ARM_FAILED")
        _log(f"aviso: no se pudo {'armar' if armed else 'desarmar'} (directorio de latidos)")

    hooks = MissionHooks(
        read_distance=_distance_reader(args), drive=_motion(), steering=_steering(args),
        beat_control=control.beat, set_armed=set_armed, supervisor_ready=supervisor_ready,
        request_external_stop=lambda reason: request_external_stop(reason, run_dir=run_dir),
        capture_photo=_photo_capturer(args.fotos_dir) if args.modelo_dir else None,
        classify=_classifier(args) if args.modelo_dir else None,
        station_photos=args.fotos_estacion, min_confidence=args.confianza_minima, station_id=args.estacion,
        read_grayscale=_gray_reader(args) if args.modo == "linea" else None,
        **(_station_extras(args) if args.modelo_dir else {}),
        **(_api_hooks(args) if args.api_externa and args.modelo_dir else {}),
        read_battery=_battery_reader(),
        notify_watchdog=lambda: notifier.send("WATCHDOG=1"), log=_log,
    )
    return hooks, panel_beat.beat


def _distance_reader(args: argparse.Namespace):
    from robotica.hardware_sensors import ReadOnlyHardwareSensorReader, SensorBinding
    from robotica.robot_hat_backend import RobotHatV4ReadOnlyBackend, ultrasonic_key
    from robotica.sensor_ids import ULTRASONIC_FRONT

    reader = ReadOnlyHardwareSensorReader(
        RobotHatV4ReadOnlyBackend(), [SensorBinding(ULTRASONIC_FRONT, ultrasonic_key(*args.ultrasonido), "cm", True)],
        clock=lambda: datetime.now(timezone.utc),
    )
    return lambda: reader.read(ULTRASONIC_FRONT)


def _motion():
    from robotica.robot_hat_motion_backend import RobotHatV4MotionBackend

    return RobotHatV4MotionBackend()


def _steering(args: argparse.Namespace):
    from robotica.steering_backend import NullSteering, RobotHatV4SteeringBackend

    if not args.servo_verificado:
        return NullSteering()
    return RobotHatV4SteeringBackend(channel=args.servo_direccion, offset_deg=args.offset_direccion,
                                     invert=args.invertir_direccion)


def _photo_capturer(folder: Path):
    from robotica.dataset_capture import CaptureError, capture_jpeg

    def capture() -> Path | None:
        folder.mkdir(parents=True, exist_ok=True)
        target = folder / f"mision-{datetime.now(timezone.utc):%Y%m%dT%H%M%S%f}.jpg"
        try:
            capture_jpeg(target, *MISSION_PHOTO_RESOLUTION)
        except CaptureError as error:
            _log(f"captura fallida: {error}")
            return None
        return target
    return capture


PROVIDER_CACHE_TTL_S = 2.0
PHOTO_MIN_AGE_S = 1.0
MAX_INCIDENT_LOG_BYTES = 2 * 1024 * 1024


def _telemetry_secrets() -> list[str]:
    """Valores que jamás deben llegar al registro de telemetría: token del panel y clave de la API."""
    values = (os.environ.get(TOKEN_ENV, ""), os.environ.get("UAX_API_KEY", ""))
    return [value.strip() for value in values if value and value.strip()]


def _latest_photo_provider(folder: Path, *, clock=time.time):
    """Última .jpg/.jpeg de ``folder``: sin symlinks, sin archivos recién escritos y con caché ~2 s."""
    lock = threading.Lock()
    cache: dict[str, Any] = {"at": None, "value": None}

    def scan(now: float) -> Path | None:
        best: tuple[float, Path] | None = None
        with os.scandir(folder) as entries:
            for entry in entries:
                if not entry.name.lower().endswith((".jpg", ".jpeg")):
                    continue
                if entry.is_symlink() or not entry.is_file(follow_symlinks=False):
                    continue
                mtime = entry.stat(follow_symlinks=False).st_mtime
                if now - mtime < PHOTO_MIN_AGE_S:
                    continue
                if best is None or mtime > best[0]:
                    best = (mtime, Path(entry.path))
        return best[1] if best else None

    def latest() -> Path | None:
        with lock:
            now = clock()
            if cache["at"] is not None and 0 <= now - cache["at"] < PROVIDER_CACHE_TTL_S:
                return cache["value"]
            try:
                value = scan(now)
            except OSError:
                value = None
            cache["at"], cache["value"] = now, value
            return value
    return latest


def _recent_incidents_provider(path: Path, limit: int = 10, *, clock=time.monotonic):
    """Incidencias recientes con caché por (mtime, size) y TTL ~2 s; registros enormes se rechazan."""
    lock = threading.Lock()
    cache: dict[str, Any] = {"at": None, "sig": None, "value": []}

    def recent() -> list[dict]:
        from robotica.incident_log import IncidentLog

        with lock:
            now = clock()
            if cache["at"] is not None and 0 <= now - cache["at"] < PROVIDER_CACHE_TTL_S:
                return cache["value"]
            try:
                info = path.stat()
            except FileNotFoundError:
                info = None
            sig = (info.st_mtime_ns, info.st_size) if info else None
            if info is not None and info.st_size > MAX_INCIDENT_LOG_BYTES:
                raise ValueError("registro de incidencias demasiado grande")
            if sig is None or sig != cache["sig"]:
                cache["value"] = [item.to_dict() for item in IncidentLog(path).load().incidents[-limit:]]
                cache["sig"] = sig
            cache["at"] = now
            return cache["value"]
    return recent


def _station_extras(args: argparse.Namespace) -> dict:
    """Registro de incidencias y preparación (sin envío) del informe externo."""
    from datetime import timedelta
    from functools import partial

    from robotica.external_report import build_report_request
    from robotica.incident_log import IncidentLog

    return {
        "log_incident": IncidentLog(args.incidencias).record,
        # La distancia válida más reciente puede tener unos segundos tras las fotos.
        "prepare_report": partial(build_report_request, mission_state="SAFE_STOPPED",
                                  max_distance_age=timedelta(seconds=30)),
    }


def _classifier(args: argparse.Namespace):
    from robotica.local_inference import classify_photo

    return lambda photo: classify_photo(args.modelo_dir, photo, min_confidence=args.confianza_minima)


def _install_signals(arbiter: StopArbiter, exit_flag: dict[str, bool]) -> None:
    def handler(number: int, _frame: object) -> None:
        exit_flag["exit"] = True
        arbiter.request(StopSource.OPERATOR_SIGNAL, signal.Signals(number).name)

    for name in ("SIGINT", "SIGTERM", "SIGHUP"):
        number = getattr(signal, name, None)
        if number is not None:
            signal.signal(number, handler)


def _print_round(number: int, total: int, outcome: str, snapshot: dict[str, Any]) -> None:
    print(json.dumps({"tool": "mission", "ronda": number, "rondas": total, "outcome": outcome,
                      "final": snapshot}, ensure_ascii=False, default=str), flush=True)


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    problem = _validate(args)
    if problem:
        print(json.dumps({"tool": "mission", "outcome": "ERROR", "reason": problem}))
        return 2
    from robotica.web_panel import build_panel

    arbiter = StopArbiter()
    bus = ControlBus(arbiter=arbiter)
    exit_flag = {"exit": False}
    _install_signals(arbiter, exit_flag)
    notifier = _SystemdNotifier()
    hooks, panel_beat = _build_hooks(args, notifier)
    if _without_supervisor(args):
        _log(f"AVISO: sin supervisor externo (autorizado por {args.sin_supervisor_autorizado_por.strip()}): "
             "la parada depende solo de este proceso y del interruptor de la HAT")
    panel = build_panel(bus, host=args.panel_host, port=args.panel_puerto,
                        token=os.environ[TOKEN_ENV].strip(), on_heartbeat=panel_beat,
                        latest_photo=_latest_photo_provider(args.fotos_dir),
                        recent_incidents=_recent_incidents_provider(args.incidencias))
    recorder = TelemetryRecorder(args.telemetria_dir, bus.latest,
                                 secrets=_telemetry_secrets(), log=_log)
    runner = MissionRunner(
        config=MissionConfig(drive_s=args.duracion_s, require_supervisor=not _without_supervisor(args),
                             require_station=args.modo == "linea" or args.exigir_estacion,
                             station_by_obstacle_s=args.estacion_por_obstaculo, rounds=args.rondas,
                             api_retry_s=args.api_reintento_s,
                             api_retry_window_s=args.api_reintentos_min * 60.0,
                             battery_low_v=args.bateria_baja_v),
        autonomy=_autonomy(args), hooks=hooks, bus=bus, arbiter=arbiter,
        policy_factory=_line_policy_factory(args) if args.modo == "linea" else None,
        monotonic=time.monotonic, wait=time.sleep, should_exit=lambda: exit_flag["exit"],
        on_round_end=lambda number, result, snap: _print_round(number, args.rondas, result, snap),
        recorder=recorder,
    )
    def ack_incident() -> bool:
        reply = bus.post_ack(time.monotonic())
        _log(f"INCIDENT_ACK:{'ACEPTADO' if reply.accepted else reply.reason}")
        return reply.accepted

    sources: list = []
    try:
        sources = start_stop_sources(
            arbiter, keyboard=args.parada_teclado,
            hat_button=args.parada_boton_hat or args.parada_boton_hat_estricta,
            keyboard_options={"action_keys": {
                "r": runner.confirm_next_round, "R": runner.confirm_next_round,
                "a": ack_incident, "A": ack_incident}},
            hat_options={"active_level": args.nivel_activo_boton_hat,
                         "fail_closed": args.parada_boton_hat_estricta},
            log=_log)
        names = [type(source).__name__ for source in sources]
        if args.rondas > 1 and "KeyboardStopSource" not in names:
            print(json.dumps({"tool": "mission", "outcome": "ERROR", "reason": "RONDAS_REQUIRE_KEYBOARD"}))
            return 2
        _log(f"fuentes de parada adicionales: {names or 'ninguna (señales, panel y latido)'}")
        panel.start()
        notifier.send("READY=1")
        keys = " · ESPACIO, P o S paran el robot" if "KeyboardStopSource" in names else ""
        if "KeyboardStopSource" in names:
            keys += " · A reconoce una incidencia abierta"
        if args.rondas > 1:
            keys += " · R confirma «robot colocado en la salida» antes de cada ronda nueva"
        _log(f"panel en http://<IP-de-la-Pi>:{panel.address[1]}/?clave=<{TOKEN_ENV}>{keys} · Ctrl+C para salir")
        outcome = runner.run()
    finally:
        stop_all(sources)
        panel.stop()
        recorder.close()
    # Las rondas intermedias ya imprimieron su línea al cerrarse; la última (o la
    # que acaba en parada) se imprime aquí, con el estado más reciente.
    if runner.rounds_reported < max(runner.rounds_started, 1):
        _print_round(max(runner.rounds_started, 1), args.rondas, outcome, bus.latest())
    # Una parada ordenada (panel, enlace, Ctrl+C) es una salida limpia: así el
    # ExecStopPost del servicio no la confunde con un fallo. STOP_FAILED o
    # INTERNAL_ERROR sí devuelven 1 y el supervisor enclava.
    return 0 if outcome in CLEAN_OUTCOMES or outcome.startswith("STOPPED:") else 1


if __name__ == "__main__":
    raise SystemExit(main())
