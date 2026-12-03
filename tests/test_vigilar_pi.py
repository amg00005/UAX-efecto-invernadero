from pathlib import Path
import importlib.util
import sys
import unittest


def tool():
    spec = importlib.util.spec_from_file_location("vigilar_pi", Path("tools/vigilar_pi.py"))
    module = importlib.util.module_from_spec(spec); sys.modules[spec.name] = module; spec.loader.exec_module(module)
    return module


class MonitorTests(unittest.TestCase):
    def test_throttle_summary_detects_under_voltage(self):
        summary = tool().summarise([{"throttled": "0xF000F"}, {"throttled": None}])
        self.assertTrue(summary["subtension"])
        self.assertTrue(summary["estrangulamiento"])
