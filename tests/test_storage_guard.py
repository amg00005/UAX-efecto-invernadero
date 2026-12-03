from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import unittest

from robotica.storage_guard import apply_cleanup, plan_cleanup


class StorageGuardTests(unittest.TestCase):
    def test_plan_is_simulated_and_limited_to_allowed_folders(self):
        with TemporaryDirectory() as directory:
            root = Path(directory); old = root / "capturas" / "old.jpg"; old.parent.mkdir(); old.write_bytes(b"x")
            external = root / "outside.txt"; external.write_text("x")
            stamp = (datetime.now(timezone.utc) - timedelta(days=20)).timestamp()
            os.utime(old, (stamp, stamp)); os.utime(external, (stamp, stamp))
            plan = plan_cleanup(root, keep_days=14, now=datetime.now(timezone.utc))
            self.assertEqual(plan.files, (old,)); self.assertTrue(old.exists())
            self.assertEqual(apply_cleanup(plan, root), 1); self.assertFalse(old.exists()); self.assertTrue(external.exists())
