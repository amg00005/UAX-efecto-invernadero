"""El ensayo simulado apunta a pruebas que existen (si se renombra una, falla aquí y no el martes)."""

from __future__ import annotations

import re
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "ensayo_simulado.sh"


def _points() -> list[tuple[str, str]]:
    text = SCRIPT.read_text(encoding="utf-8")
    block = re.search(r"PUNTOS='\n(.*?)\n'", text, re.S).group(1)
    return [tuple(line.split("|", 1)) for line in block.splitlines() if line.strip()]


class EnsayoSimuladoTest(unittest.TestCase):
    def test_every_point_names_an_existing_test(self) -> None:
        points = _points()
        self.assertGreaterEqual(len(points), 20)
        for label, test_id in points:
            with self.subTest(punto=label):
                module, cls, method = test_id.split(".")
                source = (ROOT / "tests" / f"{module}.py").read_text(encoding="utf-8")
                self.assertRegex(source, rf"class {cls}\b")
                self.assertRegex(source, rf"def {method}\(")

    def test_covers_the_tuesday_safety_points(self) -> None:
        labels = " ".join(label for label, _ in _points())
        for must in ("PARADA", "Pérdida de enlace", "REANUDAR", "Obstáculo", "Atasco", "Referencia de suelo", "API"):
            self.assertIn(must, labels)

    @unittest.skipUnless(shutil.which("sh"), "necesita sh")
    def test_syntax(self) -> None:
        subprocess.run(["sh", "-n", str(SCRIPT)], check=True)


if __name__ == "__main__":
    unittest.main()
