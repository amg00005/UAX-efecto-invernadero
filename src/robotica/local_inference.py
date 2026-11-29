"""Inferencia local de inspección de residuos sobre una foto, con latencia y motivo.

Decisión: la clase ganadora ``sin_residuo`` con confianza suficiente es OK; cualquier
otra clase conocida con confianza suficiente es INCIDENCIA (``WASTE_DETECTED``, con
``category``); confianza baja es INCIDENCIA (``LOW_CONFIDENCE``). Un modelo sin la
clase ``sin_residuo`` (solo materiales) es válido pero nunca puede dar OK
(``can_report_ok`` = False). Se mantiene el modelo antiguo con etiquetas exactas
ok/incidencia. La IA solo emite una decisión de inspección: nunca ordena movimiento. Ante
cualquier fallo (imagen inválida, modelo ausente o roto, etiquetas
incorrectas, tiempo agotado o confianza baja) el resultado es INCIDENCIA con un
motivo y el robot debe permanecer detenido. Funciona sin Internet.
"""

from __future__ import annotations

import logging
import math
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Mapping

from robotica.camera_validation import validate_camera_image
from robotica.waste_classes import CLEAN_CLASS, WASTE_CLASSES
from robotica.vision_model import (
    LABELS_FILENAME,
    MODEL_FILENAME,
    ImageClassifier,
    ModelDependencyError,
    ModelLabelsError,
    ModelUnavailableError,
    TfliteImageClassifier,
)

DECISION_OK = "OK"
DECISION_INCIDENCIA = "INCIDENCIA"

REASON_CLASSIFIED = "CLASSIFIED"
REASON_LOW_CONFIDENCE = "LOW_CONFIDENCE"
REASON_MODEL_ERROR = "MODEL_ERROR"
REASON_TIMEOUT = "TIMEOUT"
REASON_IMAGE_INVALID = "IMAGE_INVALID"
REASON_LABELS_INVALID = "LABELS_INVALID"
REASON_MODEL_MISSING = "MODEL_MISSING"
REASON_WASTE_DETECTED = "WASTE_DETECTED"

LEGACY_LABELS = frozenset({"ok", "incidencia"})

REASON_DESCRIPTIONS = {
    REASON_CLASSIFIED: "clasificación con confianza suficiente",
    REASON_LOW_CONFIDENCE: "incierto: confianza por debajo del umbral",
    REASON_MODEL_ERROR: "sin decisión: error del modelo",
    REASON_TIMEOUT: "sin decisión: tiempo de inferencia agotado",
    REASON_IMAGE_INVALID: "sin decisión: imagen inválida",
    REASON_LABELS_INVALID: "sin decisión: etiquetas del modelo inválidas",
    REASON_MODEL_MISSING: "sin decisión: modelo ausente",
    REASON_WASTE_DETECTED: "residuo detectado con confianza suficiente",
}


@dataclass(frozen=True)
class LocalInferenceResult:
    decision: str
    confidence: float
    latency_ms: float
    reason: str
    scores: Mapping[str, float] = field(default_factory=dict)
    model_sha256: str | None = None
    category: str | None = None  # clase ganadora (informativa si la confianza es baja)
    can_report_ok: bool = False  # el modelo tiene clase de "limpio" y por tanto puede dar OK

    @property
    def description(self) -> str:
        return REASON_DESCRIPTIONS.get(self.reason) or REASON_DESCRIPTIONS.get(
            self.reason.split(":", 1)[0], self.reason)

    def to_dict(self) -> dict:
        return {
            "decision": self.decision,
            "confidence": self.confidence,
            "latency_ms": self.latency_ms,
            "reason": self.reason,
            "description": self.description,
            "scores": dict(self.scores),
            "model_sha256": self.model_sha256,
            "category": self.category,
            "can_report_ok": self.can_report_ok,
        }


def failure_result(reason: str, latency_ms: float = 0.0, model_sha256: str | None = None,
                   scores: Mapping[str, float] | None = None) -> LocalInferenceResult:
    """INCIDENCIA sin decisión fiable (confianza 0)."""
    return LocalInferenceResult(DECISION_INCIDENCIA, 0.0, latency_ms, reason, dict(scores or {}), model_sha256)


def _decide(scores: Mapping[str, float], min_confidence: float, latency_ms: float,
            sha: str | None) -> LocalInferenceResult:
    by_label: dict[str, float] = {}
    for label, value in scores.items():
        by_label[str(label).strip().lower()] = float(value)
    names = set(by_label)
    legacy = names == LEGACY_LABELS
    valid = legacy or (len(names) >= 2 and names <= set(WASTE_CLASSES))
    if not valid or len(by_label) != len(scores):
        return failure_result(REASON_LABELS_INVALID, latency_ms, sha)
    if not all(math.isfinite(v) for v in by_label.values()):
        return failure_result(REASON_MODEL_ERROR, latency_ms, sha)
    label = max(by_label, key=lambda name: by_label[name])
    confidence = by_label[label]
    can_report_ok = legacy or CLEAN_CLASS in names
    category = None if legacy else label

    def build(decision: str, reason: str) -> LocalInferenceResult:
        return LocalInferenceResult(decision, confidence, latency_ms, reason, by_label, sha,
                                    category, can_report_ok)

    if confidence < min_confidence:
        return build(DECISION_INCIDENCIA, REASON_LOW_CONFIDENCE)
    if label in ("ok", CLEAN_CLASS):
        return build(DECISION_OK, REASON_CLASSIFIED)
    if legacy:
        return build(DECISION_INCIDENCIA, REASON_CLASSIFIED)
    return build(DECISION_INCIDENCIA, REASON_WASTE_DETECTED)


def run_local_inference(
    classifier: ImageClassifier,
    image_path: str | Path,
    *,
    min_confidence: float,
    timeout_s: float,
    clock: Callable[[], float] = time.perf_counter,
    image_validator: Callable[..., object] = validate_camera_image,
) -> LocalInferenceResult:
    """Clasifica una foto y devuelve la decisión. No lanza por fallos de imagen o modelo.

    Los parámetros inválidos (``min_confidence`` fuera de (0, 1] o ``timeout_s``
    no positivo) son un error de programación y lanzan ValueError. La latencia
    cubre preprocesado + inferencia (no la validación de la imagen). Si vence el
    tiempo, el hilo de inferencia queda en segundo plano (demonio) y se ignora
    su resultado.
    """
    if not (isinstance(min_confidence, (int, float)) and 0 < min_confidence <= 1):
        raise ValueError("min_confidence debe estar en (0, 1]")
    if not (isinstance(timeout_s, (int, float)) and math.isfinite(timeout_s) and timeout_s > 0):
        raise ValueError("timeout_s debe ser un número mayor que 0")
    sha = getattr(classifier, "model_sha256", None)
    if not image_validator(image_path).ok:
        return failure_result(REASON_IMAGE_INVALID, 0.0, sha)

    outcome: dict[str, object] = {}

    def work() -> None:
        try:
            outcome["scores"] = classifier.classify(image_path)
        except BaseException as error:  # el hilo nunca debe propagar
            outcome["error"] = error

    start = clock()
    worker = threading.Thread(target=work, name="inferencia-local", daemon=True)
    worker.start()
    worker.join(timeout_s)
    latency_ms = (clock() - start) * 1000.0
    if worker.is_alive():
        return failure_result(REASON_TIMEOUT, latency_ms, sha)
    error = outcome.get("error")
    if error is not None:
        reason = REASON_LABELS_INVALID if isinstance(error, ModelLabelsError) else REASON_MODEL_ERROR
        return failure_result(reason, latency_ms, sha)
    scores = outcome.get("scores")
    if not isinstance(scores, Mapping) or not scores:
        return failure_result(REASON_MODEL_ERROR, latency_ms, sha)
    try:
        return _decide(scores, float(min_confidence), latency_ms, sha)
    except (TypeError, ValueError):
        return failure_result(REASON_MODEL_ERROR, latency_ms, sha)


# --- Carga con caché desde un directorio de modelo --------------------------
_cache_lock = threading.Lock()
_cache: dict[tuple[str, int, int], ImageClassifier] = {}


def clear_classifier_cache() -> None:
    with _cache_lock:
        _cache.clear()


def load_classifier(
    model_dir: str | Path,
    *,
    classifier_factory: Callable[[Path, Path], ImageClassifier] | None = None,
) -> ImageClassifier:
    """Carga (y cachea) el clasificador de ``model_dir``/model.tflite + labels.txt."""
    directory = Path(model_dir)
    model = directory / MODEL_FILENAME
    labels = directory / LABELS_FILENAME
    if not model.is_file() or not labels.is_file():
        raise ModelUnavailableError(f"faltan {MODEL_FILENAME} o {LABELS_FILENAME} en {directory}")
    stat = model.stat()
    key = (str(model.resolve()), stat.st_mtime_ns, stat.st_size)
    with _cache_lock:
        cached = _cache.get(key)
        if cached is None:
            factory = classifier_factory or (lambda m, l: TfliteImageClassifier(m, l))
            cached = factory(model, labels)
            _cache.clear()  # una sola entrada: evita acumular intérpretes
            _cache[key] = cached
        return cached


_logged_model_errors: set[str] = set()


def _model_error_reason(error: BaseException) -> str:
    """``MODEL_ERROR:<Tipo>: <mensaje ≤80>``; el detalle se registra una sola vez por causa."""
    detail = f"{type(error).__name__}: {' '.join(str(error).split())[:80]}".rstrip(": ")
    with _cache_lock:
        first = detail not in _logged_model_errors
        _logged_model_errors.add(detail)
    if first:
        logging.getLogger(__name__).warning("modelo local no utilizable: %s", detail)
    return f"{REASON_MODEL_ERROR}:{detail}"


def classify_photo(
    model_dir: str | Path,
    image_path: str | Path,
    *,
    min_confidence: float = 0.7,
    timeout_s: float = 5.0,
    classifier_factory: Callable[[Path, Path], ImageClassifier] | None = None,
) -> LocalInferenceResult:
    """Punto de entrada para la misión: foto -> LocalInferenceResult. No lanza."""
    try:
        classifier = load_classifier(model_dir, classifier_factory=classifier_factory)
    except ModelLabelsError:
        return failure_result(REASON_LABELS_INVALID)
    except ModelDependencyError as error:
        return failure_result(_model_error_reason(error))
    except ModelUnavailableError:
        return failure_result(REASON_MODEL_MISSING)
    except Exception as error:
        return failure_result(_model_error_reason(error))
    return run_local_inference(classifier, image_path, min_confidence=min_confidence, timeout_s=timeout_s)
