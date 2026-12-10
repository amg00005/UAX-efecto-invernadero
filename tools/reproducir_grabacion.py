"""Reproduce decisiones grabadas contra un Explorer inyectado; no usa hardware."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from robotica.grabador_sesion import read_records


def replay(records: list[dict], explorer: object) -> dict:
    differences = []
    for index, record in enumerate(records):
        inputs, expected = record.get("inputs"), record.get("command")
        if not isinstance(inputs, dict) or not isinstance(expected, dict): continue
        actual = explorer.step(inputs)
        if actual != expected: differences.append({"cycle": index, "expected": expected, "actual": actual})
    return {"cycles": len(records), "differences": len(differences), "details": differences[:50]}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__); parser.add_argument("--sesion", type=Path, required=True)
    parser.parse_args(); print("El reproductor requiere un Explorer adaptado: usa replay() desde una prueba.")
    return 0


if __name__ == "__main__": raise SystemExit(main())
