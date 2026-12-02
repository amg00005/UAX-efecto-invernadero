"""Registro de incidencias de residuos para que una persona las revise y las retire.

Cada INCIDENCIA de la IA local (residuo detectado, confianza baja o fallo de
inferencia) se anota con fecha, estación, clase, confianza, motivo y la foto
(ruta y SHA-256). Después, una persona marca la incidencia como ``retirada`` o
``descartada`` (falso aviso). Una decisión OK no genera incidencia.

El registro es un archivo JSON Lines de solo añadir: nunca se reescribe una
línea, cada cambio de estado es un evento nuevo y el estado actual se obtiene
leyendo todos los eventos. Así un corte de corriente solo puede dañar la
última línea, que se ignora y se cuenta al leer.

Límites: solo biblioteca estándar; un único proceso escritor (la misión); no
mueve el robot, no envía datos fuera y no guarda nombres de personas (la nota
es texto libre corto: no escribas datos personales en ella). Por defecto vive
en ``datos/``, que Git ignora.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import uuid
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from os import PathLike
from pathlib import Path

from robotica.camera_validation import validate_camera_image
from robotica.track_map import clean_position
from robotica.waste_classes import WASTE_CLASSES

DEFAULT_LOG_PATH = Path("datos/incidencias.jsonl")
STATUS_PENDING = "pendiente"
STATUS_REMOVED = "retirada"
STATUS_DISMISSED = "descartada"
FINAL_STATUSES = (STATUS_REMOVED, STATUS_DISMISSED)
MAX_NOTE_CHARS = 200
MAX_LABEL_CHARS = 64
_EVENT_CREATED = "creada"
_EVENT_STATUS = "estado"


@dataclass(frozen=True)
class Incident:
    """Estado actual de una incidencia, reconstruido a partir de sus eventos."""

    incident_id: str
    created_at: datetime
    station_id: str
    category: str | None
    confidence: float
    reason: str
    photo: str | None
    photo_sha256: str | None
    photo_problem: str | None
    model_sha256: str | None
    status: str = STATUS_PENDING
    updated_at: datetime | None = None
    note: str | None = None
    # Dónde se detectó (cm en el plano de la pista; ver track_map.py) o None.
    position: dict | None = None

    def to_dict(self) -> dict[str, object]:
        return {
            "incident_id": self.incident_id,
            "created_at": self.created_at.isoformat(),
            "station_id": self.station_id,
            "category": self.category,
            "confidence": self.confidence,
            "reason": self.reason,
            "photo": self.photo,
            "photo_sha256": self.photo_sha256,
            "photo_problem": self.photo_problem,
            "model_sha256": self.model_sha256,
            "status": self.status,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "note": self.note,
            "position": self.position,
        }


@dataclass(frozen=True)
class LogResult:
    """``incident`` existe solo si ``ok``; si no, ``reason`` explica por qué no se anotó."""

    ok: bool
    reason: str
    incident: Incident | None = None


@dataclass(frozen=True)
class LogContents:
    """Incidencias en orden de creación y número de líneas ilegibles que se ignoraron."""

    incidents: tuple[Incident, ...]
    skipped_lines: int

    def pending(self) -> tuple[Incident, ...]:
        return tuple(i for i in self.incidents if i.status == STATUS_PENDING)


def _require_aware(name: str, value: object) -> datetime:
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{name} debe ser un datetime con zona horaria")
    return value


def _clean_label(value: object, max_chars: int = MAX_LABEL_CHARS) -> str | None:
    if not isinstance(value, str):
        return None
    text = value.strip()
    return text if text and len(text) <= max_chars and text.isprintable() else None


def _confidence(value: object) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    return number if 0.0 <= number <= 1.0 else None  # NaN no cumple ninguna comparación


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 16), b""):
            digest.update(block)
    return digest.hexdigest()


class IncidentLog:
    """Registro de incidencias en un archivo JSON Lines de solo añadir."""

    def __init__(self, path: str | PathLike[str] = DEFAULT_LOG_PATH) -> None:
        self.path = Path(path)

    # --- escritura ---

    def _append(self, event: dict[str, object]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        line = json.dumps(event, ensure_ascii=False, separators=(",", ":"))
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(line + "\n")
            handle.flush()
            os.fsync(handle.fileno())

    def record(
        self,
        *,
        decision: str,
        confidence: float,
        reason: str,
        station_id: str,
        now: datetime,
        category: str | None = None,
        photo: str | PathLike[str] | None = None,
        model_sha256: str | None = None,
        position: dict | None = None,
    ) -> LogResult:
        """Anota una INCIDENCIA. Una decisión OK o datos inválidos no se anotan (``ok=False``).

        Una foto ausente o que no pasa ``validate_camera_image`` no impide anotar la
        incidencia (alguien debe revisar la zona igualmente): se guarda sin foto y
        con el motivo en ``photo_problem``. Una hora sin zona horaria lanza ValueError.
        """
        _require_aware("now", now)
        if decision != "INCIDENCIA":
            return LogResult(ok=False, reason="solo se anotan decisiones INCIDENCIA")
        value = _confidence(confidence)
        if value is None:
            return LogResult(ok=False, reason="la confianza debe estar entre 0 y 1")
        if category is not None and category not in WASTE_CLASSES:
            return LogResult(ok=False, reason="la clase no es una de las clases de residuos")
        clean_reason = _clean_label(reason)
        if clean_reason is None:
            return LogResult(ok=False, reason="falta el motivo de la incidencia")
        station = _clean_label(station_id)
        if station is None:
            return LogResult(ok=False, reason="falta un identificador de estación válido")
        if model_sha256 is not None and _clean_label(model_sha256) is None:
            return LogResult(ok=False, reason="la huella del modelo no es válida")

        photo_path = photo_sha = problem = None
        if photo is None:
            problem = "sin foto"
        else:
            check = validate_camera_image(photo)
            if not check.ok:
                problem = f"foto no válida: {check.reason}"
            else:
                try:
                    photo_sha = _sha256(Path(photo))
                    photo_path = str(photo)
                except OSError as error:
                    problem = f"no se pudo leer la foto: {type(error).__name__}"

        incident = Incident(
            incident_id=f"INC-{now.astimezone(timezone.utc):%Y%m%dT%H%M%SZ}-{uuid.uuid4().hex[:6]}",
            created_at=now, station_id=station, category=category, confidence=value,
            reason=clean_reason, photo=photo_path, photo_sha256=photo_sha, photo_problem=problem,
            model_sha256=model_sha256, position=clean_position(position),
        )
        event = {"event": _EVENT_CREATED, **incident.to_dict()}
        for key in ("status", "updated_at", "note"):
            event.pop(key)
        self._append(event)
        return LogResult(ok=True, reason="ok", incident=incident)

    def record_inference(self, result: object, *, station_id: str, now: datetime,
                         photo: str | PathLike[str] | None = None) -> LogResult:
        """Atajo para un ``LocalInferenceResult`` (o cualquier objeto con los mismos campos)."""
        return self.record(
            decision=getattr(result, "decision", None), confidence=getattr(result, "confidence", None),
            reason=getattr(result, "reason", None), category=getattr(result, "category", None),
            model_sha256=getattr(result, "model_sha256", None),
            station_id=station_id, now=now, photo=photo,
        )

    def update_status(self, incident_id: str, *, status: str, now: datetime,
                      note: str | None = None) -> LogResult:
        """Marca una incidencia pendiente como ``retirada`` o ``descartada``.

        Solo se puede cerrar una incidencia que exista y siga pendiente; el cierre
        no se puede deshacer (si fue un error, se anota una incidencia nueva).
        """
        _require_aware("now", now)
        if status not in FINAL_STATUSES:
            return LogResult(ok=False, reason="el estado debe ser retirada o descartada")
        clean_note = None
        if note is not None:
            clean_note = _clean_label(note, MAX_NOTE_CHARS)
            if clean_note is None:
                return LogResult(ok=False, reason=f"la nota debe ser texto de 1 a {MAX_NOTE_CHARS} caracteres")
        current = {i.incident_id: i for i in self.load().incidents}.get(incident_id)
        if current is None:
            return LogResult(ok=False, reason="no existe esa incidencia")
        if current.status != STATUS_PENDING:
            return LogResult(ok=False, reason=f"la incidencia ya está {current.status}")
        if now < current.created_at:
            return LogResult(ok=False, reason="la hora del cambio es anterior a la incidencia")
        self._append({"event": _EVENT_STATUS, "incident_id": incident_id, "status": status,
                      "updated_at": now.isoformat(), "note": clean_note})
        return LogResult(ok=True, reason="ok",
                         incident=replace(current, status=status, updated_at=now, note=clean_note))

    # --- lectura ---

    def load(self) -> LogContents:
        """Reconstruye el estado; las líneas ilegibles o incoherentes se ignoran y se cuentan."""
        if not self.path.is_file():
            return LogContents(incidents=(), skipped_lines=0)
        incidents: dict[str, Incident] = {}
        skipped = 0
        with self.path.open("r", encoding="utf-8", errors="replace") as handle:
            for line in handle:
                if not line.strip():
                    continue
                try:
                    event = json.loads(line)
                    kind = event["event"]
                    if kind == _EVENT_CREATED:
                        incident = Incident(
                            incident_id=str(event["incident_id"]),
                            created_at=_require_aware("created_at", datetime.fromisoformat(event["created_at"])),
                            station_id=str(event["station_id"]), category=event.get("category"),
                            confidence=float(event["confidence"]), reason=str(event["reason"]),
                            photo=event.get("photo"), photo_sha256=event.get("photo_sha256"),
                            photo_problem=event.get("photo_problem"), model_sha256=event.get("model_sha256"),
                            position=clean_position(event.get("position")),
                        )
                        if incident.incident_id in incidents:
                            raise ValueError("id repetido")
                        incidents[incident.incident_id] = incident
                    elif kind == _EVENT_STATUS:
                        target = incidents[event["incident_id"]]
                        if target.status != STATUS_PENDING or event["status"] not in FINAL_STATUSES:
                            raise ValueError("transición inválida")
                        incidents[target.incident_id] = replace(
                            target, status=event["status"], note=event.get("note"),
                            updated_at=_require_aware("updated_at", datetime.fromisoformat(event["updated_at"])))
                    else:
                        raise ValueError("evento desconocido")
                except (ValueError, KeyError, TypeError, AttributeError):
                    skipped += 1
        return LogContents(incidents=tuple(incidents.values()), skipped_lines=skipped)


# --- línea de órdenes: para la persona que revisa las incidencias ---

def _format(incident: Incident) -> str:
    clase = incident.category or "?"
    foto = incident.photo or f"(sin foto: {incident.photo_problem})"
    texto = (f"{incident.incident_id}  {incident.created_at:%Y-%m-%d %H:%M}  {incident.station_id}  "
             f"{clase} ({incident.confidence:.2f}, {incident.reason})  {incident.status}  {foto}")
    return texto + (f"  nota: {incident.note}" if incident.note else "")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m robotica.incident_log",
        description="Lista las incidencias de residuos y marca las revisadas. No mueve el robot.")
    parser.add_argument("--registro", type=Path, default=DEFAULT_LOG_PATH, help="archivo JSON Lines")
    sub = parser.add_subparsers(dest="orden", required=True)
    listar = sub.add_parser("listar", help="muestra las incidencias")
    listar.add_argument("--todas", action="store_true", help="incluye las ya cerradas")
    for nombre, estado in (("retirar", STATUS_REMOVED), ("descartar", STATUS_DISMISSED)):
        orden = sub.add_parser(nombre, help=f"marca una incidencia como {estado}")
        orden.add_argument("id")
        orden.add_argument("--nota", help="texto corto, sin datos personales")
        orden.set_defaults(estado=estado)
    args = parser.parse_args(argv)
    log = IncidentLog(args.registro)

    if args.orden == "listar":
        contents = log.load()
        shown = contents.incidents if args.todas else contents.pending()
        for incident in shown:
            print(_format(incident))
        print(f"{len(shown)} incidencia(s) {'en total' if args.todas else 'pendiente(s)'}")
        if contents.skipped_lines:
            print(f"aviso: {contents.skipped_lines} línea(s) ilegible(s) ignorada(s)", file=sys.stderr)
        return 0
    result = log.update_status(args.id, status=args.estado, now=datetime.now(timezone.utc), note=args.nota)
    print(_format(result.incident) if result.ok else f"no se cambió: {result.reason}",
          file=sys.stdout if result.ok else sys.stderr)
    return 0 if result.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
