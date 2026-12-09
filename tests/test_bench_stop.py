"""Pruebas de bench_stop_tests.sh con PINCTRL falso (solo POSIX). B3 no debe existir."""

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "bench_stop_tests.sh"
POSIX = os.name == "posix" and shutil.which("sh") is not None

FAKE = """#!/bin/sh
echo "pinctrl $*" >> "$FAKE_CALLS"
exit 0
"""


@unittest.skipUnless(POSIX, "requiere sh nativo de POSIX")
class BenchStopTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="bench ")
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.calls = self.dir / "calls.txt"
        fake = self.dir / "pinctrl"
        fake.write_text(FAKE)
        fake.chmod(0o755)
        self.env = dict(os.environ, PINCTRL=str(fake), FAKE_CALLS=str(self.calls),
                        BENCH_LOG_DIR=str(self.dir))

    def run_script(self, args, stdin=""):
        return subprocess.run(["sh", str(SCRIPT), *args], input=stdin, text=True,
                              capture_output=True, env=self.env, timeout=30)

    def pin_calls(self):
        return self.calls.read_text().splitlines() if self.calls.exists() else []

    def test_b3_rechazado_sin_tocar_pines(self):
        for args in (["B3"], ["b3"], ["--ensayo", "B3"], ["--b3"]):
            r = self.run_script(args)
            self.assertNotEqual(r.returncode, 0, args)
            self.assertIn("B3 suprimido tras el incidente del 30-nov; no se ejecuta", r.stderr)
        self.assertEqual(self.pin_calls(), [])

    def test_script_no_contiene_reset_mantenido(self):
        text = SCRIPT.read_text(encoding="utf-8")
        self.assertNotIn("b3()", text)
        self.assertNotIn("\nb3\n", text)

    def test_repeticiones_invalidas(self):
        for bad in ("0", "x", "-1", ""):
            self.assertEqual(self.run_script(["--repeticiones", bad]).returncode, 2, bad)

    def test_b2_pulso_dl_seguido_de_dh_y_log_por_repeticion(self):
        lines = ["Ana", "notas"] + ["SI"] * 3 + [""]          # nombre, notas, 3 confirmaciones, sin B1
        for _ in range(2):
            lines += ["SI", "", "x", "S", "N", "obs"]           # basura en S/N: se repite
        r = self.run_script(["--repeticiones", "2"], "\n".join(lines) + "\n")
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        sets = [c for c in self.pin_calls() if c.startswith("pinctrl set")]
        self.assertEqual(sets, ["pinctrl set 5 op dl", "pinctrl set 5 op dh"] * 2)
        log = next(self.dir.glob("bench_stop_*.txt")).read_text()
        self.assertIn("B2 rep 1 hora=", log)
        self.assertIn("B2 rep 2 hora=", log)
        self.assertEqual(log.count("paro=S movio_60s=N"), 2)

    def test_entrada_cerrada_tras_dl_no_deja_mantenido_sin_abortar(self):
        # Sin entrada, el script aborta antes de cualquier pulso.
        r = self.run_script([], "")
        self.assertNotEqual(r.returncode, 0)
        self.assertNotIn("pinctrl set 5 op dl", self.pin_calls())


if __name__ == "__main__":
    unittest.main()
