"""Banco por lotes con adaptador inyectable para el futuro simulador de búsqueda."""

from __future__ import annotations

import argparse
import csv
import importlib
import json
from collections.abc import Callable, Iterable, Mapping
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

SIN_DATOS = "SIN_DATOS"


@dataclass(frozen=True)
class Scenario:
    name: str
    ultrasonic_fail_pct: float
    low_obstacles: bool
    u_corner: bool
    doubtful_waste: bool


Runner = Callable[[int, Scenario], Mapping[str, object]]


def run_batch(runner: Runner, *, seeds: Iterable[int], scenarios: Iterable[Scenario]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Ejecuta resultados inyectados y los resume sin controlar hardware."""
    rows = [_row(seed, scenario, runner(seed, scenario)) for scenario in scenarios for seed in seeds]
    return _summary(rows), rows


def _row(seed: int, scenario: Scenario, result: Mapping[str, object]) -> dict[str, Any]:
    return {"seed": seed, "scenario": scenario.name, "state": result.get("state", SIN_DATOS),
            "collision": bool(result.get("collisions", False)), "waste_found": _number(result.get("waste_found")),
            "false_waste": _number(result.get("false_waste")), "first_waste_s": _number(result.get("first_waste_s")),
            "coverage_pct": _number(result.get("coverage_pct")),
            "human_interventions": _number(result.get("human_interventions")), **asdict(scenario)}


def _number(value: object) -> float | int | str:
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) else SIN_DATOS


def _mean(rows: list[dict[str, Any]], key: str) -> float | str:
    values = [float(row[key]) for row in rows if isinstance(row[key], (int, float))]
    return round(sum(values) / len(values), 2) if values else SIN_DATOS


def _summary(rows: list[dict[str, Any]]) -> dict[str, Any]:
    if not rows:
        return {"executions": 0, "sin_atascado_pct": SIN_DATOS, "colisiones": SIN_DATOS,
                "basuras_encontradas": SIN_DATOS, "falsas_basuras": SIN_DATOS,
                "tiempo_primera_basura_s": SIN_DATOS, "cobertura_pct": SIN_DATOS,
                "intervenciones_humanas": SIN_DATOS}
    return {"executions": len(rows), "sin_atascado_pct": round(100 * sum(row["state"] != "ATASCADO" for row in rows) / len(rows), 2),
            "colisiones": sum(row["collision"] for row in rows), "basuras_encontradas": _mean(rows, "waste_found"),
            "falsas_basuras": _mean(rows, "false_waste"), "tiempo_primera_basura_s": _mean(rows, "first_waste_s"),
            "cobertura_pct": _mean(rows, "coverage_pct"), "intervenciones_humanas": _mean(rows, "human_interventions")}


def write_outputs(report: Mapping[str, Any], rows: list[Mapping[str, Any]], output: Path) -> tuple[Path, Path]:
    output.mkdir(parents=True, exist_ok=True)
    csv_path, md_path = output / "banco_busqueda.csv", output / "banco_busqueda.md"
    fields = tuple(rows[0]) if rows else ("seed", "scenario", "state")
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader(); writer.writerows(rows)
    lines = ["# Banco de búsqueda", "", "| Métrica | Resultado |", "|---|---|"]
    labels = {"sin_atascado_pct": "Sin ATASCADO (%)", "colisiones": "Colisiones", "basuras_encontradas": "Basuras encontradas",
              "falsas_basuras": "Falsas basuras", "tiempo_primera_basura_s": "Tiempo primera basura (s)",
              "cobertura_pct": "Cobertura (%)", "intervenciones_humanas": "Intervenciones humanas"}
    lines.extend(f"| {label} | {report[key]} |" for key, label in labels.items())
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return csv_path, md_path


def _runner_from_future_module() -> Runner | None:
    try:
        module = importlib.import_module("robotica.search_sim")
    except ImportError:
        return None
    runner = getattr(module, "run_batch_case", None)
    return runner if callable(runner) else None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Banco de simulación de búsqueda; no mueve el robot.")
    parser.add_argument("--n", type=int, default=10)
    parser.add_argument("--salida", type=Path, default=Path("datos/banco_busqueda"))
    args = parser.parse_args(argv)
    runner = _runner_from_future_module()
    if runner is None:
        print("BANCO_NO_DISPONIBLE: falta la interfaz pública robotica.search_sim.run_batch_case")
        return 2
    scenarios = (Scenario("base", 0.0, False, False, False), Scenario("estres", 20.0, True, True, True))
    report, rows = run_batch(runner, seeds=range(args.n), scenarios=scenarios)
    csv_path, md_path = write_outputs(report, rows, args.salida)
    print(json.dumps({"csv": str(csv_path), "markdown": str(md_path), "report": report}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
