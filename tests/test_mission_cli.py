from __future__ import annotations

import io
import json
import os
import socket
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from robotica import mission_cli
from robotica.autonomy import DriveMode

CONFIRMED = ["--ultrasonido", "D2:D3", "--cableado-verificado", "--zona-despejada-confirmada",
             "--interruptor-hat-accesible", "--avance-fisico-supervisado"]


def run_main(argv, token="clave-de-prueba-suficientemente-larga"):
    out = io.StringIO()
    env = {mission_cli.TOKEN_ENV: token} if token is not None else {}
    with patch.dict(os.environ, env, clear=False), redirect_stdout(out):
        if token is None:
            os.environ.pop(mission_cli.TOKEN_ENV, None)
        code = mission_cli.main(argv)
    return code, out.getvalue()


class MissionCliValidationTests(unittest.TestCase):
    def test_requires_physical_confirmations(self):
        code, out = run_main(["--ultrasonido", "D2:D3"])
        self.assertEqual(code, 2)
        self.assertEqual(json.loads(out)["reason"], "SUPERVISED_PHYSICAL_CONFIRMATION_REQUIRED")

    def test_requires_token(self):
        for token in (None, "corta", "solo-15-letras!"):
            with self.subTest(token=token):
                code, out = run_main(CONFIRMED, token=token)
                self.assertEqual(code, 2)
                self.assertIn("UAX_PANEL_TOKEN", json.loads(out)["reason"])

    def test_avoid_mode_requires_verified_servo(self):
        code, out = run_main([*CONFIRMED, "--modo", "sortear"])
        self.assertEqual((code, json.loads(out)["reason"]), (2, "SORTEAR_REQUIRES_VERIFIED_STEERING_SERVO"))

    def test_without_supervisor_requires_a_valid_name(self):
        for name in ("", "1", "x" * 60, "<script>"):
            with self.subTest(name=name):
                code, out = run_main([*CONFIRMED, "--sin-supervisor-autorizado-por", name])
                self.assertEqual((code, json.loads(out)["reason"]), (2, "INVALID_AUTHORIZER_NAME"))

    def test_steering_disabled_unless_verified(self):
        from robotica.steering_backend import NullSteering, RobotHatV4SteeringBackend

        args = mission_cli._parser().parse_args(CONFIRMED)
        self.assertIsInstance(mission_cli._steering(args), NullSteering)
        args = mission_cli._parser().parse_args([*CONFIRMED, "--servo-verificado"])
        self.assertIsInstance(mission_cli._steering(args), RobotHatV4SteeringBackend)

    def test_incoherent_thresholds_rejected(self):
        code, out = run_main([*CONFIRMED, "--umbral-parada-cm", "50", "--umbral-esquiva-cm", "40"])
        self.assertEqual((code, json.loads(out)["reason"]), (2, "INCOHERENT_THRESHOLDS"))

    def test_out_of_range_values_rejected_by_parser(self):
        for extra in (["--velocidad", "0.5"], ["--duracion-s", "120"], ["--angulo-esquiva", "40"],
                      ["--ultrasonido", "D9:D3"]):
            with self.subTest(extra=extra), self.assertRaises(SystemExit), redirect_stdout(io.StringIO()):
                with patch("sys.stderr", io.StringIO()):
                    mission_cli.main([*CONFIRMED, *extra])

    def test_validation_happens_before_any_hardware(self):
        with patch.object(mission_cli, "_build_hooks") as hooks:
            run_main([*CONFIRMED], token=None)
        hooks.assert_not_called()

    def test_missing_model_is_detected_before_start(self):
        with tempfile.TemporaryDirectory() as empty:
            code, out = run_main([*CONFIRMED, "--modelo-dir", empty])
        self.assertEqual(code, 2)
        self.assertTrue(json.loads(out)["reason"].startswith("LOCAL_MODEL_NOT_LOADABLE"))

    def test_autonomy_mapping(self):
        args = mission_cli._parser().parse_args([*CONFIRMED, "--modo", "sortear", "--lado-esquiva", "derecha"])
        config = mission_cli._autonomy(args)
        self.assertEqual((config.mode, config.avoid_side, config.cruise_speed),
                         (DriveMode.SORTEAR, "RIGHT", 0.30))


class SystemdNotifierTests(unittest.TestCase):
    def test_without_socket_is_noop(self):
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("NOTIFY_SOCKET", None)
            mission_cli._SystemdNotifier().send("WATCHDOG=1")

    @unittest.skipUnless(hasattr(socket, "AF_UNIX") and os.name == "posix", "requiere sockets UNIX")
    def test_sends_datagram(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "notify")
            server = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
            server.bind(path)
            try:
                with patch.dict(os.environ, {"NOTIFY_SOCKET": path}):
                    mission_cli._SystemdNotifier().send("READY=1")
                self.assertEqual(server.recv(64), b"READY=1")
            finally:
                server.close()


if __name__ == "__main__":
    unittest.main()
