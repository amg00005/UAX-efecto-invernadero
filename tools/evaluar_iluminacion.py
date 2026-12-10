"""Evalúa cambios sintéticos de luz sin acceder a cámara ni motores."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from robotica.camera_grabber import Frame
from robotica.vision_obstacle import VisionFreeSpace


def _variant(frame: Frame, shift: int) -> Frame:
    data = bytes(max(0, min(255, value + shift)) for value in frame.rgb)
    return Frame(frame.width, frame.height, data, frame.captured_at)


def evaluate(reference: Frame, samples: list[Frame]) -> dict:
    vision = VisionFreeSpace(); vision.calibrate(reference)
    variants = {"brillo_menos": _variant(reference, -50), "brillo_mas": _variant(reference, 50)}
    outcome = {name: [vision.assess(sample).blocked for sample in samples] for name in variants}
    return {"samples": len(samples), "variants": outcome, "note": "Usar fotos reales de suelo y obstáculos para validar umbrales."}


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--salida", type=Path, required=True)
    args = parser.parse_args(); args.salida.write_text(json.dumps({"note": "requiere fotogramas RGB externos"}), encoding="utf-8")
    return 0


if __name__ == "__main__": raise SystemExit(main())
