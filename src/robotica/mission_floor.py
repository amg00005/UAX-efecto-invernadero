"""Vigilancia del suelo durante la marcha para ``MissionRunner`` (mixin).

Dos fuentes independientes, las dos decididas SOLO dentro de ``_drive_loop`` y siempre
a través del ``StopArbiter`` (ninguna vía de movimiento nueva):

* Precipicio por grises (``CliffDetector``): los tres sensores sin suelo en lecturas
  seguidas. Con ``cliff_mode="parar"`` enclava ``MISSION/CLIFF_DETECTED``; con
  ``"avisar"`` solo anota el evento y reduce la velocidad.
* Cámara (``FloorWatch``, hilo aparte que mira el suelo en barrido): residuo en la ruta
  confirmado (se anota ``RESIDUE_EN_RUTA`` con su posición y se sigue: no se cuenta dos
  veces), suelo oscuro (reduce velocidad) y salud de la vigilancia. En modo ``exigir``,
  perder la vigilancia más de ``grace_s`` enclava ``MISSION/FLOOR_WATCH_LOST``; en
  ``avisar`` solo avisa y va más despacio; en ``observar`` solo registra.

La cámara se comparte con ``rpicam-still``: se pausa (y se libera) durante la inspección.
El hilo de la cámara nunca impide parar: ``stop()`` va en el ``finally`` de ``run``.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from math import isfinite
from typing import Any, Callable

from robotica.autonomy import MIN_SPEED, DriveCommand, MotionState
from robotica.floor_hazard import CliffDetector, HazardCalibrationError, HazardLevel
from robotica.floor_watch import FloorObservation, RouteResidueDetector, WatchHealth
from robotica.stop_arbiter import StopSource
from robotica.waste_classes import WASTE_CLASSES

WATCH_MODES = ("off", "observar", "avisar", "exigir")
CLIFF_MODES = ("off", "avisar", "parar")
SLOW_FACTOR = 0.6
RESIDUE_COOLDOWN_S = 6.0
MAX_RESIDUES_KEPT = 10
MAX_OBSERVATION_AGE_S = 1.5
HEALTHY = (WatchHealth.OK, WatchHealth.SLOW)
CLIFF_FRACTIONS = (0.5, 0.25)  # fracción del mínimo del suelo; se prueba de la más estricta a la más laxa
MAX_STATION_LABEL = 64

STOP_CLIFF = "CLIFF_DETECTED"
STOP_WATCH_LOST = "FLOOR_WATCH_LOST"
EVENT_RESIDUE = "RESIDUE_EN_RUTA"
EVENT_DEGRADED = "FLOOR_WATCH_DEGRADED"
EVENT_CLIFF_WARNING = "CLIFF_WARNING"


@dataclass(frozen=True)
class FloorConfig:
    mode: str = "off"  # vigilancia de cámara
    cliff_mode: str = "off"  # precipicio por grises
    grace_s: float = 2.0
    min_conf: float = 0.75
    confirmations: int = 2
    cooldown_s: float = RESIDUE_COOLDOWN_S

    def __post_init__(self) -> None:
        if self.mode not in WATCH_MODES:
            raise ValueError(f"mode debe ser uno de {WATCH_MODES}")
        if self.cliff_mode not in CLIFF_MODES:
            raise ValueError(f"cliff_mode debe ser uno de {CLIFF_MODES}")
        for name in ("grace_s", "cooldown_s"):
            value = getattr(self, name)
            if not isinstance(value, (int, float)) or isinstance(value, bool) or not isfinite(value) or value < 0:
                raise ValueError(f"{name} debe ser un número >= 0")
        RouteResidueDetector(min_conf=self.min_conf, confirmations=self.confirmations)  # valida


class SpeedProbe:
    """Velocidad actual del robot para el barrido; se enlaza al runner cuando existe."""

    def __init__(self) -> None:
        self._source: Callable[[], float | None] | None = None

    def bind(self, source: Callable[[], float | None]) -> None:
        self._source = source

    def __call__(self) -> float | None:
        source = self._source
        return None if source is None else source()


def make_cliff_detector(calibration: Any) -> tuple[CliffDetector | None, str]:
    """Detector de precipicio de la calibración y un mensaje; ``(None, motivo)`` si no se puede separar."""
    errors: list[str] = []
    for fraction in CLIFF_FRACTIONS:
        try:
            detector = CliffDetector.from_calibration(calibration, fraction=fraction)
        except HazardCalibrationError as error:
            errors.append(str(error))
            continue
        return detector, f"precipicio por grises activo (umbral {fraction:g} x suelo mínimo)"
    return None, errors[0] if errors else "calibración no válida para el precipicio"


class FloorMixin:
    """Lógica de vigilancia del suelo; se apoya en los métodos y atributos de ``MissionRunner``."""

    _config: Any
    _hooks: Any
    _arbiter: Any
    _live: Any
    _monotonic: Any
    _patrol_active: bool
    _patrol_current: int | None
    _patrol_tracker: Any

    def _floor_init(self) -> None:
        self._floor_residue: RouteResidueDetector | None = None  # se crea con la configuración al usarlo
        self._floor_cliff: CliffDetector | None = None  # el hook se lee al usarlo (se puede poner tras construir)
        self._floor_cliff_state = "ok"
        self._floor_residues: list[dict[str, Any]] = []
        self._floor_cooldown_until = 0.0
        self._floor_grace_until = 0.0
        self._floor_bad_since: float | None = None
        self._floor_noted: set[str] = set()
        self._floor_slow = False

    @property
    def _floor_watch_on(self) -> bool:
        cfg = self._config.floor
        return cfg is not None and cfg.mode != "off" and self._hooks.floor_watch is not None

    def _cliff_detector(self) -> CliffDetector | None:
        if self._config.floor is None:
            return None
        return self._floor_cliff if self._floor_cliff is not None else self._hooks.cliff

    # --- ciclo de vida de la cámara ---------------------------------------
    def current_speed(self) -> float | None:
        """Velocidad ordenada ahora (0 parado); la usa el barrido para no moverse a velocidad alta."""
        command = self._live.command
        return 0.0 if command is None else float(command.speed)

    def _floor_leg_begin(self) -> None:
        """Al empezar a conducir: arranca (o reanuda) la cámara y da el margen de arranque."""
        cfg = self._config.floor
        if cfg is None:
            return
        self._floor_grace_until = self._monotonic() + cfg.grace_s
        self._floor_bad_since = None
        self._floor_slow = False
        if self._floor_watch_on:
            self._floor_call("resume")
            self._floor_call("start")

    def _floor_call(self, method: str) -> None:
        watch = self._hooks.floor_watch
        if watch is None or self._config.floor is None:
            return
        try:
            getattr(watch, method)()
        except Exception as error:  # noqa: BLE001 - la cámara nunca debe romper la misión
            self._hooks.log(f"vigilancia del suelo: {method} fallido ({type(error).__name__})")

    def _floor_pause(self) -> None:
        self._floor_call("pause")

    def _floor_resume(self) -> None:
        self._floor_call("resume")

    def _floor_stop(self) -> None:
        self._floor_call("stop")

    # --- comprobación en cada ciclo de conducción --------------------------
    def _check_floor(self) -> None:
        cfg = self._config.floor
        if cfg is None:
            return
        slow = self._check_cliff(cfg)
        if self._floor_watch_on:
            slow = self._check_watch(cfg, self._hooks.floor_watch) or slow
        self._floor_slow = slow

    def _check_cliff(self, cfg: FloorConfig) -> bool:
        detector = self._cliff_detector()
        if detector is None or self._hooks.read_grayscale is None:
            return False
        detector, verdict = detector.update(self._read_grayscale())
        self._floor_cliff = detector
        self._floor_cliff_state = {HazardLevel.STOP: "STOP", HazardLevel.WARN: "WARN"}.get(verdict.level, "ok")
        stop = verdict.level is HazardLevel.STOP
        if stop and cfg.cliff_mode == "parar":
            self._event(STOP_CLIFF)
            self._arbiter.request(StopSource.MISSION, STOP_CLIFF)
            return False
        self._note_episode("cliff", stop, EVENT_CLIFF_WARNING)
        return stop

    def _check_watch(self, cfg: FloorConfig, watch: Any) -> bool:
        now = self._monotonic()
        obs = watch.latest()
        self._track_residue(cfg, obs, now)
        degraded = self._watch_degraded(cfg, watch, now)
        visual = (obs is not None and obs.visual_hazard is HazardLevel.WARN
                  and 0.0 <= obs.age(now) <= MAX_OBSERVATION_AGE_S)
        return cfg.mode in ("avisar", "exigir") and (visual or degraded)

    def _watch_degraded(self, cfg: FloorConfig, watch: Any, now: float) -> bool:
        """True si la vigilancia lleva más de ``grace_s`` sin estar sana (tras el margen de arranque)."""
        if now < self._floor_grace_until:
            return False
        if watch.health() in HEALTHY:
            self._floor_bad_since = None
            self._note_episode("degraded", False, EVENT_DEGRADED)
            return False
        if self._floor_bad_since is None:
            self._floor_bad_since = now
        if now - self._floor_bad_since <= cfg.grace_s:
            return False
        if cfg.mode == "exigir":
            self._event(f"{STOP_WATCH_LOST}:{watch.health().value}")
            self._arbiter.request(StopSource.MISSION, STOP_WATCH_LOST)
            return False
        self._note_episode("degraded", True, f"{EVENT_DEGRADED}:{watch.health().value}")
        return True

    def _note_episode(self, key: str, active: bool, text: str) -> None:
        """Anota el evento una vez por episodio (hasta que la condición desaparezca)."""
        if not active:
            self._floor_noted.discard(key)
        elif key not in self._floor_noted:
            self._floor_noted.add(key)
            self._event(text)

    # --- residuo en la ruta -------------------------------------------------
    def _track_residue(self, cfg: FloorConfig, obs: FloorObservation | None, now: float) -> None:
        if now < self._floor_cooldown_until:
            return
        if self._floor_residue is None:
            self._floor_residue = RouteResidueDetector(min_conf=cfg.min_conf, confirmations=cfg.confirmations)
        detector = self._floor_residue.update(obs, now)
        if not detector.confirmed or obs is None:
            self._floor_residue = detector
            return
        self._register_residue(detector.category, obs.residue_conf, now)
        self._floor_residue = replace(detector, streak=0, last_at=None, category=None)
        self._floor_cooldown_until = now + cfg.cooldown_s

    def _leg_label(self) -> str | None:
        if not self._patrol_active:
            return None
        number = self._patrol_current
        tracker = self._patrol_tracker
        if number is None or tracker is None:
            return "SALIDA"
        return str(tracker.station_id(number))

    def _register_residue(self, category: str | None, confidence: float, now: float) -> None:
        leg = self._leg_label()
        seconds = round(max(0.0, now - (self._live.drive_started or now)), 1)
        entry = {"tramo": leg, "t_s": seconds, "categoria": category,
                 "confianza": round(float(confidence), 2), "en_ruta": True}
        position = self._odometry_now()
        if position is not None:
            entry["distancia_cm"] = round(position.distancia_cm, 1)
        self._floor_residues = (self._floor_residues + [entry])[-MAX_RESIDUES_KEPT:]
        self._event(f"{EVENT_RESIDUE}:{category}:{entry['confianza']:.2f}@{leg or 'RUTA'}+{seconds:g}s")
        self._floor_log_incident(entry)

    def _floor_log_incident(self, entry: dict[str, Any]) -> None:
        log = self._hooks.log_incident
        if log is None:
            return
        station = f"EN_RUTA:{entry['tramo'] or 'RUTA'}+{entry['t_s']:g}s"[:MAX_STATION_LABEL]
        category = entry["categoria"] if entry["categoria"] in WASTE_CLASSES else None
        try:
            outcome = log(decision="INCIDENCIA", confidence=min(1.0, max(0.0, entry["confianza"])),
                          reason=EVENT_RESIDUE, station_id=station, now=self._wall_clock(),
                          category=category, photo=None)
            if getattr(outcome, "ok", True) is False:
                self._hooks.log(f"incidencia en ruta no registrada: {getattr(outcome, 'reason', '?')}")
        except Exception as error:  # noqa: BLE001 - registrar nunca para la marcha
            self._hooks.log(f"incidencia en ruta no registrada ({type(error).__name__})")

    # --- velocidad -----------------------------------------------------------
    def _floor_limit(self, command: DriveCommand) -> DriveCommand:
        """Reduce la velocidad (x0,6, nunca por debajo de MIN_SPEED) con el suelo en aviso."""
        if not self._floor_slow or command.speed <= 0 or command.state is MotionState.RAMP:
            return command
        reduced = min(command.speed, max(command.speed * SLOW_FACTOR, MIN_SPEED))
        return command if reduced == command.speed else replace(command, speed=round(reduced, 3))

    # --- telemetría ----------------------------------------------------------
    def _floor_snapshot(self) -> dict[str, Any] | None:
        cfg = self._config.floor
        cliff = self._cliff_detector()
        if cfg is None or not (self._floor_watch_on or cliff is not None):
            return None
        data: dict[str, Any] = {
            "modo": cfg.mode, "salud": "OFF", "edad_s": None, "pan": None, "tilt": None,
            "ultima_deteccion": None, "peligro": "NONE", "precipicio": self._floor_cliff_state if cliff is not None else "off",
            "residuos_en_ruta": list(self._floor_residues),
        }
        if self._floor_watch_on:
            data.update(self._watch_fields(self._hooks.floor_watch))
        return data

    def _watch_fields(self, watch: Any) -> dict[str, Any]:
        try:
            status = watch.status()
        except Exception:  # noqa: BLE001 - el panel nunca debe romper la telemetría
            return {"salud": "SERVO_FAIL"}
        latest = status.get("latest") or {}
        age = status.get("age_s")
        detection = None
        if latest.get("category"):
            detection = {"categoria": latest["category"], "confianza": round(float(latest["residue_conf"]), 2)}
        return {
            "salud": status.get("health", "OFF"),
            "edad_s": None if age is None else round(float(age), 1),
            "pan": latest.get("pan_deg"), "tilt": latest.get("tilt_deg"),
            "ultima_deteccion": detection, "peligro": latest.get("visual_hazard", "NONE"),
        }
