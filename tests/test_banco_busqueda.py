"""Pruebas del banco puro con un simulador inyectado."""

import csv
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, "tools")
from banco_busqueda import Scenario, run_batch, write_outputs


def fake_runner(seed: int, scenario: Scenario) -> dict[str, object]:
    return {"state": "ATASCADO" if seed == 2 else "FINALIZADO", "collisions": seed == 1,
            "waste_found": 1, "false_waste": 0, "first_waste_s": 3.0,
            "coverage_pct": 80.0, "human_interventions": scenario.ultrasonic_fail_pct > 0}


class BancoBusquedaTests(unittest.TestCase):
    def test_agrega_metricas_y_escribe_csv_markdown(self) -> None:
        report, rows = run_batch(fake_runner, seeds=[1, 2], scenarios=[Scenario("u", 10, True, True, True)])
        self.assertEqual(report["sin_atascado_pct"], 50.0)
        self.assertEqual(report["colisiones"], 1)
        with tempfile.TemporaryDirectory() as temporary:
            csv_path, md_path = write_outputs(report, rows, Path(temporary))
            with csv_path.open(encoding="utf-8", newline="") as handle:
                self.assertEqual(len(list(csv.DictReader(handle))), 2)
            self.assertIn("Sin ATASCADO", md_path.read_text(encoding="utf-8"))

    def test_vacio_no_inventa_metricas(self) -> None:
        report, rows = run_batch(fake_runner, seeds=[], scenarios=[])
        self.assertEqual(rows, [])
        self.assertEqual(report["sin_atascado_pct"], "SIN_DATOS")


if __name__ == "__main__":
    unittest.main()
