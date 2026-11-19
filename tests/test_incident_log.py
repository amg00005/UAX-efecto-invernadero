"""Registro de incidencias de residuos con fotos sintéticas en archivos temporales."""

import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

from robotica.incident_log import (
    STATUS_DISMISSED,
    STATUS_PENDING,
    STATUS_REMOVED,
    IncidentLog,
    main,
)

NOW = datetime(2026, 11, 19, 10, 0, tzinfo=timezone.utc)


def segment(marker: int, payload: bytes) -> bytes:
    return bytes([0xFF, marker]) + (len(payload) + 2).to_bytes(2, "big") + payload


def jpeg() -> bytes:
    sof = segment(0xC0, bytes([8]) + (480).to_bytes(2, "big") + (640).to_bytes(2, "big") + bytes([1, 1, 0x11, 0]))
    sos = segment(0xDA, bytes([1, 1, 0, 0, 63, 0]))
    return b"\xff\xd8" + sof + sos + b"\x55" * 2048 + b"\xff\xd9"


@dataclass(frozen=True)
class FakeInference:
    decision: str = "INCIDENCIA"
    confidence: float = 0.91
    reason: str = "WASTE_DETECTED"
    category: str | None = "plastico"
    model_sha256: str | None = "abc123"


class IncidentLogTests(unittest.TestCase):
    def setUp(self):
        self._dir = tempfile.TemporaryDirectory()
        self.dir = Path(self._dir.name)
        self.photo = self.dir / "foto.jpg"
        self.photo.write_bytes(jpeg())
        self.log = IncidentLog(self.dir / "datos" / "incidencias.jsonl")

    def tearDown(self):
        self._dir.cleanup()

    def record(self, **overrides):
        values = dict(decision="INCIDENCIA", confidence=0.91, reason="WASTE_DETECTED", category="plastico",
                      station_id="BAHIA-1", now=NOW, photo=self.photo, model_sha256="abc123")
        values.update(overrides)
        return self.log.record(**values)

    # --- anotar ---

    def test_incident_is_recorded_with_photo_hash_and_survives_reload(self):
        result = self.record()
        self.assertTrue(result.ok, result.reason)
        incident = result.incident
        self.assertTrue(incident.incident_id.startswith("INC-20261119T100000Z-"))
        self.assertEqual(incident.status, STATUS_PENDING)
        self.assertEqual(incident.photo, str(self.photo))
        self.assertEqual(len(incident.photo_sha256), 64)
        self.assertIsNone(incident.photo_problem)
        loaded = self.log.load()
        self.assertEqual(loaded.incidents, (incident,))
        self.assertEqual(loaded.skipped_lines, 0)

    def test_creates_parent_folder(self):
        self.assertFalse(self.log.path.parent.exists())
        self.record()
        self.assertTrue(self.log.path.is_file())

    def test_ok_decision_is_not_recorded(self):
        result = self.record(decision="OK", category="sin_residuo")
        self.assertFalse(result.ok)
        self.assertFalse(self.log.path.exists())

    def test_low_confidence_and_failures_are_recorded_without_category(self):
        for reason in ("LOW_CONFIDENCE", "MODEL_MISSING"):
            with self.subTest(motivo=reason):
                self.assertTrue(self.record(reason=reason, category=None, confidence=0.0).ok)
        self.assertEqual(len(self.log.load().pending()), 2)

    def test_missing_or_invalid_photo_still_records_incident(self):
        missing = self.record(photo=None).incident
        self.assertIsNone(missing.photo)
        self.assertEqual(missing.photo_problem, "sin foto")
        self.photo.write_bytes(b"no es jpeg" * 300)
        invalid = self.record().incident
        self.assertIsNone(invalid.photo)
        self.assertIn("foto no válida", invalid.photo_problem)
        self.assertEqual(len(self.log.load().pending()), 2)

    def test_invalid_data_is_rejected_and_not_written(self):
        cases = (
            {"confidence": 1.5}, {"confidence": float("nan")}, {"confidence": True}, {"confidence": "0.9"},
            {"category": "plastic"}, {"reason": ""}, {"reason": None}, {"station_id": "  "},
            {"station_id": "BAHIA\n1"}, {"model_sha256": ""},
        )
        for overrides in cases:
            with self.subTest(**{k: repr(v) for k, v in overrides.items()}):
                self.assertFalse(self.record(**overrides).ok)
        self.assertFalse(self.log.path.exists())

    def test_naive_time_raises(self):
        with self.assertRaises(ValueError):
            self.record(now=datetime(2026, 11, 19, 10, 0))

    def test_record_inference_accepts_inference_result(self):
        result = self.log.record_inference(FakeInference(), station_id="BAHIA-2", now=NOW, photo=self.photo)
        self.assertTrue(result.ok, result.reason)
        self.assertEqual(result.incident.category, "plastico")
        self.assertEqual(result.incident.model_sha256, "abc123")
        self.assertFalse(self.log.record_inference(FakeInference(decision="OK"), station_id="B", now=NOW).ok)

    # --- cerrar ---

    def test_pending_incident_can_be_removed_once(self):
        incident = self.record().incident
        later = NOW + timedelta(minutes=20)
        result = self.log.update_status(incident.incident_id, status=STATUS_REMOVED, now=later, note="botella al contenedor")
        self.assertTrue(result.ok, result.reason)
        loaded = self.log.load().incidents[0]
        self.assertEqual(loaded.status, STATUS_REMOVED)
        self.assertEqual(loaded.updated_at, later)
        self.assertEqual(loaded.note, "botella al contenedor")
        self.assertEqual(self.log.load().pending(), ())
        again = self.log.update_status(incident.incident_id, status=STATUS_DISMISSED, now=later)
        self.assertFalse(again.ok)
        self.assertIn("ya está retirada", again.reason)

    def test_invalid_status_changes_are_rejected(self):
        incident = self.record().incident
        cases = (
            ("INC-no-existe", STATUS_REMOVED, NOW, None, "no existe"),
            (incident.incident_id, STATUS_PENDING, NOW, None, "estado"),
            (incident.incident_id, "borrada", NOW, None, "estado"),
            (incident.incident_id, STATUS_REMOVED, NOW - timedelta(seconds=1), None, "anterior"),
            (incident.incident_id, STATUS_REMOVED, NOW, "x" * 201, "nota"),
            (incident.incident_id, STATUS_REMOVED, NOW, "", "nota"),
        )
        for incident_id, status, when, note, expected in cases:
            with self.subTest(estado=status, nota=note):
                result = self.log.update_status(incident_id, status=status, now=when, note=note)
                self.assertFalse(result.ok)
                self.assertIn(expected, result.reason)
        self.assertEqual(self.log.load().incidents[0].status, STATUS_PENDING)

    # --- lectura robusta ---

    def test_file_is_append_only(self):
        incident = self.record().incident
        first_line = self.log.path.read_text(encoding="utf-8").splitlines()[0]
        self.log.update_status(incident.incident_id, status=STATUS_DISMISSED, now=NOW)
        lines = self.log.path.read_text(encoding="utf-8").splitlines()
        self.assertEqual(lines[0], first_line)
        self.assertEqual(len(lines), 2)
        self.assertEqual(json.loads(lines[1])["status"], STATUS_DISMISSED)

    def test_corrupt_or_inconsistent_lines_are_skipped_and_counted(self):
        incident = self.record().incident
        with self.log.path.open("a", encoding="utf-8") as handle:
            handle.write('{"event": "creada", "incident_id": "roto"\n')               # cortada (apagón)
            handle.write('{"event": "estado", "incident_id": "INC-x", "status": "retirada", "updated_at": "2026-11-19T10:00:00+00:00"}\n')
            handle.write('{"event": "otro"}\n')
            handle.write("\n")
        contents = self.log.load()
        self.assertEqual(contents.skipped_lines, 3)
        self.assertEqual(contents.incidents, (incident,))

    def test_missing_file_reads_as_empty(self):
        contents = self.log.load()
        self.assertEqual((contents.incidents, contents.skipped_lines), ((), 0))

    def test_photo_path_and_hash_are_only_photo_data_stored(self):
        self.record()
        stored = json.loads(self.log.path.read_text(encoding="utf-8").splitlines()[0])
        self.assertNotIn("image", " ".join(stored))
        self.assertLess(len(self.log.path.read_bytes()), 1000)


class IncidentLogCliTests(unittest.TestCase):
    def setUp(self):
        self._dir = tempfile.TemporaryDirectory()
        self.path = Path(self._dir.name) / "incidencias.jsonl"
        self.log = IncidentLog(self.path)
        photo = Path(self._dir.name) / "f.jpg"
        photo.write_bytes(jpeg())
        self.incident = self.log.record(decision="INCIDENCIA", confidence=0.8, reason="WASTE_DETECTED",
                                        category="metal", station_id="BAHIA-1",
                                        now=datetime.now(timezone.utc) - timedelta(hours=1), photo=photo).incident

    def tearDown(self):
        self._dir.cleanup()

    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(["--registro", str(self.path), *args])
        return code, out.getvalue(), err.getvalue()

    def test_list_shows_pending(self):
        code, out, _ = self.run_cli("listar")
        self.assertEqual(code, 0)
        self.assertIn(self.incident.incident_id, out)
        self.assertIn("metal", out)
        self.assertIn("1 incidencia(s) pendiente(s)", out)

    def test_remove_then_list(self):
        code, out, _ = self.run_cli("retirar", self.incident.incident_id, "--nota", "lata retirada")
        self.assertEqual(code, 0)
        self.assertIn("retirada", out)
        self.assertIn("0 incidencia(s) pendiente(s)", self.run_cli("listar")[1])
        self.assertIn("1 incidencia(s) en total", self.run_cli("listar", "--todas")[1])

    def test_unknown_id_fails(self):
        code, _, err = self.run_cli("descartar", "INC-no-existe")
        self.assertEqual(code, 1)
        self.assertIn("no existe", err)


if __name__ == "__main__":
    unittest.main()
