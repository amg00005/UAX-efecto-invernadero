import importlib.util
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest



def collect(root: Path, disk_free: int):
    spec = importlib.util.spec_from_file_location("check_sesion", Path("tools/check_sesion.py"))
    module = importlib.util.module_from_spec(spec); sys.modules[spec.name] = module; spec.loader.exec_module(module)
    return module.collect(root, disk_free=disk_free)


class SessionCheckTests(unittest.TestCase):
    def test_reports_missing_required_local_artifacts_without_reading_secrets(self):
        with TemporaryDirectory() as directory:
            checks = {item.name: item for item in collect(Path(directory), disk_free=1024**3)}
            self.assertEqual(checks["modelo"].status, "FALLO")
            self.assertEqual(checks["disco"].status, "OK")
