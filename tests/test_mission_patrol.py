"""Patrulla de varias bahías dentro de MissionRunner (sin hardware, reloj falso)."""

from __future__ import annotations

import math
import tempfile
import unittest
from pathlib import Path

from robotica.autonomy import AutonomyConfig, DriveCommand, DriveMode, MotionState
from robotica.control_bus import ControlBus
from robotica.grayscale_calibration import load_calibration
from robotica.line_drive import LineDrivePolicy
from robotica.line_follow import LineFollowPolicy
from robotica.mission_runner import MissionConfig, MissionHooks, MissionRunner
from robotica.patrol import PatrolConfig
from robotica.simulation import SimCamera, SimClassifier, SimConfig, SimWorld, Track, write_sim_calibration
from robotica.stop_arbiter import StopArbiter, StopSource

from test_mission_runner import FakeResult, World, start_at

LINE_AUTONOMY = AutonomyConfig(mode=DriveMode.LINEA, stop_cm=20, avoid_cm=40, clear_cm=60)


class ScriptedLinePolicy:
    """Avanza ``steps`` ciclos y después da STATION (una marca), como LineDrivePolicy."""

    def __init__(self, log: list, steps: int = 5, *, with_leave: bool = True) -> None:
        self.log = log
        self.steps = steps
        self.calls = 0
        if with_leave:
            self.leave_station = self._leave

    def _leave(self, min_gap_s: float, clear_s: float = 0.3) -> None:
        self.log.append(("leave", min_gap_s))

    def step(self, distance_cm, now_s, gray=None) -> DriveCommand:
        self.calls += 1
        if self.calls > self.steps:
            return DriveCommand(0.0, 0.0, MotionState.STATION, "LINE_STATION_MARK")
        return DriveCommand(0.3, 0.0, MotionState.CRUISE, "LINE_FOLLOWING")


def build_patrol(world: World, patrol: PatrolConfig, *, steps=5, with_leave=True, classify=None,
                 drive_s=10.0, **config_extra):
    arbiter = StopArbiter(monotonic=world.monotonic)
    bus = ControlBus(arbiter=arbiter, monotonic=world.monotonic)
    world.bus, world.arbiter = bus, arbiter
    world.policies, world.policy_log, world.stations = [], [], []

    def factory():
        policy = ScriptedLinePolicy(world.policy_log, steps, with_leave=with_leave)
        world.policies.append(policy)
        return policy

    def default_classify(path):
        return FakeResult("OK", 0.93, 41.0, "CONFIDENT", category="sin_residuo")

    hooks = MissionHooks(
        read_distance=world.read, drive=world, steering=world, set_armed=world.armed_calls.append,
        capture_photo=lambda: Path("foto.jpg"), classify=classify or default_classify,
        log_incident=lambda **fields: world.stations.append(fields.get("station_id")) or None,
    )
    runner = MissionRunner(
        config=MissionConfig(drive_s=drive_s, require_supervisor=False, require_station=True,
                             patrol=patrol, **config_extra),
        autonomy=LINE_AUTONOMY, hooks=hooks, bus=bus, arbiter=arbiter, monotonic=world.monotonic,
        wall_clock=world.wall, wait=world.wait, should_exit=world.should_exit, policy_factory=factory,
    )
    runner.logs = []
    hooks.log = runner.logs.append
    return runner


def forwards_after(events: list, index: int) -> list:
    return [e for e in events[index:] if e[0] == "forward" and e[1] > 0]


class PatrolConfigTests(unittest.TestCase):
    def test_patrol_requires_station_by_line_mark(self):
        with self.assertRaises(ValueError):
            MissionConfig(drive_s=10.0, patrol=PatrolConfig(bays=2))
        with self.assertRaises(ValueError):
            MissionConfig(drive_s=10.0, require_station=True, station_by_obstacle_s=3.0,
                          patrol=PatrolConfig(bays=2))
        with self.assertRaises(ValueError):
            MissionConfig(drive_s=10.0, require_station=True, patrol={"bays": 2})  # type: ignore[arg-type]
        MissionConfig(drive_s=10.0, require_station=True, patrol=PatrolConfig(bays=2))


class PatrolRunnerTests(unittest.TestCase):
    def test_three_bays_inspected_in_order_and_mission_ends_at_last(self):
        world = World()
        runner = build_patrol(world, PatrolConfig(bays=3, min_gap_s=1.5))
        start_at(world, 0.3)
        world.exit_at = 12.0
        outcome = runner.run()
        snap = world.bus.latest()
        self.assertEqual(outcome, "ROUTE_COMPLETED")
        self.assertEqual(snap["mission_phase"], "SAFE_STOPPED")
        patrol = snap["patrol"]
        self.assertEqual(patrol["estado"], "COMPLETA")
        self.assertEqual([b["id"] for b in patrol["bahias"]], ["BAHIA-1", "BAHIA-2", "BAHIA-3"])
        self.assertEqual(patrol["bahias_revisadas"], 3)
        self.assertEqual(patrol["limpias"], 3)
        # Un tramo por bahía: arma para conducir y desarma antes de la inspección.
        self.assertEqual(world.armed_calls, [True, False] * 3)
        # Solo los tramos 2 y 3 salen de una marca.
        self.assertEqual(world.policy_log, [("leave", 1.5), ("leave", 1.5)])
        self.assertEqual(len(world.policies), 3)
        self.assertTrue(any(line.startswith("PATRULLA COMPLETA: 3/3 bahías") for line in runner.logs))
        records = runner.round_records()
        self.assertEqual([r["station_id"] for r in records], ["BAHIA-1", "BAHIA-2", "BAHIA-3"])
        self.assertEqual([r["bay"] for r in records], [1, 2, 3])
        self.assertTrue(all(r["mission_round"] == 1 for r in records))
        self.assertEqual(records[-1]["outcome"], "MISSION_COMPLETE")
        self.assertEqual(world.events[-2:], [("stop",), ("center",)])

    def test_incident_logged_with_its_bay_and_not_hidden_by_later_clean_bay(self):
        world = World()
        results = iter([FakeResult("INCIDENCIA", 0.9, 30.0, "CONFIDENT", category="plastico")] * 3
                       + [FakeResult("OK", 0.95, 30.0, "CONFIDENT", category="sin_residuo")] * 3)
        runner = build_patrol(world, PatrolConfig(bays=2), classify=lambda path: next(results),
                              )
        runner._hooks.station_photos = 3
        start_at(world, 0.3)
        world.exit_at = 12.0
        runner.run()
        snap = world.bus.latest()
        self.assertEqual(snap["final_state"], "INCIDENCIA_ABIERTA")
        self.assertTrue(snap["waiting_incident_ack"])
        self.assertEqual(snap["patrol"]["incidencias"], 1)
        self.assertEqual(snap["patrol"]["residuos"], ["plastico"])
        self.assertEqual(world.stations, ["BAHIA-1"])
        records = runner.round_records()
        self.assertEqual([r["final_state"] for r in records], ["INCIDENCIA_ABIERTA", "BAHIA_LIMPIA"])
        world.bus.post_ack(world.t)
        runner._poll_ack()
        self.assertEqual([r["final_state"] for r in runner.round_records()],
                         ["INCIDENCIA_REVISADA", "BAHIA_LIMPIA"])

    def test_stop_during_second_leg_interrupts_patrol_and_never_moves_again(self):
        world = World()
        runner = build_patrol(world, PatrolConfig(bays=3), steps=20)
        start_at(world, 0.3)
        world.exit_at = 12.0
        stop_index = {}

        def stop():
            stop_index["i"] = len(world.events)
            world.bus.request_stop() if hasattr(world.bus, "request_stop") else \
                world.arbiter.request(StopSource.PANEL, "PARADA")

        # Tramo 1: ~2 s + inspección; a 3,5 s el robot está en el tramo 2.
        world.script.append((3.5, stop))
        outcome = runner.run()
        snap = world.bus.latest()
        self.assertTrue(outcome.startswith("STOPPED:"), outcome)
        self.assertEqual(snap["patrol"]["estado"], "INTERRUMPIDA")
        self.assertEqual(snap["patrol"]["bahias_revisadas"], 1)
        self.assertEqual(forwards_after(world.events, stop_index["i"] + 1), [])
        self.assertTrue(any(line.startswith("PATRULLA INTERRUMPIDA") for line in runner.logs))

    def test_return_to_exit_drives_one_more_leg_without_inspection(self):
        world = World()
        inspected = []

        def classify(path):
            inspected.append(path)
            return FakeResult("OK", 0.9, 10.0, "CONFIDENT", category="sin_residuo")

        runner = build_patrol(world, PatrolConfig(bays=2, return_to_exit=True), classify=classify)
        start_at(world, 0.3)
        world.exit_at = 12.0
        outcome = runner.run()
        snap = world.bus.latest()
        self.assertEqual(outcome, "ROUTE_COMPLETED")
        self.assertEqual(len(world.policies), 3)
        self.assertEqual(len(inspected), 2)  # una foto por bahía (station_photos=1), ninguna en la salida
        self.assertEqual(world.armed_calls, [True, False] * 3)
        self.assertTrue(snap["patrol"]["salida_alcanzada"])
        self.assertEqual(snap["patrol"]["estado"], "COMPLETA")

    def test_policy_without_leave_station_stops_before_second_leg(self):
        world = World()
        runner = build_patrol(world, PatrolConfig(bays=2), with_leave=False)
        start_at(world, 0.3)
        world.exit_at = 10.0
        outcome = runner.run()
        snap = world.bus.latest()
        self.assertEqual(outcome, "INTERNAL_ERROR")
        self.assertEqual(snap["stop_reason"], "RuntimeError")
        self.assertEqual(snap["patrol"]["bahias_revisadas"], 1)
        self.assertEqual(snap["patrol"]["estado"], "INTERRUMPIDA")
        # El segundo tramo no llegó a armar (solo el desarme defensivo de la parada).
        self.assertEqual(world.armed_calls.count(True), 1)

    def test_patrol_total_time_limit_stops_safely(self):
        world = World()
        runner = build_patrol(world, PatrolConfig(bays=3, max_total_s=30.0), steps=400, drive_s=60.0)
        start_at(world, 0.3)
        world.exit_at = 80.0
        outcome = runner.run()
        snap = world.bus.latest()
        self.assertEqual(outcome, "STOPPED:MISSION")
        self.assertEqual(snap["stop_reason"], "PATROL_TIMEOUT")
        self.assertEqual(snap["patrol"]["estado"], "INTERRUMPIDA")

    def test_wait_ack_on_incident_holds_robot_until_reviewed(self):
        world = World()
        results = iter([FakeResult("INCIDENCIA", 0.9, 30.0, "CONFIDENT", category="vidrio")]
                       + [FakeResult("OK", 0.95, 30.0, "CONFIDENT", category="sin_residuo")])
        runner = build_patrol(world, PatrolConfig(bays=2, wait_ack_on_incident=True),
                              classify=lambda path: next(results))
        start_at(world, 0.3)
        world.exit_at = 20.0
        world.script.append((8.0, lambda: world.bus.post_ack(world.t)))
        outcome = runner.run()
        self.assertEqual(outcome, "ROUTE_COMPLETED")
        # Entre la primera inspección y la revisión (t=8) el robot no se mueve.
        leg2_start = [i for i, line in enumerate(runner.logs) if line == "BAY_DONE:BAHIA-1"]
        self.assertEqual(len(leg2_start), 1)
        self.assertEqual(world.bus.latest()["patrol"]["bahias_revisadas"], 2)
        self.assertEqual(world.armed_calls, [True, False, True, False])

    def test_single_bay_mode_unchanged(self):
        world = World()
        runner = build_patrol(world, PatrolConfig(bays=1))
        start_at(world, 0.3)
        world.exit_at = 6.0
        self.assertEqual(runner.run(), "ROUTE_COMPLETED")
        self.assertEqual(world.policy_log, [])
        self.assertEqual(world.bus.latest()["patrol"]["estado"], "COMPLETA")


class SimulatedPatrolTests(unittest.TestCase):
    """Política de línea REAL sobre la pista simulada con varias marcas."""

    def run_patrol(self, bays: int, *, with_exit: bool = False, mode: str = "ok"):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        cal_path = Path(tmp.name) / "cal.json"
        write_sim_calibration(cal_path)
        calibration = load_calibration(cal_path)
        clock = _Clock()
        track = Track.patrol(bays, with_exit=with_exit)
        world = SimWorld(SimConfig(box_cm=0.0, adc_noise_std=0.0), clock=clock, track=track)
        camera = SimCamera(Path(tmp.name) / "fotos", mode=mode, photos_per_round=1)
        arbiter = StopArbiter(monotonic=clock)
        bus = ControlBus(arbiter=arbiter, monotonic=clock)
        positions: list[tuple[float, float]] = []

        def capture():
            positions.append(world.sensor_xy())
            return camera.capture()

        hooks = MissionHooks(read_distance=world.read_distance, drive=world, steering=world,
                             read_grayscale=world.read_grayscale, capture_photo=capture,
                             classify=SimClassifier(sleep=lambda _s: None), station_photos=1)

        def wait(seconds: float) -> None:
            clock.now += seconds
            bus.heartbeat()

        autonomy = AutonomyConfig(mode=DriveMode.LINEA, stop_cm=25.0, avoid_cm=45.0, clear_cm=60.0)
        runner = MissionRunner(
            config=MissionConfig(drive_s=40.0, require_supervisor=False, require_station=True,
                                 patrol=PatrolConfig(bays=bays, return_to_exit=with_exit)),
            autonomy=autonomy, hooks=hooks, bus=bus, arbiter=arbiter, monotonic=clock, wait=wait,
            should_exit=lambda: bus.latest().get("mission_phase") == "SAFE_STOPPED",
            policy_factory=lambda: LineDrivePolicy(autonomy, LineFollowPolicy(calibration)),
        )
        bus.heartbeat()
        bus.submit_start("patrulla-sim")
        return runner.run(), bus.latest(), track, positions

    def test_three_marks_three_inspections_at_each_mark(self):
        outcome, snap, track, positions = self.run_patrol(3)
        self.assertEqual(outcome, "ROUTE_COMPLETED", snap.get("stop_reason"))
        self.assertEqual(snap["patrol"]["estado"], "COMPLETA")
        self.assertEqual(snap["patrol"]["bahias_revisadas"], 3)
        self.assertEqual(len(positions), 3)
        arc = math.radians(track.arc_deg)
        end_x, end_y = track.end_xy
        alongs = [(x - end_x) * math.cos(arc) + (y - end_y) * math.sin(arc) for x, y in positions]
        for along, mark in zip(alongs, track.mark_along_cm):
            self.assertLess(abs(along - mark), 15.0, (alongs, track.mark_along_cm))

    def test_return_to_exit_reaches_the_extra_mark(self):
        outcome, snap, _track, positions = self.run_patrol(2, with_exit=True)
        self.assertEqual(outcome, "ROUTE_COMPLETED", snap.get("stop_reason"))
        self.assertTrue(snap["patrol"]["salida_alcanzada"])
        self.assertEqual(len(positions), 2)


class _Clock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


if __name__ == "__main__":
    unittest.main()
