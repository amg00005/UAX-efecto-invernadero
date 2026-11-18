"""Funciones puras (sin TensorFlow) para dividir el dataset por grupo y calcular métricas.

Grupo de una foto propia: ``<clase>_<grupo>_<AAAAMMDDTHHMMSS>_<n>.jpg`` (el
nombre de la clase puede llevar guiones bajos, así que se quita el prefijo
``<clase>_`` conocido). Cada ``realwaste_*`` es su propio grupo: RealWaste no da
IDs de objeto, así que sus fotos de un mismo objeto podrían caer en train y test.
"""

from __future__ import annotations

import random
from pathlib import Path
from typing import Mapping, Sequence

REALWASTE_PREFIX = "realwaste_"
SPLIT_NAMES = ("train", "val", "test")


def group_of(class_name: str, file_name: str) -> str:
    """Grupo de una foto: ID de objeto/escena, o el propio archivo si es de RealWaste."""
    stem = Path(file_name).stem
    if stem.startswith(REALWASTE_PREFIX):
        return stem
    prefix = f"{class_name}_"
    rest = stem[len(prefix):] if stem.startswith(prefix) else stem
    group = rest.split("_", 1)[0]
    return f"{class_name}:{group}" if group else stem


def split_by_group(files: Mapping[str, Sequence[Path]], classes: Sequence[str], seed: int,
                   val: float, test: float) -> dict[str, list[tuple[Path, int]]]:
    """División estratificada por clase y por grupo, reproducible por semilla.

    Devuelve {split: [(ruta, índice_clase)]}. Ningún grupo aparece en dos conjuntos.
    """
    rng = random.Random(seed)
    splits: dict[str, list[tuple[Path, int]]] = {name: [] for name in SPLIT_NAMES}
    for index, name in enumerate(classes):
        groups: dict[str, list[Path]] = {}
        for path in files.get(name, ()):
            groups.setdefault(group_of(name, Path(path).name), []).append(Path(path))
        keys = sorted(groups)
        rng.shuffle(keys)
        targets = {"test": test * len(files.get(name, ())), "val": val * len(files.get(name, ()))}
        counts = {"test": 0, "val": 0}
        for position, key in enumerate(keys):
            # el primer grupo va siempre a train: ninguna clase se queda sin entrenamiento
            destination = "train" if position == 0 else _pick_split(counts, targets)
            counts[destination] = counts.get(destination, 0) + len(groups[key])
            splits[destination] += [(p, index) for p in sorted(groups[key])]
    for items in splits.values():
        rng.shuffle(items)
    return splits


def _pick_split(counts: Mapping[str, int], targets: Mapping[str, float]) -> str:
    """Asigna el siguiente grupo al conjunto más lejos de su objetivo (test, val, resto train)."""
    for name in ("test", "val"):
        if counts[name] < targets[name]:
            return name
    return "train"


def count_by_class(items: Sequence[tuple[Path, int]], classes: Sequence[str]) -> dict[str, int]:
    counts = {name: 0 for name in classes}
    for _, index in items:
        counts[classes[index]] += 1
    return counts


def class_weights(train_counts: Mapping[str, int], classes: Sequence[str]) -> dict[int, float]:
    """Pesos inversamente proporcionales a la frecuencia (media 1 sobre las clases con datos)."""
    present = [name for name in classes if train_counts.get(name, 0) > 0]
    total = sum(train_counts[name] for name in present)
    return {i: total / (len(present) * train_counts[name])
            for i, name in enumerate(classes) if name in present}


def confusion_matrix(truth: Sequence[int], predicted: Sequence[int], size: int) -> list[list[int]]:
    matrix = [[0] * size for _ in range(size)]
    for real, guess in zip(truth, predicted):
        matrix[real][guess] += 1
    return matrix


def metrics_from_matrix(matrix: Sequence[Sequence[int]], classes: Sequence[str]) -> dict:
    """Exactitud, precisión/recall/F1 por clase y F1 macro (clases con soporte en test)."""
    total = sum(sum(row) for row in matrix)
    accuracy = sum(matrix[i][i] for i in range(len(classes))) / total if total else 0.0
    per_class = {}
    f1_values = []
    for i, name in enumerate(classes):
        tp = matrix[i][i]
        fp = sum(row[i] for row in matrix) - tp
        fn = sum(matrix[i]) - tp
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        per_class[name] = {"precision": precision, "recall": recall, "f1": f1, "soporte": sum(matrix[i])}
        if sum(matrix[i]):
            f1_values.append(f1)
    return {"exactitud": accuracy, "por_clase": per_class,
            "f1_macro": sum(f1_values) / len(f1_values) if f1_values else 0.0}


def residue_recall(matrix: Sequence[Sequence[int]], classes: Sequence[str],
                   clean_class: str = "sin_residuo") -> float | None:
    """Recall de "hay residuo" (cualquier material) frente a sin_residuo; None si no hay clase limpia.

    Un residuo cuenta como detectado si el modelo predice cualquier clase distinta de sin_residuo.
    """
    if clean_class not in classes:
        return None
    clean = list(classes).index(clean_class)
    real = sum(sum(row) for i, row in enumerate(matrix) if i != clean)
    if not real:
        return None
    caught = sum(v for i, row in enumerate(matrix) if i != clean for j, v in enumerate(row) if j != clean)
    return caught / real
