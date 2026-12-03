from __future__ import annotations

import importlib.util
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest


def drill():
    spec = importlib.util.spec_from_file_location("simulacro_app", Path("tools/simulacro_app.py"))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


class SimulacroAppTests(unittest.TestCase):
    def test_three_assignees_ack_and_collect_without_duplicates(self) -> None:
        with TemporaryDirectory() as directory:
            report = drill().run_drill(Path(directory), seed=4)
        self.assertEqual(report["incidents"], 3)
        self.assertEqual(report["duplicates"], 0)
        self.assertEqual(report["forbidden_collect_rejected"], 3)
        self.assertEqual(report["acknowledged"], 3)
        self.assertEqual(report["collected"], 3)
