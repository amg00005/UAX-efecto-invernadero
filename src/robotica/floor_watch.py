"""Vigilancia del suelo con la cámara mientras el robot circula.

Un único hilo recorre el patrón de barrido: mueve el servo, espera a que se
asiente, captura, valida el brillo, clasifica y publica una observación
inmutable. ``step()`` hace una iteración completa y es lo que llaman los tests;
el hilo solo lo repite. Nada de aquí propaga excepciones.

Reglas de seguridad: un dato viejo NUNCA cuenta como seguro (``health`` pasa a
STALE si la última observación utilizable supera ``max_age_s``); las
observaciones con ``error`` no son utilizables; ``pause()`` aparca el servo y
CIERRA la cámara para que ``rpicam-still`` de la inspección pueda abrirla.
"""

from __future__ import annotations

import logging
import math
import threading
import time
from dataclasses import dataclass, replace
from enum import Enum
from typing import Any, Callable, Mapping, Protocol

from robotica.camera_grabber import Frame, FrameGrabber
from robotica.floor_hazard import HazardLevel, dark_floor_ratio, floor_visual_verdict, frame_brightness
from robotica.floor_scan import Pose, ScanPattern
from robotica.image_brightness import DEFAULT_DARK_THRESHOLD, REASON_DARK_IMAGE
from robotica.waste_classes import CLEAN_CLASS

LOGGER = logging.getLogger(__name__)
IDLE_WAIT_S = 0.05
JOIN_TIMEOUT_S = 3.0
ERROR_NO_FRAME = "NO_FRAME"
ERROR_SERVO = "SERVO_ERROR"
ERROR_CLASSIFY = "CLASSIFY_ERROR"


class CameraServoBackend(Protocol):
    def set_pan(self, degrees: float) -> None: ...

    def set_tilt(self, degrees: float) -> None: ...

    def park(self) -> None: ...


@dataclass(frozen=True)
class Classification:
    category: str
    confidence: float


Classify = Callable[[Frame], Classification]


def classification_from_scores(scores: Mapping[str, float]) -> Classification:
    """Clase ganadora y su confianza a partir de las puntuaciones del modelo."""
    if not scores:
        raise ValueError("el modelo no devolvió puntuaciones")
    label = max(scores, key=lambda name: scores[name])
    return Classification(str(label).strip().lower(), float(scores[label]))


class WatchHealth(str, Enum):
    OK = "OK"
    STALE = "STALE"
    NO_FRAMES = "NO_FRAMES"
    SERVO_FAIL = "SERVO_FAIL"
    SLOW = "SLOW"
    OFF = "OFF"


@dataclass(frozen=True)
class FloorObservation:
    at_monotonic: float
    pan_deg: float
    tilt_deg: float
    residue_conf: float  # confianza de la clase ganadora si NO es sin_residuo; 0 si no
    category: str | None  # None si no hubo clasificación (error o foto oscura)
    floor_dark_ratio: float
    brightness: float
    error: str | None = None
    inference_s: float = 0.0
    visual_hazard: HazardLevel = HazardLevel.NONE

    @property
    def usable(self) -> bool:
        return self.error is None

    def age(self, now: float) -> float:
        return now - self.at_monotonic

    def is_fresh(self, now: float, max_age_s: float) -> bool:
        return self.usable and 0.0 <= self.age(now) <= max_age_s

    def to_dict(self) -> dict[str, Any]:
        return {"at_monotonic": self.at_monotonic, "pan_deg": self.pan_deg, "tilt_deg": self.tilt_deg,
                "residue_conf": self.residue_conf, "category": self.category,
                "floor_dark_ratio": self.floor_dark_ratio, "brightness": self.brightness,
                "error": self.error, "inference_s": self.inference_s,
                "visual_hazard": self.visual_hazard.value}


@dataclass(frozen=True)
class WatchConfig:
    max_age_s: float = 1.5
    settle_s: float = 0.2
    slow_inference_s: float = 0.3
    failure_limit: int = 3
    dark_threshold: float = DEFAULT_DARK_THRESHOLD

    def __post_init__(self) -> None:
        for name in ("max_age_s", "slow_inference_s"):
            value = getattr(self, name)
            if not math.isfinite(value) or value <= 0:
                raise ValueError(f"{name} debe ser > 0")
        if not math.isfinite(self.settle_s) or self.settle_s < 0:
            raise ValueError("settle_s debe ser >= 0")
        if self.failure_limit < 1:
            raise ValueError("failure_limit debe ser >= 1")


@dataclass(frozen=True)
class RouteResidueDetector:
    """Residuo confirmado: conf >= min_conf y categoría != sin_residuo en N observaciones FRESCAS seguidas.

    Puro e inmutable. Una observación ausente, vieja, con error o limpia reinicia la cuenta;
    repetir la misma observación (mismo ``at_monotonic``) no cuenta dos veces.
    """

    min_conf: float = 0.75
    confirmations: int = 2
    max_age_s: float = 1.5
    streak: int = 0
    last_at: float | None = None
    category: str | None = None

    def __post_init__(self) -> None:
        if not 0 < self.min_conf <= 1:
            raise ValueError("min_conf debe estar en (0, 1]")
        if self.confirmations < 1:
            raise ValueError("confirmations debe ser >= 1")

    @property
    def confirmed(self) -> bool:
        return self.streak >= self.confirmations

    def _is_residue(self, obs: FloorObservation) -> bool:
        return (obs.usable and obs.category not in (None, CLEAN_CLASS)
                and obs.residue_conf >= self.min_conf)

    def update(self, obs: FloorObservation | None, now: float) -> "RouteResidueDetector":
        if obs is None:
            return replace(self, streak=0, last_at=None, category=None)
        if obs.at_monotonic == self.last_at:
            return self
        if not obs.is_fresh(now, self.max_age_s) or not self._is_residue(obs):
            return replace(self, streak=0, last_at=obs.at_monotonic, category=None)
        return replace(self, streak=self.streak + 1, last_at=obs.at_monotonic, category=obs.category)


class FloorWatch:
    def __init__(self, servo: CameraServoBackend, grabber: FrameGrabber, classify: Classify,
                 pattern: ScanPattern | None = None, cfg: WatchConfig | None = None,
                 monotonic: Callable[[], float] = time.monotonic,
                 speed_source: Callable[[], float | None] | None = None,
                 sleep: Callable[[float], object] | None = None) -> None:
        self._servo, self._grabber, self._classify = servo, grabber, classify
        self._pattern = pattern or ScanPattern()
        self._cfg = cfg or WatchConfig()
        self._monotonic = monotonic
        self._speed_source = speed_source
        self._stop_event = threading.Event()
        self._sleep = sleep or (lambda seconds: self._stop_event.wait(seconds))
        self._state = threading.Lock()  # protege los campos publicados
        self._io = threading.RLock()  # serializa el acceso al hardware
        self._thread: threading.Thread | None = None
        self._running = False
        self._paused = False
        self._latest: FloorObservation | None = None
        self._last_ok_at: float | None = None
        self._servo_failures = 0
        self._grab_failures = 0
        self._slow = False
        self._last_error: str | None = None
        self._index = 0
        self._count = 0
        self._last_dwell = IDLE_WAIT_S

    # ---- consulta ----
    def latest(self) -> FloorObservation | None:
        with self._state:
            return self._latest

    def health(self) -> WatchHealth:
        now = self._monotonic()
        with self._state:
            if not self._running or self._paused:
                return WatchHealth.OFF
            limit = self._cfg.failure_limit
            if self._servo_failures >= limit:
                return WatchHealth.SERVO_FAIL
            if self._grab_failures >= limit:
                return WatchHealth.NO_FRAMES
            if self._last_ok_at is None or now - self._last_ok_at > self._cfg.max_age_s:
                return WatchHealth.STALE
            return WatchHealth.SLOW if self._slow else WatchHealth.OK

    def status(self) -> dict[str, Any]:
        health = self.health()
        now = self._monotonic()
        with self._state:
            latest = self._latest
            return {
                "health": health.value, "running": self._running, "paused": self._paused,
                "observations": self._count, "age_s": None if latest is None else latest.age(now),
                "servo_failures": self._servo_failures, "grab_failures": self._grab_failures,
                "slow": self._slow, "last_error": self._last_error,
                "latest": None if latest is None else latest.to_dict(),
            }

    # ---- ciclo de vida ----
    def start(self) -> None:
        with self._state:
            if self._running:
                return
            self._running, self._paused = True, False
            self._stop_event.clear()
            thread = threading.Thread(target=self._loop, name="floor-watch", daemon=True)
            self._thread = thread
        thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        with self._state:
            thread, self._thread = self._thread, None
        if thread is not None and thread is not threading.current_thread():
            thread.join(JOIN_TIMEOUT_S)
        with self._state:
            self._running = False
        self._release_hardware()

    def pause(self) -> None:
        with self._state:
            self._paused = True
        self._release_hardware()

    def resume(self) -> None:
        with self._state:
            self._paused = False
            self._servo_failures = self._grab_failures = 0

    def _release_hardware(self) -> None:
        with self._io:  # espera a que acabe el paso en curso
            for label, action in (("aparcar servo", self._servo.park), ("cerrar cámara", self._grabber.close)):
                try:
                    action()
                except Exception as exc:  # noqa: BLE001
                    LOGGER.error("floor_watch: fallo al %s: %s", label, exc)

    # ---- hilo ----
    def _loop(self) -> None:
        while not self._stop_event.is_set():
            started = self._monotonic()
            self.step()
            remaining = self._last_dwell - (self._monotonic() - started)
            try:
                self._sleep(max(0.0, remaining))
            except Exception:  # noqa: BLE001
                LOGGER.exception("floor_watch: fallo en la espera")
                self._stop_event.wait(IDLE_WAIT_S)

    def step(self) -> FloorObservation | None:
        """Una iteración: servo -> asentar -> capturar -> validar -> clasificar -> publicar."""
        try:
            with self._io:
                with self._state:
                    if self._paused:
                        self._last_dwell = IDLE_WAIT_S
                        return None
                return self._run_step()
        except Exception as exc:  # noqa: BLE001 - el hilo nunca propaga
            LOGGER.exception("floor_watch: error inesperado")
            with self._state:
                self._last_error = f"UNEXPECTED: {exc}"
                self._grab_failures += 1
                self._last_dwell = IDLE_WAIT_S
            return None

    def _current_speed(self) -> float | None:
        if self._speed_source is None:
            return 0.0
        try:
            return self._speed_source()
        except Exception:  # noqa: BLE001
            return None

    def _run_step(self) -> FloorObservation | None:
        pose = self._pattern.pose_at(self._index, self._current_speed())
        self._index += 1
        self._last_dwell = pose.dwell_s
        if not self._move(pose):
            return None
        self._sleep(self._cfg.settle_s)
        frame = self._capture()
        if frame is None:
            return None
        return self._publish(self._observe(pose, frame))

    def _move(self, pose: Pose) -> bool:
        try:
            self._servo.set_tilt(pose.tilt_deg)
            self._servo.set_pan(pose.pan_deg)
        except Exception as exc:  # noqa: BLE001
            LOGGER.error("floor_watch: fallo del servo: %s", exc)
            with self._state:
                self._servo_failures += 1
                self._last_error = f"{ERROR_SERVO}: {exc}"
            return False
        with self._state:
            self._servo_failures = 0
        return True

    def _capture(self) -> Frame | None:
        try:
            frame = self._grabber.grab()
        except Exception as exc:  # noqa: BLE001
            LOGGER.error("floor_watch: fallo de cámara: %s", exc)
            frame = None
        with self._state:
            if frame is None:
                self._grab_failures += 1
                self._last_error = ERROR_NO_FRAME
            else:
                self._grab_failures = 0
        return frame

    def _observe(self, pose: Pose, frame: Frame) -> FloorObservation:
        brightness = frame_brightness(frame)
        ratio = dark_floor_ratio(frame)
        base = FloorObservation(self._monotonic(), pose.pan_deg, pose.tilt_deg, 0.0, None, ratio, brightness)
        if self._cfg.dark_threshold > 0 and brightness < self._cfg.dark_threshold:
            return replace(base, error=REASON_DARK_IMAGE, visual_hazard=HazardLevel.WARN)
        hazard = floor_visual_verdict(frame, self._cfg.dark_threshold).level
        started = self._monotonic()
        try:
            result = self._classify(frame)
        except Exception as exc:  # noqa: BLE001
            LOGGER.error("floor_watch: fallo al clasificar: %s", exc)
            return replace(base, error=f"{ERROR_CLASSIFY}: {exc}", visual_hazard=hazard,
                           inference_s=self._monotonic() - started)
        elapsed = self._monotonic() - started
        conf = 0.0 if result.category == CLEAN_CLASS else float(result.confidence)
        return replace(base, residue_conf=conf, category=result.category, visual_hazard=hazard,
                       inference_s=elapsed, at_monotonic=self._monotonic())

    def _publish(self, obs: FloorObservation) -> FloorObservation:
        with self._state:
            self._latest = obs
            self._count += 1
            self._slow = obs.inference_s > self._cfg.slow_inference_s
            self._last_error = obs.error
            if obs.usable:
                self._last_ok_at = obs.at_monotonic
        return obs
