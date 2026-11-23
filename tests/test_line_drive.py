from __future__ import annotations

import json
import os
import tempfile
import unittest

from robotica.autonomy import AutonomyConfig, DriveMode, MotionState
from robotica.grayscale_calibration import save_calibration
from robotica.line_drive import LineDrivePolicy
from robotica.line_follow import LineFollowConfig, LineFollowPolicy, StationMode
from test_line_follow import make_calibration, mark_readings, readings
from test_mission_runner import World, build, start_at

CENTERED = readings(0.0, 1.0, 0.0)


def drive_policy(**line_config):
    line_config.setdefault("station_mode", StationMode.MARK)
    autonomy = AutonomyConfig(mode=DriveMode.LINEA, stop_cm=20, avoid_cm=40, clear_cm=60, clear_confirm_s=0.3)
    return LineDrivePolicy(autonomy, LineFollowPolicy(make_calibration(), LineFollowConfig(**line_config)))


def run(policy, steps, *, start=0.0, dt=0.05):
    out, now = [], start
    for distance, gray in steps:
        out.append(policy.step(distance, now, gray))
        now = round(now + dt, 6)
    return out


def started(policy):
    run(policy, [(150, CENTERED)] * 8)  # vía libre confirmada (0,3 s)
    return 0.4


class LineDrivePolicyTests(unittest.TestCase):
    def test_follows_line_after_clear_path_confirmation(self):
        policy = drive_policy()
        first = policy.step(150, 0.0, CENTERED)
        self.assertEqual(first.speed, 0.0)  # arranca parado
        t = started(policy)
        command = policy.step(150, t, CENTERED)
        self.assertEqual(command.state, MotionState.CRUISE)
        self.assertGreaterEqual(command.speed, 0.20)
        self.assertAlmostEqual(command.steer_deg, 0.0, delta=1.0)

    def test_steers_towards_line(self):
        policy = drive_policy()
        t = started(policy)
        right_side = policy.step(150, t, readings(0.0, 0.3, 1.0))  # línea bajo el sensor derecho
        self.assertGreater(right_side.steer_deg, 0)

    def test_obstacle_has_priority_over_line(self):
        policy = drive_policy()
        t = started(policy)
        command = policy.step(15, t, CENTERED)
        self.assertEqual((command.speed, command.state), (0.0, MotionState.HOLD))

    def test_resumes_after_obstacle_removed(self):
        policy = drive_policy()
        t = started(policy)
        run(policy, [(15, CENTERED)] * 4, start=t)
        resumed = run(policy, [(150, CENTERED)] * 10, start=t + 0.2)
        self.assertGreater(resumed[-1].speed, 0)

    def test_station_mark_stops(self):
        policy = drive_policy(station_confirm_s=0.1)
        t = started(policy)
        commands = run(policy, [(150, mark_readings())] * 5, start=t)
        self.assertEqual(commands[-1].state, MotionState.STATION)
        self.assertEqual(commands[-1].speed, 0.0)
        after = run(policy, [(150, CENTERED)] * 5, start=t + 0.5)
        self.assertTrue(all(c.state is MotionState.STATION and c.speed == 0.0 for c in after))

    def test_line_lost_blocks_and_never_resumes(self):
        policy = drive_policy(max_lost_s=0.2)
        t = started(policy)
        lost = readings(0.0, 0.0, 0.0)
        commands = run(policy, [(150, lost)] * 10, start=t)
        self.assertEqual(commands[-1].state, MotionState.BLOCKED)
        later = run(policy, [(150, CENTERED)] * 10, start=t + 1.0)
        self.assertTrue(all(c.speed == 0.0 and c.state is MotionState.BLOCKED for c in later))

    def test_flickering_sensor_cannot_extend_blind_driving(self):
        policy = drive_policy(max_lost_s=0.5)
        t = started(policy)
        lost, invalid = readings(0.0, 0.0, 0.0), (None, None, None)
        steps = [(150, lost)] * 3 + [(150, invalid)] + [(150, lost)] * 3 + [(150, invalid)]
        commands = run(policy, steps * 3, start=t)
        moving_after = [c for i, c in enumerate(commands) if i * 0.05 > 0.55 and c.speed > 0]
        self.assertEqual(moving_after, [])
        self.assertEqual(commands[-1].state, MotionState.BLOCKED)

    def test_obstacle_wait_does_not_reset_unseen_line_timer(self):
        policy = drive_policy(max_lost_s=0.5)
        t = started(policy)
        lost = readings(0.0, 0.0, 0.0)
        run(policy, [(150, lost)] * 4, start=t)  # 0,15 s sin línea
        run(policy, [(15, lost)] * 10, start=t + 0.2)  # espera por obstáculo
        after = run(policy, [(150, lost)] * 20, start=t + 0.7)
        self.assertTrue(all(c.speed == 0.0 for c in after))

    def test_invalid_grayscale_stops_that_cycle(self):
        policy = drive_policy()
        t = started(policy)
        command = policy.step(150, t, (None, None, None))
        self.assertEqual(command.speed, 0.0)

    def test_speed_never_negative(self):
        policy = drive_policy()
        for command in run(policy, [(150, readings(0.0, 0.2, 1.0)), (10, CENTERED), (None, None)] * 10):
            self.assertGreaterEqual(command.speed, 0.0)


class MissionLineModeTests(unittest.TestCase):
    def _runner(self, world, gray_of_t, drive_s=10.0):
        runner = build(world, drive_s=drive_s)
        runner._config = type(runner._config)(drive_s=drive_s, require_station=True)
        runner._policy_factory = lambda: drive_policy(station_confirm_s=0.1)
        runner._hooks.read_grayscale = lambda: gray_of_t(world.t)
        return runner

    def test_reaches_station_and_inspects(self):
        world = World()
        runner = self._runner(world, lambda t: mark_readings() if t > 2.0 else CENTERED)
        start_at(world, 0.2)
        world.exit_at = 4.0
        self.assertEqual(runner.run(), "ROUTE_COMPLETED")
        snap = world.bus.latest()
        self.assertEqual(snap["local_decision"], "OK")
        self.assertIn(("forward", 0.30), world.events)

    def test_station_not_reached_in_time_stops_without_inspection(self):
        world = World()
        runner = self._runner(world, lambda t: CENTERED, drive_s=2.0)
        start_at(world, 0.2)
        world.exit_at = 4.0
        self.assertEqual(runner.run(), "STOPPED:MISSION")
        self.assertEqual(world.arbiter.latched.reason, "STATION_NOT_REACHED")
        self.assertEqual(world.bus.latest()["local_decision"], "UNKNOWN")

    def test_grayscale_read_error_stops(self):
        world = World()

        def broken(t):
            raise OSError("i2c")

        runner = self._runner(world, broken)
        start_at(world, 0.2)
        world.exit_at = 2.0
        runner.run()
        self.assertEqual([e for e in world.events if e[0] == "forward"], [])


class MissionCliLineTests(unittest.TestCase):
    def test_line_mode_requires_servo_and_valid_calibration(self):
        from test_mission_cli import CONFIRMED, run_main

        code, out = run_main([*CONFIRMED, "--modo", "linea"])
        self.assertEqual((code, json.loads(out)["reason"]), (2, "LINEA_REQUIRES_VERIFIED_STEERING_SERVO"))
        code, out = run_main([*CONFIRMED, "--modo", "linea", "--servo-verificado",
                              "--calibracion-grises", "no-existe.json"])
        self.assertTrue(json.loads(out)["reason"].startswith("GRAYSCALE_CALIBRATION_INVALID"))
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "cal.json")
            save_calibration(path, make_calibration())
            code, out = run_main([*CONFIRMED, "--modo", "linea", "--servo-verificado",
                                  "--calibracion-grises", path, "--grises", "A0,A0,A2"])
            self.assertEqual(json.loads(out)["reason"], "INVALID_GRAYSCALE_CHANNELS")
            code, out = run_main([*CONFIRMED, "--modo", "linea", "--servo-verificado",
                                  "--calibracion-grises", path, "--grises", "A2,A1,A0"])
            self.assertEqual(json.loads(out)["reason"], "GRAYSCALE_CHANNELS_MISMATCH")


if __name__ == "__main__":
    unittest.main()
