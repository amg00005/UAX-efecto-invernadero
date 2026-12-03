from __future__ import annotations

import importlib.util
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest


def tool():
    spec = importlib.util.spec_from_file_location("audios", Path("tools/generar_audios.py"))
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module); return module


class AudioGenerationTests(unittest.TestCase):
    def test_rejects_unsafe_phrase(self) -> None:
        with self.assertRaises(ValueError):
            tool().validate_phrase("-peligro")

    def test_uses_argument_list_and_creates_one_file_per_phrase(self) -> None:
        calls = []
        def runner(args, **kwargs): calls.append((args, kwargs))
        with TemporaryDirectory() as directory:
            result = tool().generate(Path(directory), phrases={"A": "Hola"}, runner=runner)
            self.assertEqual(result["files"], 1); self.assertEqual(calls[0][0][:2], ["espeak-ng", "--stdout"])
            self.assertTrue((Path(directory) / "A.wav").exists())
