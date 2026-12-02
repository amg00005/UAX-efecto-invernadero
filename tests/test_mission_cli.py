from __future__ import annotations

import io
import json
import os
import socket
import tempfile
import time
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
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

    def test_steering_defaults_p1_inverted(self):
        args = mission_cli._parser().parse_args(CONFIRMED)
        self.assertEqual((args.servo_direccion, args.invertir_direccion, args.offset_direccion), ("P1", True, 0.0))
        self.assertFalse(args.servo_verificado)
        args = mission_cli._parser().parse_args([*CONFIRMED, "--no-invertir-direccion"])
        self.assertFalse(args.invertir_direccion)
        args = mission_cli._parser().parse_args([*CONFIRMED, "--invertir-direccion"])
        self.assertTrue(args.invertir_direccion)

    def test_incoherent_thresholds_rejected(self):
        code, out = run_main([*CONFIRMED, "--umbral-parada-cm", "50", "--umbral-esquiva-cm", "40"])
        self.assertEqual((code, json.loads(out)["reason"]), (2, "INCOHERENT_THRESHOLDS"))

    def test_out_of_range_values_rejected_by_parser(self):
        for extra in (["--velocidad", "0.8"], ["--duracion-s", "120"], ["--angulo-esquiva", "40"],
                      ["--ultrasonido", "D9:D3"]):
            with self.subTest(extra=extra), self.assertRaises(SystemExit), redirect_stdout(io.StringIO()):
                with patch("sys.stderr", io.StringIO()):
                    mission_cli.main([*CONFIRMED, *extra])

    def test_validation_happens_before_any_hardware(self):
        with patch.object(mission_cli, "_build_hooks") as hooks:
            run_main([*CONFIRMED], token=None)
        hooks.assert_not_called()

    def test_api_externa_requires_local_model(self):
        code, out = run_main([*CONFIRMED, "--api-externa"])
        self.assertEqual((code, json.loads(out)["reason"]), (2, "API_REQUIRES_LOCAL_MODEL"))

    def test_api_externa_without_config_is_rejected_before_hardware(self):
        with tempfile.TemporaryDirectory() as model, \
                patch.object(mission_cli, "_load_api_config", return_value=None), \
                patch.object(mission_cli, "_build_hooks") as hooks:
            code, out = run_main([*CONFIRMED, "--api-externa", "--modelo-dir", model])
        self.assertEqual((code, json.loads(out)["reason"]), (2, "API_NOT_CONFIGURED"))
        hooks.assert_not_called()

    def test_api_externa_with_invalid_config_is_rejected(self):
        with tempfile.TemporaryDirectory() as model, \
                patch.object(mission_cli, "_load_api_config", side_effect=ValueError("x")), \
                patch.dict(os.environ, {"API_KEY_FAKE": "secreto-no-imprimir"}):
            code, out = run_main([*CONFIRMED, "--api-externa", "--modelo-dir", model])
        self.assertEqual((code, json.loads(out)["reason"]), (2, "API_CONFIG_INVALID"))
        self.assertNotIn("secreto-no-imprimir", out)

    def test_api_externa_is_off_by_default(self):
        args = mission_cli._parser().parse_args(CONFIRMED)
        self.assertFalse(args.api_externa)
        self.assertEqual(args.registro_api, mission_cli.Path("datos/informes_api.jsonl"))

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


class StationAndRoundsCliTests(unittest.TestCase):
    def test_defaults_disabled(self):
        args = mission_cli._parser().parse_args(CONFIRMED)
        self.assertEqual((args.estacion_por_obstaculo, args.exigir_estacion, args.rondas), (None, False, 1))

    def test_ranges_rejected_by_parser(self):
        for extra in (["--estacion-por-obstaculo", "0.5"], ["--estacion-por-obstaculo", "31"],
                      ["--estacion-por-obstaculo", "nan"], ["--rondas", "0"], ["--rondas", "11"],
                      ["--rondas", "1.5"]):
            with self.subTest(extra=extra), self.assertRaises(SystemExit), redirect_stdout(io.StringIO()):
                with patch("sys.stderr", io.StringIO()):
                    mission_cli.main([*CONFIRMED, *extra])

    def test_station_by_obstacle_only_in_wait_mode(self):
        code, out = run_main([*CONFIRMED, "--modo", "sortear", "--servo-verificado",
                              "--estacion-por-obstaculo", "5"])
        self.assertEqual((code, json.loads(out)["reason"]), (2, "STATION_BY_OBSTACLE_REQUIRES_WAIT_MODE"))

    def test_require_station_needs_a_station_source(self):
        code, out = run_main([*CONFIRMED, "--exigir-estacion"])
        self.assertEqual((code, json.loads(out)["reason"]), (2, "REQUIRE_STATION_NEEDS_STATION_SOURCE"))

    def test_valid_options_reach_runner_and_lines_carry_round(self):
        captured = {}

        class FakeRunner:
            rounds_started = 2
            rounds_reported = 1

            def __init__(self, **kwargs):
                captured.update(kwargs)

            def confirm_next_round(self):
                return False

            def run(self):
                captured["on_round_end"](1, "ROUTE_COMPLETED", {"ronda": 1})
                return "ROUTE_COMPLETED"

        class KeyboardStopSource:
            pass

        class FakePanel:
            address = ("0.0.0.0", 1)

            def start(self):
                pass

            def stop(self):
                pass

        with patch.object(mission_cli, "_build_hooks", return_value=(object(), lambda: None)), \
                patch.object(mission_cli, "MissionRunner", FakeRunner), \
                patch.object(mission_cli, "start_stop_sources", return_value=[KeyboardStopSource()]), \
                patch("robotica.web_panel.build_panel", return_value=FakePanel()):
            code, out = run_main([*CONFIRMED, "--estacion-por-obstaculo", "6", "--exigir-estacion",
                                  "--rondas", "3"])
        config = captured["config"]
        self.assertEqual((config.station_by_obstacle_s, config.require_station, config.rounds), (6.0, True, 3))
        lines = [json.loads(line) for line in out.splitlines()]
        self.assertEqual([(x["ronda"], x["rondas"], x["outcome"]) for x in lines],
                         [(1, 3, "ROUTE_COMPLETED"), (2, 3, "ROUTE_COMPLETED")])
        self.assertEqual(code, 0)


class RoundsKeyboardTests(unittest.TestCase):
    def test_rounds_with_keyboard_disabled_exit_2(self):
        code, out = run_main([*CONFIRMED, "--rondas", "2", "--sin-parada-teclado"])
        self.assertEqual((code, json.loads(out)["reason"]), (2, "RONDAS_REQUIRE_KEYBOARD"))

    def test_rounds_with_inactive_keyboard_exit_2_before_panel(self):
        class FakeRunner:
            def __init__(self, **kwargs):
                pass

            def confirm_next_round(self):
                return False

        class FakePanel:
            address = ("0.0.0.0", 1)

            def start(self):
                raise AssertionError("el panel no debe arrancar")

            def stop(self):
                pass

        with patch.object(mission_cli, "_build_hooks", return_value=(object(), lambda: None)), \
                patch.object(mission_cli, "MissionRunner", FakeRunner), \
                patch.object(mission_cli, "start_stop_sources", return_value=[]), \
                patch("robotica.web_panel.build_panel", return_value=FakePanel()):
            code, out = run_main([*CONFIRMED, "--rondas", "2"])
        self.assertEqual((code, json.loads(out)["reason"]), (2, "RONDAS_REQUIRE_KEYBOARD"))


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


class PanelProvidersTests(unittest.TestCase):
    def test_latest_photo_picks_newest_jpg_only(self):
        from pathlib import Path

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            old, new, other = root / "a.jpg", root / "b.jpg", root / "c.png"
            for item in (old, new, other):
                item.write_bytes(b"x")
            os.utime(old, (1000, 1000))
            os.utime(new, (2000, 2000))
            os.utime(other, (3000, 3000))
            self.assertEqual(mission_cli._latest_photo_provider(root)(), new)

    def test_latest_photo_missing_dir_or_empty_is_none(self):
        from pathlib import Path

        with tempfile.TemporaryDirectory() as tmp:
            self.assertIsNone(mission_cli._latest_photo_provider(Path(tmp))())
            self.assertIsNone(mission_cli._latest_photo_provider(Path(tmp) / "no")())

    def test_recent_incidents_missing_log_is_empty(self):
        from pathlib import Path

        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(mission_cli._recent_incidents_provider(Path(tmp) / "x.jsonl")(), [])

    def test_latest_photo_accepts_jpeg_and_ignores_recent_files(self):
        from pathlib import Path

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            old, fresh = root / "a.jpeg", root / "b.jpg"
            old.write_bytes(b"x")
            fresh.write_bytes(b"x")
            os.utime(old, (1000, 1000))
            self.assertEqual(mission_cli._latest_photo_provider(root)(), old)
            os.utime(fresh, (time.time() - 5, time.time() - 5))
            self.assertEqual(mission_cli._latest_photo_provider(root)(), fresh)

    def test_latest_photo_ignores_symlink(self):
        from pathlib import Path

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / "real.jpg"
            target.write_bytes(b"x")
            os.utime(target, (1000, 1000))
            link = root / "link.jpg"
            try:
                link.symlink_to(target)
            except (OSError, NotImplementedError):
                self.skipTest("el SO no permite crear symlinks")
            os.utime(target, (1000, 1000))
            self.assertEqual(mission_cli._latest_photo_provider(root)(), target)

    def test_latest_photo_is_cached(self):
        from pathlib import Path

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            first = root / "a.jpg"
            first.write_bytes(b"x")
            os.utime(first, (1000, 1000))
            now = [100000.0]
            provider = mission_cli._latest_photo_provider(root, clock=lambda: now[0])
            self.assertEqual(provider(), first)
            second = root / "b.jpg"
            second.write_bytes(b"x")
            os.utime(second, (2000, 2000))
            self.assertEqual(provider(), first)  # dentro del TTL
            now[0] += 3
            self.assertEqual(provider(), second)

    def test_recent_incidents_cached_by_signature_and_ttl(self):
        from pathlib import Path
        from unittest.mock import patch as mock_patch

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "x.jsonl"
            path.write_text("", encoding="utf-8")
            now = [0.0]
            provider = mission_cli._recent_incidents_provider(path, clock=lambda: now[0])
            with mock_patch("robotica.incident_log.IncidentLog.load") as load:
                load.return_value.incidents = []
                provider()
                provider()
                self.assertEqual(load.call_count, 1)
                now[0] += 3  # TTL vencido, mismo (mtime, size): sin recarga
                provider()
                self.assertEqual(load.call_count, 1)
                path.write_text("{}\n", encoding="utf-8")
                now[0] += 3
                provider()
                self.assertEqual(load.call_count, 2)

    def test_recent_incidents_rejects_huge_log(self):
        from pathlib import Path

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "x.jsonl"
            path.write_bytes(b"x" * (mission_cli.MAX_INCIDENT_LOG_BYTES + 1))
            with self.assertRaises(ValueError):
                mission_cli._recent_incidents_provider(path)()


class TelemetryBatteryApiOptionsTests(unittest.TestCase):
    def test_defaults(self):
        args = mission_cli._parser().parse_args(CONFIRMED)
        self.assertEqual((args.api_reintento_s, args.api_reintentos_min, args.bateria_baja_v),
                         (15.0, 10, 7.0))
        self.assertEqual(str(args.telemetria_dir).replace("\\", "/"), "datos/telemetria")

    def test_out_of_range_options_are_rejected(self):
        for extra in (["--api-reintento-s", "4"], ["--api-reintento-s", "121"],
                      ["--api-reintentos-min", "31"], ["--api-reintentos-min", "-1"]):
            with self.subTest(extra=extra), self.assertRaises(SystemExit):
                with patch("sys.stderr", io.StringIO()):
                    mission_cli._parser().parse_args([*CONFIRMED, *extra])

    def test_zero_minutes_disables_retries(self):
        args = mission_cli._parser().parse_args([*CONFIRMED, "--api-reintentos-min", "0"])
        self.assertEqual(args.api_reintentos_min, 0)

    def test_battery_reader_none_when_robot_hat_missing_and_logs_once(self):
        messages = []
        with patch.dict("sys.modules", {"robot_hat": None, "robot_hat.utils": None}):
            read = mission_cli._battery_reader(messages.append)
            self.assertIsNone(read())
            self.assertIsNone(read())
        self.assertEqual(len(messages), 1)

    def test_battery_reader_prefers_utils_then_package(self):
        import types

        utils = types.ModuleType("robot_hat.utils")
        utils.get_battery_voltage = lambda: 7.9
        package = types.ModuleType("robot_hat")
        package.get_battery_voltage = lambda: 5.0
        with patch.dict("sys.modules", {"robot_hat": package, "robot_hat.utils": utils}):
            self.assertEqual(mission_cli._battery_reader(lambda m: None)(), 7.9)
        only_package = types.ModuleType("robot_hat")
        only_package.get_battery_voltage = lambda: 6.5
        with patch.dict("sys.modules", {"robot_hat": only_package, "robot_hat.utils": None}):
            self.assertEqual(mission_cli._battery_reader(lambda m: None)(), 6.5)

    def test_battery_reader_discards_implausible_voltages(self):
        import types

        for raw, expected in ((0.0, None), (4.99, None), (9.01, None), (float("nan"), None),
                              (5.0, 5.0), (7.4, 7.4), (9.0, 9.0)):
            utils = types.ModuleType("robot_hat.utils")
            utils.get_battery_voltage = lambda raw=raw: raw
            with patch.dict("sys.modules", {"robot_hat": None, "robot_hat.utils": utils}):
                with self.subTest(raw=raw):
                    self.assertEqual(mission_cli._battery_reader(lambda m: None)(), expected)

    def test_battery_reader_hung_read_times_out_and_disables(self):
        import threading
        import time
        import types

        release = threading.Event()
        calls = []

        def hung():
            calls.append(1)
            release.wait(5)
            return 7.5

        utils = types.ModuleType("robot_hat.utils")
        utils.get_battery_voltage = hung
        messages = []
        try:
            with patch.dict("sys.modules", {"robot_hat.utils": utils}),                     patch.object(mission_cli, "BATTERY_READ_TIMEOUT_S", 0.05):
                read = mission_cli._battery_reader(messages.append)
                start = time.monotonic()
                self.assertIsNone(read())
                self.assertLess(time.monotonic() - start, 1.0)
                self.assertIsNone(read())  # desactivada: no vuelve a llamar
            self.assertEqual(len(calls), 1)
            self.assertEqual(len(messages), 1)
        finally:
            release.set()

    def test_battery_reader_none_when_call_raises(self):
        import types

        def broken():
            raise OSError("i2c")

        utils = types.ModuleType("robot_hat.utils")
        utils.get_battery_voltage = broken
        messages = []
        with patch.dict("sys.modules", {"robot_hat": types.ModuleType("robot_hat"), "robot_hat.utils": utils}):
            read = mission_cli._battery_reader(messages.append)
            self.assertIsNone(read())
            self.assertIsNone(read())
        self.assertEqual(len(messages), 1)

    def test_options_reach_runner_and_key_a_acknowledges(self):
        captured = {}

        class FakeRunner:
            rounds_started = 1
            rounds_reported = 1

            def __init__(self, **kwargs):
                captured.update(kwargs)

            def confirm_next_round(self):
                return False

            def run(self):
                return "ROUTE_COMPLETED"

        class KeyboardStopSource:
            pass

        class FakePanel:
            address = ("0.0.0.0", 1)

            def start(self):
                pass

            def stop(self):
                pass

        def fake_sources(arbiter, **kwargs):
            captured["keys"] = kwargs["keyboard_options"]["action_keys"]
            return [KeyboardStopSource()]

        with tempfile.TemporaryDirectory() as tmp,                 patch.object(mission_cli, "_build_hooks", return_value=(object(), lambda: None)),                 patch.object(mission_cli, "MissionRunner", FakeRunner),                 patch.object(mission_cli, "start_stop_sources", fake_sources),                 patch("robotica.web_panel.build_panel", return_value=FakePanel()):
            code, _ = run_main([*CONFIRMED, "--api-reintento-s", "20", "--api-reintentos-min", "3",
                                "--bateria-baja-v", "7.4", "--telemetria-dir", tmp])
        config = captured["config"]
        self.assertEqual((code, config.api_retry_s, config.api_retry_window_s, config.battery_low_v),
                         (0, 20.0, 180.0, 7.4))
        self.assertIsNotNone(captured["recorder"])
        bus = captured["bus"]
        for key in ("a", "A"):
            self.assertFalse(captured["keys"][key]())  # nada que reconocer
            bus.expect_ack(True)
            self.assertTrue(captured["keys"][key]())
            self.assertTrue(bus.take_ack())


class SimulatedModeTests(unittest.TestCase):
    """--simulado: mismos hooks sobre el mundo simulado, sin robot_hat ni confirmaciones físicas."""

    def run_simulated(self, extra, *, runner_run=None, sources=None):
        captured = {}

        class FakeRunner:
            rounds_started = 1
            rounds_reported = 1

            def __init__(self, **kwargs):
                captured.update(kwargs)

            def confirm_next_round(self):
                return True

            def run(self):
                if runner_run is not None:
                    runner_run(captured)
                return "ROUTE_COMPLETED"

        class FakePanel:
            address = ("0.0.0.0", 1)

            def start(self):
                pass

            def stop(self):
                pass

        class KeyboardStopSource:
            pass

        def fake_sources(arbiter, **kwargs):
            captured["keys"] = kwargs["keyboard_options"]["action_keys"]
            return [KeyboardStopSource()] if sources is None else sources

        with tempfile.TemporaryDirectory() as tmp,                 patch.dict("sys.modules", {"robot_hat": None, "robot_hat.utils": None}),                 patch.object(mission_cli, "MissionRunner", FakeRunner),                 patch.object(mission_cli, "start_stop_sources", fake_sources),                 patch("robotica.web_panel.build_panel", return_value=FakePanel()) as build_panel:
            captured["tmp"] = tmp
            code, out = run_main(["--simulado", "--run-dir", tmp, *extra])
            captured["panel_call"] = build_panel.call_args
            captured["files"] = sorted(os.listdir(tmp))
        return code, out, captured

    def test_builds_hooks_without_importing_robot_hat_or_confirmations(self):
        from robotica.contracts import ObservationQuality

        def inspect(captured):
            hooks = captured["hooks"]
            obs = hooks.read_distance()
            captured["obs"] = (obs.quality, obs.value)
            hooks.drive.drive_forward(0.3)
            hooks.drive.stop()
            captured["battery"] = hooks.read_battery()
            photo = hooks.capture_photo()
            captured["photo_ok"] = photo.is_file() and photo.parent == Path(captured["tmp"]) / "fotos"
            captured["supervisor"] = hooks.supervisor_ready()
            captured["armed"] = hooks.set_armed(True)

        code, _, captured = self.run_simulated([], runner_run=inspect)
        self.assertEqual(code, 0)
        config = captured["config"]
        self.assertFalse(config.require_supervisor)
        self.assertIs(captured["obs"][0], ObservationQuality.VALID)
        self.assertAlmostEqual(captured["obs"][1], 100.0, delta=0.6)
        self.assertEqual(captured["battery"], 8.1)
        self.assertTrue(captured["photo_ok"])
        self.assertEqual(captured["supervisor"], (True, "SIMULADO"))
        self.assertIn("ctl", captured["files"])

    def test_snapshots_are_marked_simulated_only_in_simulation(self):
        code, _, captured = self.run_simulated([])
        self.assertTrue(captured["bus"].latest()["simulated"])
        captured["bus"].publish({"mission_phase": "ACTIVE"})
        self.assertIs(captured["bus"].latest()["simulated"], True)

    def test_real_mode_snapshots_do_not_carry_the_flag(self):
        captured = {}

        class FakeRunner:
            rounds_started = rounds_reported = 1

            def __init__(self, **kwargs):
                captured.update(kwargs)

            def confirm_next_round(self):
                return False

            def run(self):
                return "ROUTE_COMPLETED"

        class FakePanel:
            address = ("0.0.0.0", 1)

            def start(self):
                pass

            def stop(self):
                pass

        with tempfile.TemporaryDirectory() as tmp,                 patch.object(mission_cli, "_build_hooks", return_value=(object(), lambda: None)),                 patch.object(mission_cli, "MissionRunner", FakeRunner),                 patch.object(mission_cli, "start_stop_sources", return_value=[]),                 patch("robotica.web_panel.build_panel", return_value=FakePanel()):
            code, _ = run_main([*CONFIRMED, "--telemetria-dir", tmp])
        self.assertEqual(code, 0)
        self.assertNotIn("simulated", captured["bus"].latest())
        self.assertTrue(captured["config"].require_supervisor)

    def test_real_mode_still_requires_ultrasound_and_confirmations(self):
        with self.assertRaises(SystemExit), patch("sys.stderr", io.StringIO()):
            mission_cli.main(["--modo", "esperar"])
        code, out = run_main(["--ultrasonido", "D2:D3"])
        self.assertEqual((code, json.loads(out)["reason"]), (2, "SUPERVISED_PHYSICAL_CONFIRMATION_REQUIRED"))

    def test_real_mode_hooks_still_use_the_hat_backends(self):
        args = mission_cli._parser().parse_args(CONFIRMED)
        self.assertFalse(args.simulado)
        with patch.object(mission_cli, "_build_simulated_hooks") as simulated,                 patch("robotica.heartbeat.HeartbeatWriter"), patch.object(mission_cli, "_distance_reader"),                 patch.object(mission_cli, "_motion"), patch.object(mission_cli, "_steering"):
            mission_cli._build_hooks(args, mission_cli._SystemdNotifier())
        simulated.assert_not_called()

    def test_line_mode_writes_the_simulated_calibration_and_validates(self):
        from robotica.grayscale_calibration import load_calibration

        def check(captured):
            self.assertIsNotNone(captured["hooks"].read_grayscale)
            self.assertIsNotNone(captured["policy_factory"])
            captured["policy_factory"]()
            calibration = Path(captured["tmp"]) / "calibracion_grises_sim.json"
            captured["has_mark"] = load_calibration(calibration).has_mark

        code, out, captured = self.run_simulated(["--modo", "linea", "--sim-caja-cm", "0"], runner_run=check)
        self.assertEqual(code, 0, out)
        self.assertIn("calibracion_grises_sim.json", captured["files"])
        self.assertTrue(captured["has_mark"])

    def test_line_tuning_options_reach_the_policy_and_the_autonomy(self):
        def check(captured):
            policy = captured["policy_factory"]()
            captured["kp"] = policy._line.config.kp_deg
            captured["kd"] = policy._line.config.kd_deg_s
            captured["cruise"] = captured["autonomy"].cruise_speed
            captured["recover"] = policy._recover_s

        extra = ["--modo", "linea", "--sim-caja-cm", "0", "--linea-kp", "30", "--linea-kd", "0",
                 "--linea-velocidad", "0.22", "--recuperar-linea", "--recuperar-linea-s", "2"]
        code, out, captured = self.run_simulated(extra, runner_run=check)
        self.assertEqual(code, 0, out)
        self.assertEqual((captured["kp"], captured["kd"], captured["cruise"], captured["recover"]),
                         (30.0, 0.0, 0.22, 2.0))

    def test_line_tuning_defaults_keep_current_behaviour(self):
        def check(captured):
            policy = captured["policy_factory"]()
            captured["values"] = (policy._line.config.kp_deg, captured["autonomy"].cruise_speed, policy._recover_s)

        code, out, captured = self.run_simulated(["--modo", "linea", "--sim-caja-cm", "0", "--recuperar-linea"],
                                                 runner_run=check)
        self.assertEqual(code, 0, out)
        self.assertEqual(captured["values"], (22.0, 0.30, 1.5))
        code, out, captured = self.run_simulated(["--modo", "linea", "--sim-caja-cm", "0"], runner_run=check)
        self.assertEqual(captured["values"], (22.0, 0.30, 0.0))

    def test_line_tuning_options_require_line_mode(self):
        for extra in (["--linea-kp", "20"], ["--linea-kd", "0"], ["--linea-velocidad", "0.25"],
                      ["--recuperar-linea"]):
            with self.subTest(extra=extra), patch("sys.stderr", io.StringIO()):
                code, out, _ = self.run_simulated(extra)
                self.assertEqual((code, json.loads(out)["reason"]), (2, "LINE_TUNING_REQUIRES_LINE_MODE"))

    def test_recover_seconds_need_recover_option(self):
        with patch("sys.stderr", io.StringIO()):
            code, out, _ = self.run_simulated(["--modo", "linea", "--recuperar-linea-s", "2"])
        self.assertEqual((code, json.loads(out)["reason"]), (2, "RECOVER_LINE_S_REQUIRES_RECOVER_LINE"))

    def test_recover_line_rejects_duration_over_30_s(self):
        with patch("sys.stderr", io.StringIO()):
            code, out, _ = self.run_simulated(["--modo", "linea", "--recuperar-linea", "--duracion-s", "31"])
        self.assertEqual((code, json.loads(out)["reason"]), (2, "RECOVER_LINE_MAX_DURATION_30_S"))

    def test_line_tuning_ranges_are_validated(self):
        for extra in (["--linea-kp", "0"], ["--linea-kp", "101"], ["--linea-kd", "-1"], ["--linea-kd", "21"],
                      ["--linea-velocidad", "0.1"], ["--linea-velocidad", "0.5"], ["--linea-kp", "nan"],
                      ["--recuperar-linea-s", "3.1"], ["--recuperar-linea-s", "0"]):
            with self.subTest(extra=extra), self.assertRaises(SystemExit), patch("sys.stderr", io.StringIO()):
                mission_cli.main(["--simulado", "--modo", "linea", *extra])

    def test_simulated_options_are_validated(self):
        for extra in (["--sim-acelerar", "11"], ["--sim-cm-s", "0"], ["--sim-ia", "siempre"],
                      ["--sim-retirar-caja-s", "-1"]):
            with self.subTest(extra=extra), self.assertRaises(SystemExit), patch("sys.stderr", io.StringIO()):
                mission_cli.main(["--simulado", *extra])

    def test_station_by_obstacle_rules_still_apply_in_simulation(self):
        code, out, _ = self.run_simulated(["--modo", "linea", "--estacion-por-obstaculo", "3"])
        self.assertEqual((code, json.loads(out)["reason"]), (2, "STATION_BY_OBSTACLE_REQUIRES_WAIT_MODE"))

    def test_round_confirmation_key_resets_the_simulated_world(self):
        def move_then_confirm(captured):
            world = captured["hooks"].drive
            world.drive_forward(0.3)
            time.sleep(0.05)
            world.stop()
            captured["moved"] = world.travelled_cm
            captured["confirmed"] = captured["keys"]["r"]()
            captured["after"] = world.sensor_xy()

        code, _, captured = self.run_simulated(["--rondas", "2"], runner_run=move_then_confirm)
        self.assertEqual(code, 0)
        self.assertGreater(captured["moved"], 0.0)
        self.assertTrue(captured["confirmed"])
        self.assertEqual(captured["after"], (0.0, 0.0))


class TelemetrySecretsTests(unittest.TestCase):
    def test_includes_panel_token_and_api_key(self):
        env = {mission_cli.TOKEN_ENV: " token-del-panel ", "UAX_API_KEY": "clave-api"}
        with patch.dict(os.environ, env):
            self.assertEqual(mission_cli._telemetry_secrets(), ["token-del-panel", "clave-api"])

    def test_missing_api_key_is_skipped(self):
        with patch.dict(os.environ, {mission_cli.TOKEN_ENV: "t"}):
            os.environ.pop("UAX_API_KEY", None)
            self.assertEqual(mission_cli._telemetry_secrets(), ["t"])



class SimulationGuardTests(unittest.TestCase):
    def test_simulation_rejects_real_run_dir_and_hat_button(self):
        parser = mission_cli._parser()
        args = parser.parse_args(["--simulado", "--run-dir", "/run/uax-robot"])
        self.assertEqual(mission_cli._simulation_guard(args), "SIMULATION_CANNOT_USE_REAL_RUN_DIR")
        args = parser.parse_args(["--simulado", "--parada-boton-hat"])
        self.assertEqual(mission_cli._simulation_guard(args), "SIMULATION_CANNOT_USE_HAT_BUTTON")
        args = parser.parse_args(["--simulado"])
        self.assertIsNone(mission_cli._simulation_guard(args))


class SilentFailureMessagesTests(unittest.TestCase):
    def run_err(self, argv, **patches):
        err = io.StringIO()
        with redirect_stderr(err):
            code, out = run_main(argv)
        return code, out, err.getvalue()

    def test_rondas_keyboard_abort_explains_in_stderr(self):
        code, out, err = self.run_err([*CONFIRMED, "--rondas", "2", "--sin-parada-teclado"])
        self.assertEqual((code, json.loads(out)["reason"]), (2, "RONDAS_REQUIRE_KEYBOARD"))
        self.assertIn("hace falta el teclado", err)

    def test_inactive_keyboard_prints_visible_warning_and_rondas_explanation(self):
        class Panel:
            address = ("0.0.0.0", 1)

            def start(self):
                raise AssertionError("no debe arrancar")

            def stop(self):
                pass

        with patch.object(mission_cli, "_build_hooks", return_value=(object(), lambda: None)),                 patch.object(mission_cli, "MissionRunner", lambda **kw: object()),                 patch.object(mission_cli, "start_stop_sources", return_value=[]),                 patch("robotica.web_panel.build_panel", return_value=Panel()):
            code, out, err = self.run_err([*CONFIRMED, "--rondas", "2"])
        self.assertEqual(code, 2)
        self.assertIn("TECLADO NO ACTIVO: ESPACIO/P/S, R y A no funcionan. Ejecuta la misión desde una "
                      "terminal SSH normal (no con nohup, cron ni tuberías de entrada)", err)
        self.assertIn("hace falta el teclado", err)

    def test_port_in_use_exits_2_without_traceback(self):
        with socket.socket() as busy:
            busy.bind(("127.0.0.1", 0))
            busy.listen(1)
            port = busy.getsockname()[1]
            with patch.object(mission_cli, "_build_hooks", return_value=(object(), lambda: None)):
                code, out, err = self.run_err([*CONFIRMED, "--panel-host", "127.0.0.1",
                                               "--panel-puerto", str(port), "--sin-parada-teclado",
                                               "--sin-supervisor-autorizado-por", "Profe"])
        self.assertEqual((code, json.loads(out)["reason"]), (2, "PANEL_PORT_IN_USE"))
        self.assertIn(f"PUERTO {port} OCUPADO: otra misión sigue abierta (pkill -f mission_cli) "
                      "o usa --panel-puerto", err)

    def test_api_config_missing_names_the_variables_without_key(self):
        env = {"UAX_API_KEY": "clave-secreta-123"}
        with patch.dict(os.environ, env, clear=False):
            for name in ("UAX_API_PROVIDER", "UAX_API_MODEL"):
                os.environ.pop(name, None)
            err = io.StringIO()
            with redirect_stderr(err):
                reason = mission_cli._check_api_config()
        self.assertEqual(reason, "API_CONFIG_INVALID")
        self.assertIn("UAX_API_PROVIDER", err.getvalue())
        self.assertNotIn("clave-secreta-123", err.getvalue())

    def test_api_not_configured_lists_all_missing(self):
        with patch.dict(os.environ, {}, clear=False):
            for name in ("UAX_API_PROVIDER", "UAX_API_MODEL", "UAX_API_KEY"):
                os.environ.pop(name, None)
            err = io.StringIO()
            with redirect_stderr(err):
                reason = mission_cli._check_api_config()
        self.assertEqual(reason, "API_NOT_CONFIGURED")
        self.assertIn("--api-externa necesita UAX_API_PROVIDER, UAX_API_MODEL y UAX_API_KEY "
                      "(falta: UAX_API_PROVIDER, UAX_API_MODEL, UAX_API_KEY)", err.getvalue())

    def test_model_not_loadable_reason_and_hint(self):
        with tempfile.TemporaryDirectory() as tmp:
            err = io.StringIO()
            with redirect_stderr(err):
                reason = mission_cli._check_model(Path(tmp))
        self.assertTrue(reason.startswith("LOCAL_MODEL_NOT_LOADABLE:ModelUnavailableError: "), reason)
        self.assertIn("Modelo no cargable: ModelUnavailableError", err.getvalue())
        self.assertIn("UAX_PYTHON=~/uax-venv/bin/python", err.getvalue())

    def test_photo_capturer_raises_with_cause_so_inspection_records_it(self):
        from robotica.dataset_capture import CaptureError

        with tempfile.TemporaryDirectory() as tmp,                 patch("robotica.dataset_capture.capture_jpeg", side_effect=CaptureError("Pipeline handler in use")):
            capture = mission_cli._photo_capturer(Path(tmp))
            err = io.StringIO()
            with redirect_stderr(err), self.assertRaises(CaptureError):
                capture()
        self.assertIn("captura fallida: CaptureError: Pipeline handler in use", err.getvalue())



class WasteMapWiringTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)

    def args(self, *extra):
        return mission_cli._parser().parse_args(
            ["--simulado", "--incidencias", str(self.dir / "inc.jsonl"), *extra])

    def record(self, logger, station="BAHIA-1"):
        from datetime import datetime, timezone

        return logger(decision="INCIDENCIA", confidence=0.8, reason="WASTE_DETECTED", station_id=station,
                      now=datetime(2026, 12, 1, tzinfo=timezone.utc), category="metal")

    def test_live_pose_wins(self):
        logger = mission_cli._incident_logger(self.args(), lambda: {"x_cm": 5, "y_cm": 6, "source": "odometria"})
        self.assertEqual(self.record(logger).incident.position["source"], "odometria")

    def test_without_pose_uses_the_bay_position(self):
        result = self.record(mission_cli._incident_logger(self.args(), None))
        self.assertEqual(result.incident.position["source"], "bahia")
        self.assertAlmostEqual(result.incident.position["x_cm"], 137.0, delta=0.1)

    def test_failing_pose_falls_back_to_the_bay(self):
        def boom():
            raise OSError("sin odometría")

        result = self.record(mission_cli._incident_logger(self.args(), boom))
        self.assertEqual(result.incident.position["source"], "bahia")

    def test_unknown_bay_has_no_position(self):
        result = self.record(mission_cli._incident_logger(self.args(), None), station="OTRA")
        self.assertTrue(result.ok)
        self.assertIsNone(result.incident.position)

    def test_custom_and_invalid_track(self):
        good = self.dir / "pista.json"
        good.write_text(json.dumps({"tramos": [{"tipo": "recta", "cm": 300}], "bahias": [{"id": "BAHIA-1", "cm": 250}]}))
        result = self.record(mission_cli._incident_logger(self.args("--pista", str(good)), None))
        self.assertEqual(result.incident.position["x_cm"], 250.0)
        bad = self.dir / "mala.json"
        bad.write_text("{no es json")
        with patch.object(mission_cli, "_log") as log:
            self.assertIsNone(mission_cli._track(self.args("--pista", str(bad))))
        self.assertIn("pista no válida", log.call_args[0][0])
        source = mission_cli._waste_map(self.args("--pista", str(bad)))
        self.assertIsNone(source.track_payload()["pista"])


class RampOptionTests(unittest.TestCase):
    def validate(self, *extra):
        args = mission_cli._parser().parse_args(["--simulado", *extra])
        return mission_cli._validate(args)

    def test_ramp_only_in_wait_mode_and_with_time_to_confirm(self):
        self.assertEqual(self.validate("--rampa", "--modo", "sortear", "--servo-verificado"),
                         "RAMP_REQUIRES_WAIT_MODE")
        self.assertEqual(self.validate("--rampa", "--estacion-por-obstaculo", "3"),
                         "RAMP_NEEDS_STATION_BY_OBSTACLE_AT_LEAST_10_S")
        self.assertNotIn("RAMP", str(self.validate("--rampa", "--estacion-por-obstaculo", "10")))

    def test_real_robot_requires_bench_test(self):
        args = mission_cli._parser().parse_args(["--rampa"])
        self.assertEqual(mission_cli._check_ramp(args), "RAMP_REQUIRES_BENCH_TEST")
        args = mission_cli._parser().parse_args(["--rampa", "--rampa-probada-en-banco"])
        self.assertIsNone(mission_cli._check_ramp(args))

    def test_ramp_config_from_options(self):
        args = mission_cli._parser().parse_args(["--simulado", "--rampa", "--rampa-potencia", "0.5",
                                                 "--rampa-max-s", "2", "--rampa-parada-cm", "12"])
        config = mission_cli._ramp_config(args)
        self.assertEqual((config.speed, config.max_s, config.stop_cm), (0.5, 2.0, 12.0))
        self.assertIsNone(mission_cli._ramp_config(mission_cli._parser().parse_args(["--simulado"])))
        with patch("sys.stderr"), self.assertRaises(SystemExit):
            mission_cli._parser().parse_args(["--rampa-potencia", "0.6"])


class DurationLimitTests(unittest.TestCase):
    def test_more_than_30_s_only_in_line_mode(self):
        parser = mission_cli._parser()
        args = parser.parse_args(["--simulado", "--duracion-s", "45"])
        self.assertEqual(mission_cli._validate(args), "DURATION_MAX_30_S_EXCEPT_LINE_MODE")
        args = parser.parse_args(["--simulado", "--duracion-s", "30"])
        self.assertNotEqual(mission_cli._validate(args), "DURATION_MAX_30_S_EXCEPT_LINE_MODE")
        with self.assertRaises(SystemExit):
            with patch("sys.stderr"):
                parser.parse_args(["--simulado", "--duracion-s", "61"])



class SpeedAndStopDistanceTests(unittest.TestCase):
    def test_default_speed_and_stop_distance_unchanged(self):
        args = mission_cli._parser().parse_args(["--simulado"])
        config = mission_cli._autonomy(args)
        self.assertEqual((config.cruise_speed, config.stop_cm), (0.30, 25.0))

    def test_faster_speed_stops_earlier_and_keeps_order(self):
        args = mission_cli._parser().parse_args(["--simulado", "--velocidad", "0.7"])
        config = mission_cli._autonomy(args)
        self.assertEqual(config.cruise_speed, 0.7)
        self.assertEqual(config.stop_cm, 55.0)
        self.assertLess(config.stop_cm, config.avoid_cm)
        self.assertLess(config.avoid_cm, config.clear_cm)

    def test_explicit_stop_distance_wins_and_speed_is_capped(self):
        args = mission_cli._parser().parse_args(["--simulado", "--velocidad", "0.6", "--umbral-parada-cm", "40"])
        self.assertEqual(mission_cli._autonomy(args).stop_cm, 40.0)
        with self.assertRaises(SystemExit), patch("sys.stderr"):
            mission_cli._parser().parse_args(["--simulado", "--velocidad", "0.8"])



class PatrolOptionTests(unittest.TestCase):
    def args(self, *extra):
        return mission_cli._parser().parse_args(["--simulado", *extra])

    def test_patrol_only_in_line_mode_and_options_need_patrol(self):
        self.assertEqual(mission_cli._validate(self.args("--patrulla", "3")), "PATROL_REQUIRES_LINE_MODE")
        self.assertEqual(mission_cli._validate(self.args("--modo", "linea", "--servo-verificado", "--volver-salida")),
                         "PATROL_OPTION_WITHOUT_PATROL")
        self.assertEqual(mission_cli._validate(self.args("--modo", "linea", "--servo-verificado",
                                                         "--patrulla-esperar-revision")),
                         "PATROL_OPTION_WITHOUT_PATROL")
        for bad in ("0", "10"):
            with self.subTest(bays=bad), self.assertRaises(SystemExit), \
                    patch("sys.stderr"):
                self.args("--modo", "linea", "--patrulla", bad)

    def test_patrol_config_from_args(self):
        self.assertIsNone(mission_cli._patrol_config(self.args("--modo", "linea")))
        config = mission_cli._patrol_config(self.args(
            "--modo", "linea", "--patrulla", "3", "--volver-salida", "--patrulla-hueco-s", "1.5",
            "--patrulla-max-s", "240", "--patrulla-esperar-revision"))
        self.assertEqual((config.bays, config.return_to_exit, config.min_gap_s, config.max_total_s,
                          config.wait_ack_on_incident), (3, True, 1.5, 240.0, True))

    def test_simulated_track_has_one_mark_per_bay_and_the_map_matches(self):
        args = self.args("--modo", "linea", "--patrulla", "3", "--volver-salida")
        track = mission_cli._sim_track(args)
        self.assertEqual(len(track.mark_along_cm), 4)
        plan = mission_cli._track(args)
        ids = [bay["id"] for bay in plan.to_dict()["bahias"]]
        self.assertEqual(ids, ["BAHIA-1", "BAHIA-2", "BAHIA-3", "SALIDA"])
        self.assertIsNotNone(plan.bay_pose("BAHIA-2"))

    def test_default_simulated_track_matches_the_default_map(self):
        from robotica.simulation import Track
        from robotica.track_map import DEFAULT_TRACK

        plan = Track().to_map_dict()
        self.assertAlmostEqual(plan["bahias"][0]["cm"], DEFAULT_TRACK["bahias"][0]["cm"], places=1)
        self.assertEqual(plan["tramos"][1]["grados"], DEFAULT_TRACK["tramos"][1]["grados"])

    def test_real_track_without_patrol_bays_warns(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "pista.json"
            path.write_text(json.dumps({"tramos": [{"tipo": "recta", "cm": 300}],
                                        "bahias": [{"id": "BAHIA-1", "cm": 100}]}))
            with patch.object(mission_cli, "_log") as log:
                mission_cli._track(self.args("--modo", "linea", "--patrulla", "3", "--pista", str(path)))
        self.assertIn("BAHIA-2, BAHIA-3", log.call_args[0][0])


if __name__ == "__main__":
    unittest.main()
