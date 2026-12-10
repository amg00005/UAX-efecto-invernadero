import importlib.util
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest


def tool():
    spec = importlib.util.spec_from_file_location("replay_recording", Path("tools/reproducir_grabacion.py"))
    module = importlib.util.module_from_spec(spec); __import__("sys").modules[spec.name] = module; spec.loader.exec_module(module); return module


class ReplayTests(unittest.TestCase):
    def test_detects_decision_difference_without_hardware(self):
        class Explorer:
            def step(self, data): return {"action": "PARAR", "at": data["now"]}
        entries = [{"inputs": {"now": 2}, "command": {"action": "AVANZAR"}}]
        self.assertEqual(tool().replay(entries, Explorer())["differences"], 1)
