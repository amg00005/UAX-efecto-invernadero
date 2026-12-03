from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from robotica.grabador_sesion import SessionRecorder, read_records


class SessionRecorderTests(unittest.TestCase):
    def test_writes_compressed_records_and_rotates_before_exceeding_limit(self):
        with TemporaryDirectory() as directory:
            recorder = SessionRecorder(Path(directory), max_bytes=120, rotations=2)
            recorder.record({"distance": 20, "thumbnail": b"no"}, {"action": "PARAR"})
            recorder.record({"distance": 21}, {"action": "AVANZAR"})
            records = read_records(Path(directory))
            self.assertEqual(len(records), 2)
            self.assertNotIn("thumbnail", records[0]["inputs"])
