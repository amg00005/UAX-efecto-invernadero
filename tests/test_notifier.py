"""Pruebas del avisador local sin datos personales."""

import http.server
import json
import tempfile
import threading
import unittest
from pathlib import Path

from robotica.notifier import Notification, Notifier, notifications_from_jsonl


class _Handler(http.server.BaseHTTPRequestHandler):
    received: list[dict] = []

    def do_POST(self) -> None:  # noqa: N802
        raw = self.rfile.read(int(self.headers["Content-Length"]))
        type(self).received.append(json.loads(raw))
        self.send_response(204)
        self.end_headers()

    def log_message(self, *_args: object) -> None:
        return


class NotifierTests(unittest.TestCase):
    def test_disabled_is_noop_and_file_sink_deduplicates(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "avisos.jsonl"
            notification = Notification("INC-1", "Z-1", "textil", "/incidencias/INC-1")
            self.assertEqual(Notifier().notify(notification).reason, "DESACTIVADO")
            enabled = Notifier(enabled=True, file_path=path)
            self.assertTrue(enabled.notify(notification).sent)
            self.assertFalse(enabled.notify(notification).sent)
            self.assertEqual(len(path.read_text(encoding="utf-8").splitlines()), 1)

    def test_webhook_lan_uses_minimum_payload(self) -> None:
        _Handler.received = []
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            notifier = Notifier(enabled=True, webhook_url=f"http://127.0.0.1:{server.server_port}/aviso")
            outcome = notifier.notify(Notification("INC-2", "Z-2", "plastico", "/incidencias/INC-2"))
        finally:
            server.shutdown()
            thread.join()
            server.server_close()
        self.assertTrue(outcome.sent)
        self.assertEqual(_Handler.received, [{"categoria": "plastico", "id": "INC-2", "ruta": "/incidencias/INC-2", "zona": "Z-2"}])

    def test_reads_only_new_incidents_assigned(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            events = Path(temporary) / "incidencias.jsonl"
            events.write_text(json.dumps({"event": "creada", "incident_id": "I", "station_id": "A", "category": "vidrio", "responsables": ["equipo"]}) + "\n", encoding="utf-8")
            self.assertEqual(notifications_from_jsonl(events), (Notification("I", "A", "vidrio", "/incidencias/I"),))

    def test_rechaza_nombre_dns_que_simula_ser_lan(self) -> None:
        with self.assertRaises(ValueError):
            Notifier(enabled=True, webhook_url="http://10.evil.example/aviso")


if __name__ == "__main__":
    unittest.main()
