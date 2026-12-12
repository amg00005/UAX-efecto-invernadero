"""Banco de peores casos: medida de velocidad desde la telemetría y guion de banco (sin hardware)."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import medir_velocidad  # noqa: E402


def _rows(start_cm: float, speed: float, seconds: float, *, dt: float = 0.2, phase="DESPLAZAMIENTO",
          t0: datetime | None = None, state="FRESH"):
    t0 = t0 or datetime(2026, 12, 15, 10, 0, tzinfo=timezone.utc)
    rows, t = [], 0.0
    while t <= seconds + 1e-9:
        stamp = (t0 + timedelta(seconds=t)).isoformat()
        rows.append({"phase_label": phase, "distance_state": state, "distance_cm": round(start_cm - speed * t, 2),
                     "distance_observed_at": stamp, "logged_at": stamp})
        rows.append(dict(rows[-1]))  # el registrador repite la misma lectura: no debe contar dos veces
        t += dt
    return rows


class MedirVelocidadTest(unittest.TestCase):
    def _write(self, tmp: str, rows) -> Path:
        path = Path(tmp) / "mision_x_r1.jsonl"
        path.write_text("\n".join(json.dumps(r) for r in rows) + "\n{\"resumen\": {}}\n", encoding="utf-8")
        return path

    def test_measures_the_approach_speed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = self._write(tmp, _rows(140, 7.5, 8.0))
            result = medir_velocidad.analyse([path])
            self.assertEqual(result["veredicto"], "MEDIDA")
            self.assertAlmostEqual(result["velocidad_cm_s"], 7.5, places=1)
            self.assertEqual(result["tramos"][0]["muestras"], 41)  # sin duplicados

    def test_ignores_obstacle_hold_stale_and_out_of_range(self) -> None:
        t0 = datetime(2026, 12, 15, 10, 0, tzinfo=timezone.utc)
        rows = (_rows(200, 7.0, 6.0, t0=t0)  # 200→158 cm: fuera del alcance fiable
                + _rows(30, 0.0, 3.0, phase="OBSTÁCULO", t0=t0 + timedelta(seconds=30))
                + _rows(120, 7.0, 3.0, state="STALE", t0=t0 + timedelta(seconds=60)))
        with tempfile.TemporaryDirectory() as tmp:
            result = medir_velocidad.analyse([self._write(tmp, rows)])
            self.assertEqual(result["veredicto"], "INCOMPLETO")
            self.assertIsNone(result["velocidad_cm_s"])

    def test_two_runs_give_the_median_and_cli_exit_codes(self) -> None:
        t0 = datetime(2026, 12, 15, 10, 0, tzinfo=timezone.utc)
        rows = _rows(140, 6.0, 6.0, t0=t0) + _rows(140, 8.0, 6.0, t0=t0 + timedelta(seconds=60)) \
            + _rows(140, 7.0, 6.0, t0=t0 + timedelta(seconds=120))
        with tempfile.TemporaryDirectory() as tmp:
            path = self._write(tmp, rows)
            self.assertAlmostEqual(medir_velocidad.analyse([path])["velocidad_cm_s"], 7.0, places=1)
            self.assertEqual(medir_velocidad.main([str(path), "--json"]), 0)
            empty = Path(tmp) / "vacia.jsonl"
            empty.write_text("", encoding="utf-8")
            self.assertEqual(medir_velocidad.main([str(empty)]), 1)


@unittest.skipUnless(shutil.which("sh"), "necesita sh")
class BancoScriptTest(unittest.TestCase):
    def test_syntax(self) -> None:
        subprocess.run(["sh", "-n", str(ROOT / "scripts" / "banco_peores_casos.sh")], check=True)

    def test_battery_step_without_robot_hat_is_incomplete_and_writes_the_report(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            env = {**os.environ, "BANCO_DIR": tmp, "PYTHON_BIN": sys.executable}
            proc = subprocess.run(["sh", str(ROOT / "scripts" / "banco_peores_casos.sh"), "--solo", "bateria"],
                                  input="7.62\n", capture_output=True, text=True, env=env, cwd=ROOT, timeout=60)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            reports = list(Path(tmp).glob("peores_casos_*.md"))
            self.assertEqual(len(reports), 1)
            text = reports[0].read_text(encoding="utf-8")
            self.assertIn("## 1. Batería", text)
            self.assertIn("INCOMPLETO", text)  # sin robot_hat la placa no se puede leer

    def test_rejects_unknown_step(self) -> None:
        proc = subprocess.run(["sh", str(ROOT / "scripts" / "banco_peores_casos.sh"), "--solo", "motores"],
                              capture_output=True, text=True, cwd=ROOT, timeout=30)
        self.assertEqual(proc.returncode, 2)


if __name__ == "__main__":
    unittest.main()
