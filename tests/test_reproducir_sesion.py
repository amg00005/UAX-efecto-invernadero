import importlib.util
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest


def module():
    path = Path("tools/reproducir_sesion.py")
    spec = importlib.util.spec_from_file_location("replay_tool", path)
    loaded = importlib.util.module_from_spec(spec); spec.loader.exec_module(loaded)
    return loaded


class ReplayTests(unittest.TestCase):
    def test_writes_last_synthetic_state_without_waiting(self):
        tool = module()
        events = [{"recorded_at": "2026-01-01T00:00:00+00:00", "speed": 0}, {"recorded_at": "2026-01-01T00:00:02+00:00", "speed": 1}]
        with TemporaryDirectory() as directory:
            output = Path(directory) / "robot_estado.json"
            self.assertEqual(tool.replay(events, output, 4, sleep=lambda _: None), 2)
            self.assertEqual(json.loads(output.read_text())["speed"], 1)
