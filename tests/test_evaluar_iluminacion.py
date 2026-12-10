import importlib.util
from pathlib import Path
import unittest

from robotica.camera_grabber import Frame


def tool():
    spec = importlib.util.spec_from_file_location("light_eval", Path("tools/evaluar_iluminacion.py"))
    module = importlib.util.module_from_spec(spec); __import__("sys").modules[spec.name] = module; spec.loader.exec_module(module); return module


class LightTests(unittest.TestCase):
    def test_generates_variants_and_reports_vision_outcomes(self):
        frame = Frame(24, 24, bytes([120, 120, 120]) * 576)
        result = tool().evaluate(frame, [frame])
        self.assertIn("brillo_mas", result["variants"])
        self.assertEqual(result["samples"], 1)
