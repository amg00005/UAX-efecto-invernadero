from __future__ import annotations

import ast
from pathlib import Path
import types
import unittest

from robotica.robot_hat_motion_backend import RobotHatV4MotionBackend


class RobotHatMotionBackendTests(unittest.TestCase):
    def test_import_and_construction_do_not_load_sdk(self):
        imports: list[str] = []

        def loader():
            imports.append("loaded")
            return object()

        backend = RobotHatV4MotionBackend(sdk_loader=loader)
        self.assertEqual(imports, [])
        self.assertEqual(backend.configuration.left_pwm, "P12")
        self.assertEqual(backend.configuration.right_pwm, "P13")

    def test_forward_uses_observed_channels_and_polarities(self):
        events: list[tuple[str, object]] = []

        class FakeMotor:
            def __init__(self, pwm, pin):
                self.label = (pwm, pin)

            def speed(self, value):
                events.append(("speed", (self.label, value)))

        sdk = types.SimpleNamespace(
            Motor=FakeMotor,
            PWM=lambda channel: f"pwm:{channel}",
            Pin=lambda pin: f"pin:{pin}",
        )
        backend = RobotHatV4MotionBackend(sdk_loader=lambda: sdk)

        backend.drive_forward(0.30)
        backend.stop()

        self.assertEqual(events, [
            ("speed", (("pwm:P12", "pin:D5"), 30.0)),
            ("speed", (("pwm:P13", "pin:D4"), -30.0)),
            ("speed", (("pwm:P12", "pin:D5"), 0)),
            ("speed", (("pwm:P13", "pin:D4"), 0)),
        ])

    def test_left_turn_reverses_the_observed_forward_polarities(self):
        events: list[tuple[str, object]] = []

        class FakeMotor:
            def __init__(self, pwm, pin):
                self.label = (pwm, pin)

            def speed(self, value):
                events.append(("speed", (self.label, value)))

        sdk = types.SimpleNamespace(
            Motor=FakeMotor,
            PWM=lambda channel: f"pwm:{channel}",
            Pin=lambda pin: f"pin:{pin}",
        )
        backend = RobotHatV4MotionBackend(sdk_loader=lambda: sdk)

        backend.drive_turn("LEFT", 0.10)
        backend.stop()

        self.assertEqual(events, [
            ("speed", (("pwm:P12", "pin:D5"), -10.0)),
            ("speed", (("pwm:P13", "pin:D4"), -10.0)),
            ("speed", (("pwm:P12", "pin:D5"), 0)),
            ("speed", (("pwm:P13", "pin:D4"), 0)),
        ])

    def test_right_turn_moves_left_forward_and_right_backward(self):
        events: list[tuple[str, object]] = []

        class FakeMotor:
            def __init__(self, pwm, pin):
                self.label = (pwm, pin)

            def speed(self, value):
                events.append(("speed", (self.label, value)))

        sdk = types.SimpleNamespace(
            Motor=FakeMotor,
            PWM=lambda channel: f"pwm:{channel}",
            Pin=lambda pin: f"pin:{pin}",
        )
        backend = RobotHatV4MotionBackend(sdk_loader=lambda: sdk)

        backend.drive_turn("RIGHT", 0.10)

        self.assertEqual(events, [
            ("speed", (("pwm:P12", "pin:D5"), 10.0)),
            ("speed", (("pwm:P13", "pin:D4"), 10.0)),
        ])

    def test_stop_attempts_both_channels_after_first_failure(self):
        events: list[tuple[str, object]] = []

        class FakeMotor:
            index = 0

            def __init__(self, pwm, pin):
                self.index = FakeMotor.index
                FakeMotor.index += 1

            def speed(self, value):
                events.append((str(self.index), value))
                if self.index == 0 and value == 0:
                    raise RuntimeError("left stop failed")

        sdk = types.SimpleNamespace(Motor=FakeMotor, PWM=lambda value: value, Pin=lambda value: value)
        backend = RobotHatV4MotionBackend(sdk_loader=lambda: sdk)
        backend._motors()
        events.clear()

        with self.assertRaises(RuntimeError):
            backend.stop()
        self.assertEqual(events, [("0", 0), ("1", 0)])

    def test_second_motor_creation_failure_stops_the_first_created_motor(self):
        events: list[tuple[str, object]] = []

        class FakeMotor:
            calls = 0

            def __init__(self, pwm, pin):
                self.index = FakeMotor.calls
                FakeMotor.calls += 1
                if self.index == 1:
                    raise RuntimeError("right motor creation failed")

            def speed(self, value):
                events.append(("left", value))

        sdk = types.SimpleNamespace(Motor=FakeMotor, PWM=lambda value: value, Pin=lambda value: value)
        backend = RobotHatV4MotionBackend(sdk_loader=lambda: sdk)

        with self.assertRaises(RuntimeError):
            backend.drive_forward(0.30)
        self.assertEqual(events, [("left", 0)])

    def test_module_has_no_top_level_robot_hat_import(self):
        source = Path(__file__).parents[1] / "src" / "robotica" / "robot_hat_motion_backend.py"
        tree = ast.parse(source.read_text(encoding="utf-8"))
        imported = {
            alias.name
            for node in tree.body
            if isinstance(node, ast.Import)
            for alias in node.names
        }
        imported.update(
            node.module
            for node in tree.body
            if isinstance(node, ast.ImportFrom) and node.module is not None
        )
        self.assertNotIn("robot_hat", imported)


if __name__ == "__main__":
    unittest.main()
