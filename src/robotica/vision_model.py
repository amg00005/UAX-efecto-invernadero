"""Clasificador de imágenes MobileNetV2 (.tflite) para la IA local de H3.

Solo clasifica una foto: no usa la cámara, no toca la HAT y nunca ordena
movimiento. Las dependencias pesadas (``ai_edge_litert``, numpy, Pillow) se
importan de forma perezosa al cargar el modelo, de modo que este módulo se
puede importar (y probar con dobles) sin ellas.

Preprocesado compartido con ``tools/train_mobilenet.py`` (si cambia, hay que
reentrenar): RGB, redimensionado directo a 224x224 (bilineal) y normalización
de MobileNetV2 ``x / 127.5 - 1`` (rango [-1, 1]). Los modelos cuantizados
(uint8/int8) reciben ese mismo valor real cuantizado con los parámetros de
entrada del modelo.
"""

from __future__ import annotations

import hashlib
import math
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Mapping, Protocol

# --- Contrato de preprocesado (compartido con tools/train_mobilenet.py) ------
INPUT_SIZE = 224
NORMALIZATION_DESCRIPTION = "x / 127.5 - 1 sobre RGB 0-255 (preprocesado MobileNetV2, rango [-1, 1])"
NORMALIZATION_SCALE = 127.5
NORMALIZATION_OFFSET = -1.0
MODEL_FILENAME = "model.tflite"
LABELS_FILENAME = "labels.txt"
_HASH_CHUNK = 1024 * 1024


class ModelUnavailableError(RuntimeError):
    """El modelo no existe o no se pudo cargar."""


class ModelDependencyError(ModelUnavailableError):
    """Falta ai_edge_litert, numpy o Pillow."""


class ModelLabelsError(ValueError):
    """labels.txt no coincide con las clases del modelo."""


class ImageClassifier(Protocol):
    """Clasificador de imágenes: devuelve una puntuación por etiqueta."""

    def classify(self, image_path: str | Path) -> Mapping[str, float]: ...


@dataclass(frozen=True)
class InputSpec:
    """Forma y tipo de la entrada del modelo, tal como la declara el intérprete."""

    height: int
    width: int
    dtype: str  # "float32", "uint8" o "int8"
    scale: float = 0.0
    zero_point: int = 0


def model_fingerprint(path: str | Path) -> str:
    """SHA-256 (hex) del archivo del modelo, leído por bloques."""
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(_HASH_CHUNK), b""):
            digest.update(block)
    return digest.hexdigest()


def read_labels(path: str | Path) -> list[str]:
    """Lee labels.txt (una etiqueta por línea, sin vacías ni repetidas)."""
    try:
        text = Path(path).read_text(encoding="utf-8")
    except OSError as error:
        raise ModelUnavailableError(f"no se pudo leer {path}: {type(error).__name__}") from error
    labels = [line.strip() for line in text.splitlines() if line.strip()]
    if len(labels) < 2:
        raise ModelLabelsError("labels.txt debe tener al menos dos etiquetas")
    if len({label.lower() for label in labels}) != len(labels):
        raise ModelLabelsError("labels.txt tiene etiquetas repetidas")
    return labels


def quantize_value(real: float, scale: float, zero_point: int, dtype: str) -> int:
    """Cuantiza un valor real al entero del modelo, saturando al rango del tipo."""
    low, high = (0, 255) if dtype == "uint8" else (-128, 127)
    if scale <= 0:
        raise ValueError("la escala de cuantización de entrada debe ser > 0")
    return max(low, min(high, int(round(real / scale)) + zero_point))


def dequantize_value(raw: float, scale: float, zero_point: int) -> float:
    return scale * (float(raw) - zero_point)


def _dtype_name(dtype: object) -> str:
    for attribute in ("name", "__name__"):
        value = getattr(dtype, attribute, None)
        if isinstance(value, str):
            return value
    return str(dtype)


def _flatten(values: object) -> list[float]:
    if hasattr(values, "tolist"):
        values = values.tolist()
    if isinstance(values, (int, float)):
        return [float(values)]
    flat: list[float] = []
    for item in values:  # type: ignore[union-attr]
        flat.extend(_flatten(item))
    return flat


def _import_numpy():
    try:
        import numpy
    except ImportError as error:
        raise ModelDependencyError("falta numpy: instala el extra 'ia' (ver models/README.md)") from error
    return numpy


def default_image_loader(image_path: str | Path, spec: InputSpec):
    """Carga y preprocesa la imagen con Pillow + numpy; devuelve un tensor [1,H,W,3]."""
    numpy = _import_numpy()
    try:
        from PIL import Image
    except ImportError as error:
        raise ModelDependencyError("falta Pillow: instala el extra 'ia' (ver models/README.md)") from error
    with Image.open(image_path) as image:
        rgb = image.convert("RGB").resize((spec.width, spec.height), Image.BILINEAR)
        pixels = numpy.asarray(rgb, dtype=numpy.float32)
    real = pixels / NORMALIZATION_SCALE + NORMALIZATION_OFFSET
    if spec.dtype == "float32":
        return real[numpy.newaxis, ...].astype(numpy.float32)
    if spec.dtype not in ("uint8", "int8"):
        raise ModelUnavailableError(f"tipo de entrada no soportado: {spec.dtype}")
    if spec.scale <= 0:
        raise ModelUnavailableError("el modelo cuantizado no declara escala de entrada")
    low, high = (0, 255) if spec.dtype == "uint8" else (-128, 127)
    quantized = numpy.clip(numpy.rint(real / spec.scale) + spec.zero_point, low, high)
    return quantized[numpy.newaxis, ...].astype(spec.dtype)


def _default_interpreter_factory(model_path: str, num_threads: int):
    try:
        from ai_edge_litert.interpreter import Interpreter
    except ImportError as error:
        raise ModelDependencyError(
            "falta ai_edge_litert (pip install ai-edge-litert): usa el venv de UAX_PYTHON, ver models/README.md"
        ) from error
    return Interpreter(model_path=model_path, num_threads=num_threads)


class TfliteImageClassifier:
    """Clasificador .tflite. ``classify`` es seguro entre hilos (usa un cerrojo)."""

    def __init__(
        self,
        model_path: str | Path,
        labels_path: str | Path,
        *,
        num_threads: int = 2,
        interpreter_factory: Callable[[str, int], object] | None = None,
        image_loader: Callable[[str | Path, InputSpec], object] | None = None,
    ) -> None:
        if isinstance(num_threads, bool) or not isinstance(num_threads, int) or num_threads < 1:
            raise ValueError("num_threads debe ser un entero >= 1")
        self.model_path = Path(model_path)
        self.labels_path = Path(labels_path)
        if not self.model_path.is_file():
            raise ModelUnavailableError(f"no existe el modelo {self.model_path}")
        self.labels = read_labels(self.labels_path)
        self.model_sha256 = model_fingerprint(self.model_path)
        self._image_loader = image_loader or default_image_loader
        self._lock = threading.Lock()
        factory = interpreter_factory or _default_interpreter_factory
        try:
            self._interpreter = factory(str(self.model_path), num_threads)
            self._interpreter.allocate_tensors()
            self._input = self._interpreter.get_input_details()[0]
            self._output = self._interpreter.get_output_details()[0]
        except ModelUnavailableError:
            raise
        except Exception as error:  # el intérprete real lanza ValueError/RuntimeError
            raise ModelUnavailableError(f"no se pudo cargar el modelo: {type(error).__name__}: {error}") from error
        self.input_spec = self._build_input_spec()
        classes = _flatten(list(self._output["shape"]))[-1]
        if int(classes) != len(self.labels):
            raise ModelLabelsError(
                f"labels.txt tiene {len(self.labels)} etiquetas y el modelo {int(classes)} clases"
            )

    def _build_input_spec(self) -> InputSpec:
        shape = [int(v) for v in _flatten(list(self._input["shape"]))]
        if len(shape) != 4 or shape[3] != 3:
            raise ModelUnavailableError(f"entrada del modelo no soportada: {shape} (se espera [1,H,W,3])")
        dtype = _dtype_name(self._input["dtype"])
        if dtype not in ("float32", "uint8", "int8"):
            raise ModelUnavailableError(f"tipo de entrada no soportado: {dtype}")
        scale, zero_point = self._input.get("quantization", (0.0, 0))
        return InputSpec(shape[1], shape[2], dtype, float(scale), int(zero_point))

    def classify(self, image_path: str | Path) -> dict[str, float]:
        with self._lock:
            tensor = self._image_loader(image_path, self.input_spec)
            self._interpreter.set_tensor(self._input["index"], tensor)
            self._interpreter.invoke()
            raw = _flatten(self._interpreter.get_tensor(self._output["index"]))
        if len(raw) != len(self.labels):
            raise ModelLabelsError(f"el modelo devolvió {len(raw)} valores y hay {len(self.labels)} etiquetas")
        if _dtype_name(self._output["dtype"]) in ("uint8", "int8"):
            scale, zero_point = self._output.get("quantization", (0.0, 0))
            if not scale:
                raise ModelUnavailableError("el modelo cuantizado no declara escala de salida")
            raw = [dequantize_value(v, float(scale), int(zero_point)) for v in raw]
        if not all(math.isfinite(v) for v in raw):
            raise ValueError("el modelo devolvió valores no finitos")
        return dict(zip(self.labels, raw))
