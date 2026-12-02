"""Opciones --vigilancia-camara y afines: validación, montaje y adaptador del clasificador."""

from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from robotica import mission_cli
from robotica.camera_grabber import Frame
from robotica.floor_classifier import FloorClassifierError, frame_classifier
from robotica.floor_hazard import HazardCalibrationError
from robotica.floor_watch import FloorWatch
from robotica.mission_floor import make_cliff_detector
from robotica.mission_floor_cli import build_floor, check_floor
from robotica.simulation import SimConfig, SimWorld, write_sim_calibration
from robotica.waste_classes import CLEAN_CLASS

from test_mission_cli import CONFIRMED, run_main

PINS = ["--pan-pin", "P0", "--tilt-pin", "P2", "--camara-verificada"]
MODEL = ["--modelo-dir", "models/x"]


def parse(argv):
    return mission_cli._parser().parse_args(argv)


def validate(argv):
    with patch.dict(os.environ, {mission_cli.TOKEN_ENV: "clave-de-prueba-suficientemente-larga"}):
        return mission_cli._validate(parse(argv))


class FloorOptionsTests(unittest.TestCase):
    def test_defaults_leave_everything_off(self):
        args = parse(CONFIRMED)
        self.assertEqual((args.vigilancia_camara, args.precipicio_grises), ("off", "off"))
        self.assertEqual((args.tilt_suelo, args.barrido_pan, args.umbral_residuo_ruta,
                          args.confirmaciones_residuo, args.vigilancia_gracia_s), (-30.0, 30.0, 0.75, 2, 2.0))
        self.assertIsNone(args.pan_pin)
        self.assertIsNone(validate(CONFIRMED))

    def test_off_builds_nothing(self):
        setup = build_floor(parse(CONFIRMED), None, lambda text: None)
        self.assertEqual((setup.watch, setup.cliff, setup.config), (None, None, None))

    def test_real_watch_needs_pins_verification_and_model(self):
        base = [*CONFIRMED, "--vigilancia-camara", "avisar"]
        self.assertEqual(validate(base), "FLOOR_WATCH_REQUIRES_PAN_AND_TILT_PINS")
        self.assertEqual(validate([*base, "--pan-pin", "P0", "--tilt-pin", "P2"]),
                         "CAMERA_PINS_REQUIRE_CAMERA_VERIFIED")
        self.assertEqual(validate([*base, *PINS]), "FLOOR_WATCH_REQUIRES_LOCAL_MODEL")
        with patch("robotica.mission_cli._check_model", return_value=None):
            self.assertIsNone(validate([*base, *PINS, *MODEL]))

    def test_rejects_steering_pin_and_equal_pins(self):
        base = [*CONFIRMED, "--vigilancia-camara", "observar", "--camara-verificada", *MODEL]
        self.assertEqual(validate([*base, "--pan-pin", "P1", "--tilt-pin", "P2"]), "CAMERA_PIN_IS_STEERING")
        self.assertEqual(validate([*base, "--pan-pin", "P0", "--tilt-pin", "P1"]), "CAMERA_PIN_IS_STEERING")
        self.assertEqual(validate([*base, "--pan-pin", "P2", "--tilt-pin", "P2"]), "CAMERA_PINS_MUST_DIFFER")
        self.assertEqual(validate([*base, "--pan-pin", "P0", "--tilt-pin", "P2", "--servo-direccion", "P2"]),
                         "CAMERA_PIN_IS_STEERING")

    def test_pins_without_watch_are_rejected(self):
        self.assertEqual(validate([*CONFIRMED, *PINS]), "CAMERA_PINS_REQUIRE_FLOOR_WATCH")

    def test_invalid_values_are_refused_by_the_parser(self):
        for argv in (["--pan-pin", "P12"], ["--pan-pin", "A0"], ["--tilt-suelo", "-60"], ["--barrido-pan", "50"],
                    ["--umbral-residuo-ruta", "0.2"], ["--confirmaciones-residuo", "0"],
                    ["--vigilancia-gracia-s", "0"], ["--vigilancia-camara", "si"], ["--precipicio-grises", "si"]):
            with self.subTest(argv=argv), self.assertRaises(SystemExit), patch("sys.stderr"):
                parse([*CONFIRMED, *argv])

    def test_main_rejects_with_exit_code_2(self):
        code, out = run_main([*CONFIRMED, "--vigilancia-camara", "exigir"])
        self.assertEqual((code, json.loads(out)["reason"]), (2, "FLOOR_WATCH_REQUIRES_PAN_AND_TILT_PINS"))

    def test_simulated_watch_uses_null_servo_and_sim_camera(self):
        from robotica.camera_servo import NullCameraServo
        from robotica.simulation import SimFloorGrabber

        args = parse(["--simulado", "--vigilancia-camara", "exigir", "--barrido-pan", "10", "--tilt-suelo", "-20"])
        self.assertIsNone(check_floor(args))
        setup = build_floor(args, SimWorld(SimConfig()), lambda text: None)
        self.assertIsInstance(setup.watch, FloorWatch)
        self.assertIsInstance(setup.watch._servo, NullCameraServo)
        self.assertIsInstance(setup.watch._grabber, SimFloorGrabber)
        self.assertEqual(setup.watch._pattern.config.pan_positions, (-10.0, 0.0, 10.0, 0.0))
        self.assertEqual(setup.watch._pattern.config.tilt_deg, -20.0)
        self.assertEqual((setup.config.mode, setup.config.cliff_mode, setup.config.grace_s), ("exigir", "off", 2.0))
        self.assertIsNone(setup.cliff)

    def test_cliff_is_built_in_line_mode_and_independent_of_the_camera(self):
        with tempfile.TemporaryDirectory() as tmp:
            calibration = Path(tmp) / "c.json"
            write_sim_calibration(calibration)
            args = parse(["--simulado", "--modo", "linea", "--calibracion-grises", str(calibration),
                          "--precipicio-grises", "parar"])
            logs: list[str] = []
            setup = build_floor(args, SimWorld(SimConfig()), logs.append)
        self.assertIsNotNone(setup.cliff)
        self.assertIsNone(setup.watch)
        self.assertEqual((setup.config.mode, setup.config.cliff_mode), ("off", "parar"))
        self.assertTrue(any("precipicio" in line for line in logs))

    def test_cliff_degrades_to_off_with_a_clear_warning(self):
        logs: list[str] = []
        args = parse(["--simulado", "--precipicio-grises", "parar"])  # modo esperar: sin calibración
        setup = build_floor(args, SimWorld(SimConfig()), logs.append)
        self.assertEqual((setup.cliff, setup.config), (None, None))
        self.assertTrue(any("AVISO" in line and "--precipicio-grises" in line for line in logs), logs)

    def test_cliff_with_unusable_calibration_is_not_fatal(self):
        with tempfile.TemporaryDirectory() as tmp:
            calibration = write_sim_calibration(Path(tmp) / "c.json")
        with patch("robotica.mission_floor.CliffDetector.from_calibration",
                   side_effect=HazardCalibrationError("no separa")):
            detector, message = make_cliff_detector(calibration)
        self.assertEqual((detector, message), (None, "no separa"))

    def test_sim_options_reach_the_world(self):
        args = parse(["--simulado", "--sim-hueco-cm", "40", "--sim-hueco-cm", "90", "--sim-residuo-ruta-cm", "20",
                      "--sim-fallo-camara-s", "5"])
        self.assertEqual((args.sim_hueco_cm, args.sim_residuo_ruta_cm, args.sim_fallo_camara_s),
                         ([40.0, 90.0], [20.0], 5.0))
        self.assertIsNone(parse(["--simulado"]).sim_hueco_cm)


class FrameClassifierTests(unittest.TestCase):
    FRAME = Frame(2, 2, bytes(12))

    def test_classifies_through_a_temp_jpeg_that_is_always_removed(self):
        seen: list[Path] = []

        class Result:
            scores = {"plastico": 0.8, CLEAN_CLASS: 0.2}

        def fake_classify(model_dir, path, **kw):
            seen.append(Path(path))
            self.assertTrue(Path(path).exists())
            self.assertEqual(kw["dark_threshold"], 0)
            return Result()

        classify = frame_classifier("models/x", classify_photo=fake_classify,
                                    encoder=lambda frame, target: target.write_bytes(b"jpeg"))
        result = classify(self.FRAME)
        self.assertEqual((result.category, result.confidence), ("plastico", 0.8))
        self.assertFalse(seen[0].exists())

    def test_empty_scores_raise_and_temp_is_removed(self):
        seen: list[Path] = []

        def failing(model_dir, path, **kw):
            seen.append(Path(path))
            return type("R", (), {"scores": {}, "reason": "MODEL_MISSING"})()

        classify = frame_classifier("m", classify_photo=failing, encoder=lambda f, t: t.write_bytes(b"x"))
        with self.assertRaises(FloorClassifierError):
            classify(self.FRAME)
        self.assertFalse(seen[0].exists())

    def test_encoder_failure_removes_the_temp_file(self):
        created: list[Path] = []

        def encoder(frame, target):
            created.append(Path(target))
            raise OSError("disco")

        with self.assertRaises(OSError):
            frame_classifier("m", classify_photo=lambda *a, **k: None, encoder=encoder)(self.FRAME)
        self.assertFalse(created[0].exists())

    def test_legacy_ok_label_counts_as_clean(self):
        class Result:
            scores = {"ok": 0.9, "incidencia": 0.1}

        classify = frame_classifier("m", classify_photo=lambda *a, **k: Result(),
                                    encoder=lambda f, t: t.write_bytes(b"x"))
        self.assertEqual(classify(self.FRAME).category, CLEAN_CLASS)


if __name__ == "__main__":
    unittest.main()
