"""Entrena el clasificador OK / INCIDENCIA (MobileNetV2) y exporta .tflite.

SE EJECUTA EN EL PORTÁTIL (TensorFlow >= 2.16 / Keras 3), no en la Raspberry.

    python tools/train_mobilenet.py --dataset dataset --salida models_out

Dataset: carpetas ``dataset/ok/`` y ``dataset/incidencia/`` con JPEG/PNG. No
incluyas personas. Genera en --salida: model.tflite (float32), opcionalmente
model_int8.tflite (--int8), labels.txt y metadata.json (con SHA-256). Copia a
la Pi el que vayas a usar renombrado como model.tflite, junto a labels.txt.

Preprocesado idéntico al de la Pi (robotica.vision_model): RGB, 224x224,
x / 127.5 - 1. El modelo exportado NO lleva el preprocesado dentro: la Pi lo
aplica. Si cambias estas constantes, cambia también vision_model.py.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from robotica.vision_model import (  # noqa: E402  (constantes compartidas con la Pi)
    INPUT_SIZE,
    NORMALIZATION_DESCRIPTION,
    NORMALIZATION_OFFSET,
    NORMALIZATION_SCALE,
)

CLASSES = ("ok", "incidencia")  # el orden fija el índice de salida y labels.txt
IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png"}
MIN_PER_CLASS = 10
REPRESENTATIVE_SAMPLES = 200


def list_images(dataset: Path) -> dict[str, list[Path]]:
    found = {}
    for name in CLASSES:
        folder = dataset / name
        if not folder.is_dir():
            raise SystemExit(f"Falta la carpeta {folder}")
        files = sorted(p for p in folder.iterdir() if p.suffix.lower() in IMAGE_SUFFIXES)
        if len(files) < MIN_PER_CLASS:
            raise SystemExit(f"La clase {name} tiene {len(files)} imágenes; mínimo {MIN_PER_CLASS}")
        found[name] = files
    return found


def split_dataset(files: dict[str, list[Path]], seed: int, val: float, test: float):
    """División estratificada y reproducible por semilla: {split: [(ruta, índice_clase)]}."""
    rng = random.Random(seed)
    splits = {"train": [], "val": [], "test": []}
    for index, name in enumerate(CLASSES):
        items = list(files[name])
        rng.shuffle(items)
        n_test = max(1, round(len(items) * test))
        n_val = max(1, round(len(items) * val))
        splits["test"] += [(p, index) for p in items[:n_test]]
        splits["val"] += [(p, index) for p in items[n_test:n_test + n_val]]
        splits["train"] += [(p, index) for p in items[n_test + n_val:]]
    for items in splits.values():
        rng.shuffle(items)
    return splits


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dataset", type=Path, default=Path("dataset"))
    parser.add_argument("--salida", type=Path, default=Path("models_out"))
    parser.add_argument("--semilla", type=int, default=42)
    parser.add_argument("--epocas", type=int, default=12)
    parser.add_argument("--epocas-afinado", type=int, default=0,
                        help="si > 0, descongela la parte final de la base y afina con lr=1e-5")
    parser.add_argument("--lote", type=int, default=16)
    parser.add_argument("--val", type=float, default=0.15)
    parser.add_argument("--test", type=float, default=0.15)
    parser.add_argument("--int8", action="store_true", help="exporta además model_int8.tflite (cuantizado)")
    args = parser.parse_args()
    if not 0 < args.val + args.test < 0.6:
        raise SystemExit("val + test debe estar entre 0 y 0.6")

    import numpy as np
    import tensorflow as tf
    from tensorflow import keras

    random.seed(args.semilla)
    np.random.seed(args.semilla)
    tf.random.set_seed(args.semilla)

    files = list_images(args.dataset)
    splits = split_dataset(files, args.semilla, args.val, args.test)
    print("AVISO: la división es por foto. Si varias fotos son de la MISMA planta/toma, quedarán en train y "
          "test a la vez y las métricas serán demasiado optimistas. Usa plantas/escenas distintas por conjunto.")
    print({k: len(v) for k, v in splits.items()})

    def load(path, label):
        image = tf.io.decode_image(tf.io.read_file(path), channels=3, expand_animations=False)
        image = tf.image.resize(image, (INPUT_SIZE, INPUT_SIZE), method="bilinear")
        return tf.cast(image, tf.float32), label

    def normalize(image, label):
        return image / NORMALIZATION_SCALE + NORMALIZATION_OFFSET, label

    augment = keras.Sequential([
        keras.layers.RandomFlip("horizontal"),
        keras.layers.RandomRotation(0.08),
        keras.layers.RandomBrightness(0.2, value_range=(0, 255)),
        keras.layers.RandomContrast(0.2),
    ])

    def make_ds(items, training):
        paths = [str(p) for p, _ in items]
        labels = [i for _, i in items]
        ds = tf.data.Dataset.from_tensor_slices((paths, labels))
        if training:
            ds = ds.shuffle(len(items), seed=args.semilla)
        ds = ds.map(load, num_parallel_calls=tf.data.AUTOTUNE)
        if training:
            ds = ds.map(lambda x, y: (tf.clip_by_value(augment(x, training=True), 0.0, 255.0), y))
        return ds.map(normalize).batch(args.lote).prefetch(tf.data.AUTOTUNE)

    train_ds, val_ds, test_ds = (make_ds(splits[k], k == "train") for k in ("train", "val", "test"))

    base = keras.applications.MobileNetV2(
        input_shape=(INPUT_SIZE, INPUT_SIZE, 3), include_top=False, weights="imagenet")
    base.trainable = False
    inputs = keras.Input((INPUT_SIZE, INPUT_SIZE, 3), dtype="float32")
    x = base(inputs, training=False)
    x = keras.layers.GlobalAveragePooling2D()(x)
    x = keras.layers.Dropout(0.2)(x)
    outputs = keras.layers.Dense(len(CLASSES), activation="softmax")(x)
    model = keras.Model(inputs, outputs)

    def compile_model(lr):
        model.compile(optimizer=keras.optimizers.Adam(lr), loss="sparse_categorical_crossentropy",
                      metrics=["accuracy"])

    compile_model(1e-3)
    model.fit(train_ds, validation_data=val_ds, epochs=args.epocas)
    if args.epocas_afinado > 0:
        base.trainable = True
        for layer in base.layers[:-30]:
            layer.trainable = False
        compile_model(1e-5)
        model.fit(train_ds, validation_data=val_ds, epochs=args.epocas_afinado)

    truth, predicted = [], []
    for images, labels in test_ds:
        truth += labels.numpy().tolist()
        predicted += np.argmax(model.predict(images, verbose=0), axis=1).tolist()
    matrix = [[0] * len(CLASSES) for _ in CLASSES]
    for t, p in zip(truth, predicted):
        matrix[t][p] += 1
    accuracy = sum(matrix[i][i] for i in range(len(CLASSES))) / max(1, len(truth))
    per_class = {}
    for i, name in enumerate(CLASSES):
        tp = matrix[i][i]
        fp = sum(matrix[r][i] for r in range(len(CLASSES))) - tp
        fn = sum(matrix[i]) - tp
        per_class[name] = {"precision": tp / (tp + fp) if tp + fp else 0.0,
                           "recall": tp / (tp + fn) if tp + fn else 0.0}
    print(f"Test: exactitud {accuracy:.3f}; matriz (filas=real, columnas=predicho, orden {CLASSES}): {matrix}")

    args.salida.mkdir(parents=True, exist_ok=True)
    outputs_meta = {}

    converter = tf.lite.TFLiteConverter.from_keras_model(model)
    (args.salida / "model.tflite").write_bytes(converter.convert())
    outputs_meta["model.tflite"] = {"tipo": "float32"}

    if args.int8:
        train_paths = [str(p) for p, _ in splits["train"]][:REPRESENTATIVE_SAMPLES]

        def representative():
            for path in train_paths:
                image, _ = normalize(*load(path, 0))
                yield [tf.expand_dims(image, 0)]

        quant = tf.lite.TFLiteConverter.from_keras_model(model)
        quant.optimizations = [tf.lite.Optimize.DEFAULT]
        quant.representative_dataset = representative
        quant.target_spec.supported_ops = [tf.lite.OpsSet.TFLITE_BUILTINS_INT8]
        quant.inference_input_type = tf.uint8
        quant.inference_output_type = tf.uint8
        (args.salida / "model_int8.tflite").write_bytes(quant.convert())
        outputs_meta["model_int8.tflite"] = {"tipo": "uint8 cuantizado (entrada y salida)"}

    for name, info in outputs_meta.items():
        info["sha256"] = sha256_of(args.salida / name)
        info["bytes"] = (args.salida / name).stat().st_size
    (args.salida / "labels.txt").write_text("\n".join(CLASSES) + "\n", encoding="utf-8")
    metadata = {
        "fecha_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "tensorflow": tf.__version__,
        "keras": keras.__version__,
        "arquitectura": "MobileNetV2 ImageNet, base congelada + GAP + Dropout 0.2 + Dense softmax",
        "tamano_entrada": [INPUT_SIZE, INPUT_SIZE, 3],
        "normalizacion": NORMALIZATION_DESCRIPTION,
        "orden_color": "RGB",
        "redimensionado": "bilineal directo a 224x224",
        "clases": list(CLASSES),
        "semilla": args.semilla,
        "epocas": args.epocas,
        "epocas_afinado": args.epocas_afinado,
        "particion": {k: len(v) for k, v in splits.items()},
        "metricas_test": {"exactitud": accuracy, "por_clase": per_class},
        "matriz_confusion_test": {"filas_real_columnas_predicho": list(CLASSES), "valores": matrix},
        "archivos": outputs_meta,
        "aviso": "Las métricas del .tflite (sobre todo INT8) no se han reevaluado aquí; compruébalas en la Pi.",
    }
    (args.salida / "metadata.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
    for name, info in outputs_meta.items():
        print(f"{name}: SHA-256 {info['sha256']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
