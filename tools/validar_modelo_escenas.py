"""Valida la decisión local OK/INCIDENCIA contra una referencia humana (sin red).

Lee un CSV (id,archivo,etiqueta_humana,objeto,iluminacion,distancia_cm,autor_alias
y, opcional, opinion_api) y una carpeta de imágenes, y pasa cada imagen por la MISMA
ruta de decisión que la misión: ``station_inspection.inspect_station`` con
``local_inference.classify_photo`` (umbral de confianza y de oscuridad incluidos).
Con ``photos=1``: una foto por escena, sin pausas.

Salida (``--salida``): ``informe.md``, ``por_imagen.csv`` y ``resumen.json``.
INCIDENCIA es la clase positiva. Los FALLOS (decisiones erróneas y fallos técnicos)
se listan siempre. ``opinion_api`` es un indicio: se informa aparte como discrepancia
y no entra en ninguna métrica. No mueve el robot ni usa Internet.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Sequence

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from robotica.station_inspection import DECISION_INCIDENCIA, DECISION_OK, inspect_station  # noqa: E402

REQUIRED_COLUMNS = ("id", "archivo", "etiqueta_humana", "objeto", "iluminacion", "distancia_cm", "autor_alias")
LABELS = (DECISION_OK, DECISION_INCIDENCIA)
TECHNICAL_FAILURES = frozenset({"MODEL_ERROR", "IMAGEN_OSCURA", "INSUFFICIENT_PHOTOS", "CAPTURE_FAILED",
                                "INSPECTION_ERROR", "INVALID_CONFIG", "TIMEOUT", "IMAGE_INVALID"})
DEFAULT_MODEL_DIR = ROOT / "models"
DEFAULT_OUTPUT_DIR = ROOT / "datos" / "validacion_modelo"
DEFAULT_MIN_CONFIDENCE = 0.7
DEFAULT_DARK_THRESHOLD = 35.0
DEFAULT_TIMEOUT_S = 5.0


@dataclass(frozen=True)
class Reference:
    id: str
    archivo: str
    etiqueta_humana: str
    objeto: str
    iluminacion: str
    distancia_cm: str
    autor_alias: str
    opinion_api: str = ""


@dataclass(frozen=True)
class ImageResult:
    ref: Reference
    evaluated: bool
    decision: str = ""
    confidence: float = 0.0
    clase: str = ""
    reason: str = ""
    latency_ms: float = 0.0

    @property
    def acierto(self) -> bool:
        return self.evaluated and self.decision == self.ref.etiqueta_humana

    @property
    def technical_failure(self) -> bool:
        return self.evaluated and self.reason.split(":", 1)[0] in TECHNICAL_FAILURES


def read_reference(path: Path) -> list[Reference]:
    """Lee y valida el CSV de referencia humana; ValueError con mensaje claro si no es válido."""
    with Path(path).open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        missing = [c for c in REQUIRED_COLUMNS if c not in (reader.fieldnames or [])]
        if missing:
            raise ValueError(f"faltan columnas en el CSV: {', '.join(missing)}")
        refs: list[Reference] = []
        seen: set[str] = set()
        for number, row in enumerate(reader, start=2):
            label = (row["etiqueta_humana"] or "").strip().upper()
            name = (row["archivo"] or "").strip()
            ident = (row["id"] or "").strip()
            if label not in LABELS:
                raise ValueError(f"línea {number}: etiqueta_humana debe ser OK o INCIDENCIA, no {label!r}")
            if not name or Path(name).name != name or name in (".", ".."):
                raise ValueError(f"línea {number}: archivo debe ser un nombre sin carpetas ({name!r})")
            if not ident or ident in seen:
                raise ValueError(f"línea {number}: id vacío o repetido ({ident!r})")
            seen.add(ident)
            api = (row.get("opinion_api") or "").strip().upper()
            if api and api not in LABELS:
                raise ValueError(f"línea {number}: opinion_api debe estar vacía, OK o INCIDENCIA")
            refs.append(Reference(ident, name, label, *(((row[c] or "").strip()) for c in REQUIRED_COLUMNS[3:]), api))
    if not refs:
        raise ValueError("el CSV no tiene filas")
    return refs


def default_classifier(model_dir: Path, *, min_confidence: float, dark_threshold: float,
                       timeout_s: float) -> Callable[[Path], object]:
    """Mismo clasificador que la misión (``classify_photo``), cargado de ``model_dir``."""
    from robotica.local_inference import classify_photo

    return lambda photo: classify_photo(model_dir, photo, min_confidence=min_confidence,
                                        timeout_s=timeout_s, dark_threshold=dark_threshold)


def evaluate(refs: Sequence[Reference], images_dir: Path, classify: Callable[[Path], object], *,
             min_confidence: float = DEFAULT_MIN_CONFIDENCE) -> list[ImageResult]:
    """Decisión local de cada imagen con ``inspect_station``; las imágenes ausentes no se evalúan."""
    results: list[ImageResult] = []
    for ref in refs:
        photo = Path(images_dir) / ref.archivo
        if not photo.is_file():
            results.append(ImageResult(ref, False, reason="FILE_MISSING"))
            continue
        inspection = inspect_station(capture=lambda photo=photo: photo, classify=classify, photos=1,
                                     pause_s=0.0, wait=lambda _s: None, min_confidence=min_confidence,
                                     station_id=ref.id)
        vote = inspection.votes[0] if inspection.votes else None
        results.append(ImageResult(ref, True, inspection.decision, float(inspection.confidence),
                                   (vote.category if vote and vote.category else inspection.category) or "",
                                   inspection.reason, float(inspection.latency_ms)))
    return results


def _ratio(num: float, den: float) -> float | None:
    return num / den if den else None


def _percentile(values: Sequence[float], fraction: float) -> float:
    ordered = sorted(values)
    return ordered[max(1, math.ceil(fraction * len(ordered))) - 1]


def summarize(results: Sequence[ImageResult]) -> dict:
    done = [r for r in results if r.evaluated]
    pos, neg = DECISION_INCIDENCIA, DECISION_OK

    def count(human: str, decision: str) -> int:
        return sum(r.ref.etiqueta_humana == human and r.decision == decision for r in done)

    m = {"tp": count(pos, pos), "fn": count(pos, neg), "fp": count(neg, pos), "tn": count(neg, neg)}
    precision = _ratio(m["tp"], m["tp"] + m["fp"])
    recall = _ratio(m["tp"], m["tp"] + m["fn"])
    f1 = _ratio(2 * precision * recall, precision + recall) if precision is not None and recall is not None else None
    clean = m["fp"] + m["tn"]
    lat = [r.latency_ms for r in done if not r.technical_failure]
    with_api = [r for r in results if r.ref.opinion_api]
    return {
        "imagenes": len(results), "evaluadas": len(done), "no_evaluadas": len(results) - len(done),
        "matriz": m, "precision": precision, "recall": recall, "f1": f1,
        "exactitud": _ratio(m["tp"] + m["tn"], len(done)),
        "falsos_ok": m["fn"],
        "tasa_falso_incidencia_suelo_limpio": _ratio(m["fp"], clean) if clean else 0.0,
        "suelo_limpio_total": clean,
        "fallos_tecnicos": sum(r.technical_failure for r in done),
        "latencia_ms": {"p50": _percentile(lat, .5), "p95": _percentile(lat, .95), "n": len(lat)} if lat else None,
        "discrepancias_api": {
            "con_opinion": len(with_api),
            "distinta_de_local": sum(r.evaluated and r.ref.opinion_api != r.decision for r in with_api),
            "distinta_de_humana": sum(r.ref.opinion_api != r.ref.etiqueta_humana for r in with_api),
        },
    }


def _pct(value: float | None) -> str:
    return "n/d" if value is None else f"{100 * value:.1f} %"


def markdown_report(summary: dict, results: Sequence[ImageResult]) -> str:
    m, lat, api = summary["matriz"], summary["latencia_ms"], summary["discrepancias_api"]
    lines = [
        "# Validación del modelo local con escenas propias", "",
        f"Imágenes: {summary['imagenes']} (evaluadas {summary['evaluadas']}, no evaluadas {summary['no_evaluadas']}). "
        "Verdad = referencia humana; INCIDENCIA es la clase positiva.", "",
        "| Real \\ Decisión local | OK | INCIDENCIA |", "| --- | --- | --- |",
        f"| OK (humano) | {m['tn']} | {m['fp']} |", f"| INCIDENCIA (humano) | {m['fn']} | {m['tp']} |", "",
        "| Métrica | Valor |", "| --- | --- |",
        f"| Precisión INCIDENCIA | {_pct(summary['precision'])} |",
        f"| Recall INCIDENCIA | {_pct(summary['recall'])} |",
        f"| F1 INCIDENCIA | {_pct(summary['f1'])} |",
        f"| Exactitud | {_pct(summary['exactitud'])} |",
        f"| Falsos OK (había residuo y se dijo OK) | {summary['falsos_ok']} |",
        f"| Falsos INCIDENCIA en suelo limpio | {m['fp']} de {summary['suelo_limpio_total']} "
        f"({_pct(summary['tasa_falso_incidencia_suelo_limpio'])}) |",
        f"| Fallos técnicos (modelo, oscuridad, ...) | {summary['fallos_tecnicos']} |",
        "| Latencia p50 / p95 | " + (f"{lat['p50']:.1f} / {lat['p95']:.1f} ms (n={lat['n']}) |" if lat else "n/d |"), "",
        "## FALLOS (se conservan, no se ocultan)", ""]
    failures = [r for r in results if r.evaluated and (not r.acierto or r.technical_failure)]
    if failures:
        lines += ["| id | archivo | humano | decisión | clase | confianza | motivo |", "| --- | --- | --- | --- | --- | --- | --- |"]
        lines += [f"| {r.ref.id} | `{r.ref.archivo}` | {r.ref.etiqueta_humana} | {r.decision} | {r.clase or '-'} | "
                  f"{r.confidence:.3f} | {r.reason} |" for r in failures]
    else:
        lines.append("Ninguno en este conjunto.")
    missing = [r for r in results if not r.evaluated]
    if missing:
        lines += ["", "## No evaluadas (imagen ausente)", ""] + [f"- `{r.ref.archivo}` (id {r.ref.id})" for r in missing]
    lines += ["", "## Discrepancias con la API (indicio, no verdad)", ""]
    if api["con_opinion"]:
        lines += [f"{api['con_opinion']} imágenes con opinión de la API: {api['distinta_de_local']} difieren de la "
                  f"decisión local y {api['distinta_de_humana']} de la referencia humana. Son indicios para revisar; "
                  "no se usan como etiqueta ni modifican las métricas ni la decisión local."]
    else:
        lines.append("Sin columna opinion_api rellena.")
    return "\n".join(lines) + "\n"


def write_outputs(out_dir: Path, summary: dict, results: Sequence[ImageResult], report: str) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path, json_path, md_path = (out_dir / n for n in ("por_imagen.csv", "resumen.json", "informe.md"))
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["id", "archivo", "etiqueta_humana", "objeto", "iluminacion", "distancia_cm", "autor_alias",
                         "decision", "confianza", "clase", "motivo", "latencia_ms", "acierto", "fallo_tecnico",
                         "opinion_api", "discrepancia_api"])
        for r in results:
            api = r.ref.opinion_api
            writer.writerow([r.ref.id, r.ref.archivo, r.ref.etiqueta_humana, r.ref.objeto, r.ref.iluminacion,
                             r.ref.distancia_cm, r.ref.autor_alias, r.decision or "NO_EVALUADA",
                             f"{r.confidence:.4f}", r.clase, r.reason, f"{r.latency_ms:.1f}",
                             "SI" if r.acierto else "NO", "SI" if r.technical_failure else "NO", api,
                             ("SI" if api != r.decision else "NO") if api and r.evaluated else ""])
    json_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    md_path.write_text(report, encoding="utf-8")
    return [md_path, csv_path, json_path]


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Valida la decisión local contra una referencia humana (sin red).")
    p.add_argument("--referencia", type=Path, required=True, help="CSV de referencia humana")
    p.add_argument("--imagenes", type=Path, required=True, help="carpeta con las imágenes del CSV")
    p.add_argument("--modelo-dir", type=Path, default=DEFAULT_MODEL_DIR)
    p.add_argument("--salida", type=Path, default=DEFAULT_OUTPUT_DIR)
    p.add_argument("--confianza-minima", type=float, default=DEFAULT_MIN_CONFIDENCE)
    p.add_argument("--umbral-oscuridad", type=float, default=DEFAULT_DARK_THRESHOLD)
    p.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT_S)
    return p


def main(argv: Sequence[str] | None = None, *, classify: Callable[[Path], object] | None = None,
         out: Callable[[str], None] = print) -> int:
    args = _build_parser().parse_args(argv)
    if not 0 < args.confianza_minima <= 1 or args.timeout <= 0 or args.umbral_oscuridad < 0:
        out("Error: confianza en (0, 1], timeout > 0 y umbral de oscuridad >= 0")
        return 2
    try:
        refs = read_reference(args.referencia)
    except (OSError, ValueError, csv.Error) as error:
        out(f"Error: {error}")
        return 2
    if not args.imagenes.is_dir():
        out(f"Error: no existe la carpeta de imágenes {args.imagenes}")
        return 2
    classifier = classify or default_classifier(args.modelo_dir, min_confidence=args.confianza_minima,
                                                dark_threshold=args.umbral_oscuridad, timeout_s=args.timeout)
    results = evaluate(refs, args.imagenes, classifier, min_confidence=args.confianza_minima)
    summary = summarize(results)
    report = markdown_report(summary, results)
    paths = write_outputs(args.salida, summary, results, report)
    out(report)
    out("Archivos: " + ", ".join(str(p) for p in paths))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
