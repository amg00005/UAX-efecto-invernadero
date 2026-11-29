from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
import threading
import time
import unittest

from robotica.autonomy import AutonomyConfig, DriveMode
from robotica.contracts import ObservationQuality, SensorObservation
from robotica.control_bus import ControlBus
from robotica.mission_runner import MissionConfig, MissionHooks, MissionRunner
from robotica.stop_arbiter import StopArbiter, StopSource

BASE = datetime(2026, 11, 18, 18, 30, tzinfo=timezone.utc)


class World:
    """Reloj, panel y robot simulados; ``script`` ejecuta acciones en ciertos tiempos."""

    def __init__(self, distances=None, *, heartbeat=True):
        self.t = 0.0
        self.distances = distances or (lambda t: 150.0)
        self.heartbeat = heartbeat
        self.events: list[tuple] = []
        self.script: list[tuple[float, callable]] = []
        self.exit_at: float | None = None
        self.armed_calls: list[bool] = []
        self.beats = 0
        self.fail_stop = False

    def monotonic(self) -> float:
        return self.t

    def wall(self) -> datetime:
        return BASE + timedelta(seconds=self.t)

    def wait(self, seconds: float) -> None:
        self.t = round(self.t + seconds, 6)
        if self.heartbeat:
            self.bus.heartbeat()
        for item in list(self.script):
            if self.t >= item[0]:
                self.script.remove(item)
                item[1]()

    def should_exit(self) -> bool:
        return self.exit_at is not None and self.t >= self.exit_at

    def read(self) -> SensorObservation:
        value = self.distances(self.t)
        if value is None:
            return SensorObservation("ultrasonic_front", None, "cm", self.wall(), ObservationQuality.INVALID, "NO_ECHO")
        return SensorObservation("ultrasonic_front", value, "cm", self.wall(), ObservationQuality.VALID)

    # motores y dirección
    def drive_forward(self, speed):
        self.events.append(("forward", speed))

    def stop(self):
        self.events.append(("stop",))
        if self.fail_stop:
            raise OSError("i2c")

    def set_steering(self, deg):
        self.events.append(("steer", deg))

    def center(self):
        self.events.append(("center",))


@dataclass
class FakeResult:
    decision: str
    confidence: float
    latency_ms: float
    reason: str
    category: str | None = None
    can_report_ok: bool = True  # modelo con clase sin_residuo


def build(world, *, drive_s=2.0, mode=DriveMode.ESPERAR, supervisor=(True, "OK"),
          capture=lambda: Path("foto.jpg"), classify=None, require_supervisor=True,
          on_round_end=None, **config_extra):
    arbiter = StopArbiter(monotonic=world.monotonic)
    bus = ControlBus(arbiter=arbiter, monotonic=world.monotonic)
    world.bus, world.arbiter = bus, arbiter
    hooks = MissionHooks(
        read_distance=world.read, drive=world, steering=world,
        beat_control=lambda: setattr(world, "beats", world.beats + 1) or True,
        set_armed=world.armed_calls.append,
        supervisor_ready=lambda: supervisor,
        capture_photo=capture,
        classify=classify or (lambda path: FakeResult("OK", 0.93, 41.0, "CONFIDENT")),
    )
    runner = MissionRunner(
        config=MissionConfig(drive_s=drive_s, require_supervisor=require_supervisor, **config_extra),
        autonomy=AutonomyConfig(mode=mode, stop_cm=20, avoid_cm=40, clear_cm=60, clear_confirm_s=0.5),
        hooks=hooks, bus=bus, arbiter=arbiter, monotonic=world.monotonic,
        wall_clock=world.wall, wait=world.wait, should_exit=world.should_exit,
        on_round_end=on_round_end,
    )
    runner.logs = []
    hooks.log = runner.logs.append
    return runner


def start_at(world, t, intent="inicio-1"):
    world.script.append((t, lambda: world.bus.submit_start(intent)))


def confirm_at(world, runner, t):
    world.script.append((t, runner.confirm_next_round))


class MissionRunnerTests(unittest.TestCase):
    def test_complete_mission_drives_stops_and_runs_local_ai(self):
        world = World()
        runner = build(world, drive_s=2.0)
        start_at(world, 0.3)
        world.exit_at = 4.0
        outcome = runner.run()
        snap = world.bus.latest()
        self.assertEqual(outcome, "ROUTE_COMPLETED")
        self.assertIn(("forward", 0.30), world.events)
        self.assertEqual(world.events[-2:], [("stop",), ("center",)])
        self.assertEqual(snap["mission_phase"], "SAFE_STOPPED")
        self.assertEqual(snap["local_decision"], "OK")
        self.assertEqual(snap["local_latency_ms"], 41.0)
        self.assertFalse(snap["stop_latched"])
        self.assertEqual(world.armed_calls, [True, False])
        self.assertGreater(world.beats, 15)
        self.assertAlmostEqual(snap["elapsed_s"], 2.0, delta=0.15)

    def test_panel_stop_interrupts_driving(self):
        world = World()
        runner = build(world, drive_s=10.0)
        start_at(world, 0.2)
        world.script.append((1.0, lambda: world.bus.submit_stop("p1")))
        world.exit_at = 2.0
        outcome = runner.run()
        self.assertEqual(outcome, "STOPPED:PANEL")
        snap = world.bus.latest()
        self.assertEqual(snap["mission_phase"], "SAFE_STOPPED")
        self.assertEqual(snap["local_decision"], "UNKNOWN")
        self.assertLess(snap["elapsed_s"], 1.0)
        self.assertEqual(world.events[-2:], [("stop",), ("center",)])

    def test_link_loss_stops_within_timeout(self):
        world = World()
        runner = build(world, drive_s=10.0)
        start_at(world, 0.2)
        world.script.append((1.0, lambda: setattr(world, "heartbeat", False)))
        world.exit_at = 3.0
        outcome = runner.run()
        self.assertEqual(outcome, "STOPPED:LINK_LOST")
        self.assertLess(world.bus.latest()["elapsed_s"], 1.0 + 1.0 + 0.2)

    def test_start_rejected_without_panel_link(self):
        world = World(heartbeat=False)
        runner = build(world)
        start_at(world, 0.2)
        world.exit_at = 1.0
        self.assertEqual(runner.run(), "EXITED_BEFORE_START")
        self.assertNotIn(("forward", 0.30), world.events)
        self.assertIn("LINK_NOT_ALIVE", world.bus.latest()["last_event"])

    def test_start_rejected_when_supervisor_not_ready(self):
        world = World()
        runner = build(world, supervisor=(False, "LATCHED"))
        start_at(world, 0.2)
        world.exit_at = 1.0
        self.assertEqual(runner.run(), "EXITED_BEFORE_START")
        self.assertIn("SUPERVISOR_NOT_READY:LATCHED", world.bus.latest()["last_event"])

    def test_supervisor_check_can_be_disabled_explicitly(self):
        world = World()
        runner = build(world, supervisor=(False, "ABSENT"), require_supervisor=False, drive_s=1.0)
        start_at(world, 0.2)
        world.exit_at = 2.0
        self.assertEqual(runner.run(), "ROUTE_COMPLETED")

    def test_operator_signal_before_start_exits_without_moving(self):
        world = World()
        runner = build(world)
        # Como el manejador real de Ctrl+C: enclava la parada y pide salir.
        def ctrl_c():
            world.arbiter.request(StopSource.OPERATOR_SIGNAL, "SIGINT")
            world.exit_at = world.t

        world.script.append((0.3, ctrl_c))
        self.assertEqual(runner.run(), "EXITED_BEFORE_START")
        self.assertEqual([e for e in world.events if e[0] == "forward"], [])

    def test_obstacle_hold_then_resume_in_wait_mode(self):
        world = World(distances=lambda t: 15.0 if 1.0 <= t < 1.5 else 150.0)
        runner = build(world, drive_s=3.0)
        start_at(world, 0.2)
        world.exit_at = 4.0
        self.assertEqual(runner.run(), "ROUTE_COMPLETED")
        speeds = [e for e in world.events if e[0] in ("forward", "stop")]
        self.assertIn(("stop",), speeds[:-1])
        self.assertLessEqual({e[1] for e in world.events if e[0] == "steer"}, {0.0})

    def test_avoid_mode_steers(self):
        world = World(distances=lambda t: 35.0 if 1.0 <= t < 1.6 else 150.0)
        runner = build(world, drive_s=4.0, mode=DriveMode.SORTEAR)
        start_at(world, 0.2)
        world.exit_at = 5.0
        runner.run()
        steers = [e[1] for e in world.events if e[0] == "steer"]
        self.assertIn(-20.0, steers)
        self.assertIn(20.0, steers)
        self.assertIn(0.0, steers)

    def test_failed_stop_keeps_armed_for_external_supervisor(self):
        world = World()
        world.fail_stop = True
        runner = build(world, drive_s=1.0)
        start_at(world, 0.2)
        world.exit_at = 2.0
        self.assertEqual(runner.run(), "STOP_FAILED")
        self.assertEqual(world.armed_calls, [True])
        self.assertTrue(world.arbiter())

    def test_capture_failure_gives_incidencia(self):
        world = World()
        runner = build(world, drive_s=1.0, capture=lambda: None)
        start_at(world, 0.2)
        world.exit_at = 2.0
        runner.run()
        self.assertEqual(world.bus.latest()["local_decision"], "INCIDENCIA")
        # Con capturas fallidas no hay fotos válidas suficientes para votar.
        self.assertEqual(world.bus.latest()["local_reason"], "INSUFFICIENT_PHOTOS")

    def test_model_exception_gives_incidencia(self):
        world = World()

        def broken(path):
            raise RuntimeError("modelo")

        runner = build(world, drive_s=1.0, classify=broken)
        start_at(world, 0.2)
        world.exit_at = 2.0
        runner.run()
        self.assertEqual(world.bus.latest()["local_decision"], "INCIDENCIA")

    def test_sensor_exception_is_treated_as_missing_reading(self):
        world = World()

        def boom():
            raise OSError("i2c")

        runner = build(world, drive_s=3.0)
        runner._hooks.read_distance = boom
        start_at(world, 0.2)
        world.exit_at = 4.0
        runner.run()
        forwards = [e for e in world.events if e[0] == "forward"]
        self.assertLessEqual(len(forwards), 7)  # para tras ~0,6 s sin lectura válida

    def test_watchdog_keeps_alive_during_slow_inspection(self):
        import time as real_time

        world = World()
        pings = []

        def slow_classify(path):
            real_time.sleep(0.5)
            return FakeResult("OK", 0.9, 500.0, "CONFIDENT")

        runner = build(world, drive_s=1.0, classify=slow_classify)
        runner._hooks.notify_watchdog = lambda: pings.append(real_time.monotonic())
        start_at(world, 0.2)
        world.exit_at = 2.0
        before = len(pings)
        runner.run()
        self.assertGreater(len(pings) - before, 1)
        self.assertEqual(world.bus.latest()["local_decision"], "OK")

    def test_stop_arriving_during_sensor_read_prevents_further_forward(self):
        world = World()
        runner = build(world, drive_s=10.0)
        reads = {"n": 0}

        def read_and_maybe_stop():
            reads["n"] += 1
            if reads["n"] == 12:  # ya en marcha (tras ~0,5 s de confirmación)
                world.bus.submit_stop("durante-lectura")
                world.events.append(("stop-requested",))
            return world.read()

        runner._hooks.read_distance = read_and_maybe_stop
        start_at(world, 0.2)
        world.exit_at = 3.0
        self.assertEqual(runner.run(), "STOPPED:PANEL")
        marker = world.events.index(("stop-requested",))
        self.assertTrue(any(e[0] == "forward" for e in world.events[:marker]))
        self.assertFalse(any(e[0] == "forward" for e in world.events[marker:]))

    def test_actuation_exception_mid_mission_stops_and_disarms(self):
        world = World()
        calls = {"n": 0}
        original = world.drive_forward

        def flaky(speed):
            calls["n"] += 1
            if calls["n"] == 3:
                raise OSError("i2c")
            original(speed)

        world.drive_forward = flaky
        runner = build(world, drive_s=5.0)
        start_at(world, 0.2)
        world.exit_at = 2.0
        self.assertEqual(runner.run(), "INTERNAL_ERROR")
        self.assertEqual(world.armed_calls, [True, False])
        self.assertEqual(world.events[-2:], [("stop",), ("center",)])

    def test_arm_failure_never_moves(self):
        world = World()

        def refuse(armed):
            if armed:
                raise RuntimeError("ARM_FAILED")
            world.armed_calls.append(armed)

        runner = build(world, drive_s=5.0)
        runner._hooks.set_armed = refuse
        start_at(world, 0.2)
        world.exit_at = 1.0
        self.assertEqual(runner.run(), "INTERNAL_ERROR")
        self.assertEqual([e for e in world.events if e[0] == "forward"], [])

    def test_panel_stop_in_idle_keeps_serving_until_exit(self):
        world = World()
        runner = build(world)
        world.script.append((0.3, lambda: world.bus.submit_stop("reposo")))
        world.exit_at = 2.0
        self.assertEqual(runner.run(), "EXITED_BEFORE_START")
        self.assertGreaterEqual(world.t, 2.0)
        self.assertEqual(world.bus.latest()["mission_phase"], "SAFE_STOPPED")

    def test_stop_during_inspection_is_not_hidden(self):
        world = World()

        def classify(path):
            world.arbiter.request(StopSource.KEYBOARD, "KEY_SPACE")
            return FakeResult("OK", 0.9, 10.0, "CONFIDENT")

        runner = build(world, drive_s=1.0, classify=classify)
        start_at(world, 0.2)
        world.exit_at = 2.0
        self.assertEqual(runner.run(), "STOPPED:KEYBOARD")
        self.assertIn("KEYBOARD", str(world.bus.latest()))

    def test_stopped_state_published_before_inspection(self):
        world = World()
        seen = {}

        def classify(path):
            seen.update(world.bus.latest())
            return FakeResult("OK", 0.9, 10.0, "CONFIDENT")

        runner = build(world, drive_s=1.0, classify=classify)
        start_at(world, 0.2)
        world.exit_at = 2.0
        runner.run()
        self.assertEqual(seen["speed"], 0.0)
        self.assertEqual(seen["last_event"], "STATION_REACHED")

    def test_stop_retried_before_declaring_failure(self):
        world = World()
        attempts = {"n": 0}
        original = world.stop

        def flaky_stop():
            moved = any(e[0] == "forward" for e in world.events)
            if moved:
                attempts["n"] += 1
                if attempts["n"] == 1:  # el primer stop tras haberse movido (el final) falla
                    raise OSError("i2c")
            original()

        world.stop = flaky_stop
        runner = build(world, drive_s=2.0)
        start_at(world, 0.2)
        world.exit_at = 3.0
        self.assertEqual(runner.run(), "ROUTE_COMPLETED")
        self.assertEqual(world.armed_calls, [True, False])

    def test_supervisor_lost_while_driving_stops(self):
        world = World()
        runner = build(world, drive_s=10.0)
        runner._hooks.supervisor_ready = lambda: (world.t < 1.5, "LATCHED" if world.t >= 1.5 else "OK")
        start_at(world, 0.2)
        world.exit_at = 3.0
        self.assertEqual(runner.run(), "STOPPED:SUPERVISOR")

    def test_latched_stop_is_also_requested_from_external_supervisor(self):
        world = World()
        requests = []
        runner = build(world, drive_s=10.0)
        runner._hooks.request_external_stop = lambda reason: requests.append(reason) or True
        start_at(world, 0.2)
        world.script.append((1.5, lambda: world.bus.submit_stop("p")))
        world.exit_at = 2.5
        runner.run()
        self.assertEqual(requests, ["PANEL"])

    def test_clean_completion_does_not_request_external_stop(self):
        world = World()
        requests = []
        runner = build(world, drive_s=1.0)
        runner._hooks.request_external_stop = lambda reason: requests.append(reason) or True
        start_at(world, 0.2)
        world.exit_at = 2.5
        self.assertEqual(runner.run(), "ROUTE_COMPLETED")
        self.assertEqual(requests, [])

    def test_unwritable_heartbeat_never_moves(self):
        world = World()
        runner = build(world, drive_s=5.0)
        runner._hooks.beat_control = lambda: False
        start_at(world, 0.2)
        world.exit_at = 1.0
        self.assertEqual(runner.run(), "INTERNAL_ERROR")
        self.assertEqual([e for e in world.events if e[0] == "forward"], [])

    def test_avoid_give_up_latches_mission_stop(self):
        world = World(distances=lambda t: 35.0 if t > 1.2 else 150.0)
        runner = build(world, drive_s=20.0, mode=DriveMode.SORTEAR)
        start_at(world, 0.2)
        world.exit_at = 12.0
        self.assertEqual(runner.run(), "STOPPED:MISSION")
        self.assertIn(world.arbiter.latched.reason, {"AVOID_TIMEOUT", "AVOID_TOTAL_TIME_EXCEEDED"})

    def test_waste_category_is_published(self):
        world = World()
        runner = build(world, drive_s=1.0,
                       classify=lambda path: FakeResult("INCIDENCIA", 0.91, 30.0, "WASTE_DETECTED", "plastico"))
        start_at(world, 0.2)
        world.exit_at = 2.0
        runner.run()
        snap = world.bus.latest()
        self.assertEqual((snap["local_decision"], snap["local_category"]), ("INCIDENCIA", "plastico"))

    def test_station_votes_over_several_photos(self):
        world = World()
        results = iter([FakeResult("OK", 0.9, 10.0, "CLASSIFIED", "sin_residuo"),
                        FakeResult("INCIDENCIA", 0.8, 10.0, "WASTE_DETECTED", "plastico"),
                        FakeResult("OK", 0.9, 10.0, "CLASSIFIED", "sin_residuo")])
        logged = []
        runner = build(world, drive_s=1.0, classify=lambda path: next(results))
        runner._hooks.station_photos = 3
        runner._hooks.log_incident = lambda **kw: logged.append(kw) or None
        start_at(world, 0.2)
        world.exit_at = 3.0
        runner.run()
        snap = world.bus.latest()
        # Una sola foto con residuo basta para INCIDENCIA: el error grave es el falso OK.
        self.assertEqual((snap["local_decision"], snap["local_category"], snap["local_photos"]),
                         ("INCIDENCIA", "plastico", 3))
        self.assertEqual(len(logged), 1)

    def test_last_valid_distance_reaches_report_preparation(self):
        world = World()
        seen = {}

        def prepare(photo, **kwargs):
            seen.update(kwargs)
            return None

        runner = build(world, drive_s=1.0)
        runner._hooks.prepare_report = prepare
        start_at(world, 0.2)
        world.exit_at = 2.0
        runner.run()
        self.assertEqual(seen["distance"].value, 150.0)

    # --- informe externo en segundo plano ---------------------------------
    def _api_runner(self, world, send, *, request=True, log_api=None):
        runner = build(world, drive_s=1.0)
        runner._hooks.prepare_report = lambda photo, **kw: SimpleNamespace(
            ok=request, request=object() if request else None, reason=None if request else "NO_DISTANCE")
        runner._hooks.send_report = send
        runner._hooks.log_api = log_api
        start_at(world, 0.2)
        world.exit_at = 2.0
        return runner

    @staticmethod
    def _wait_until(cond, timeout=3.0):
        end = time.monotonic() + timeout
        while time.monotonic() < end and not cond():
            time.sleep(0.01)

    def test_api_report_available_in_snapshot_and_logged(self):
        world, logged = World(), []
        result = SimpleNamespace(state="AVAILABLE", reason="OK", latency_ms=812.4, report=SimpleNamespace(
            observacion="obs", riesgo="BAJO", recomendacion="rec"))
        runner = self._api_runner(world, lambda req: result, log_api=lambda *a, **k: logged.append(k))
        runner.run()
        self._wait_until(lambda: runner.snapshot()["api_state"] == "AVAILABLE")
        snap = runner.snapshot()
        self.assertEqual(snap["api_state"], "AVAILABLE")
        self.assertEqual(snap["api_report"], {"observacion": "obs", "riesgo": "BAJO", "recomendacion": "rec",
                                              "reason": "OK", "latency_ms": 812.4})
        self._wait_until(lambda: logged)
        self.assertEqual(len(logged), 1)

    def test_slow_send_does_not_delay_safe_stopped_and_is_pending(self):
        world, gate = World(), threading.Event()
        runner = self._api_runner(world, lambda req: gate.wait(5) and None)
        seen = []
        world.script.append((1.9, lambda: seen.append(world.bus.latest())))
        started = time.monotonic()
        runner.run()
        elapsed = time.monotonic() - started
        try:
            self.assertLess(elapsed, 2.0)
            self.assertEqual(seen[0]["mission_phase"], "SAFE_STOPPED")
            self.assertEqual(seen[0]["api_state"], "PENDING")
            self.assertIsNone(seen[0]["api_report"])
            events_before = list(world.events)
            gate.set()
            self._wait_until(lambda: runner.snapshot()["api_state"] != "PENDING")
            self.assertEqual(world.events, events_before)
            self.assertEqual(world.bus.latest()["mission_phase"], "SAFE_STOPPED")
        finally:
            gate.set()

    def test_send_exception_becomes_client_error(self):
        world = World()

        def boom(request):
            raise RuntimeError("fallo")

        runner = self._api_runner(world, boom)
        runner.run()
        self._wait_until(lambda: runner.snapshot()["api_state"] == "UNAVAILABLE")
        snap = runner.snapshot()
        self.assertEqual(snap["api_report"]["reason"], "CLIENT_ERROR")
        self.assertEqual(snap["mission_phase"], "SAFE_STOPPED")

    def test_log_failure_does_not_break_report(self):
        world = World()
        result = SimpleNamespace(state="UNAVAILABLE", reason="TIMEOUT", latency_ms=10000.0, report=None)

        def bad_log(*a, **k):
            raise OSError("disco")

        runner = self._api_runner(world, lambda req: result, log_api=bad_log)
        runner.run()
        self._wait_until(lambda: runner.snapshot()["api_state"] == "UNAVAILABLE")
        self.assertEqual(runner.snapshot()["api_report"], {"reason": "TIMEOUT", "latency_ms": 10000.0})

    def test_no_report_request_is_unavailable_and_never_sends(self):
        world, calls = World(), []
        runner = self._api_runner(world, calls.append, request=False)
        runner.run()
        snap = world.bus.latest()
        self.assertEqual(snap["api_state"], "UNAVAILABLE")
        self.assertIn("reason", snap["api_report"])
        self.assertEqual(calls, [])

    def test_api_not_requested_without_send_hook(self):
        world = World()
        runner = build(world, drive_s=1.0)
        start_at(world, 0.2)
        world.exit_at = 2.0
        runner.run()
        snap = world.bus.latest()
        self.assertEqual((snap["api_state"], snap["api_report"]), ("NOT_REQUESTED", None))

    def test_config_validation(self):
        for kwargs in ({"drive_s": 0.5}, {"drive_s": 120}, {"drive_s": 5, "tick_s": 1.0},
                       {"drive_s": 5, "link_timeout_s": 3.0}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                MissionConfig(**kwargs)


class StationByObstacleTests(unittest.TestCase):
    def test_bay_reached_after_seconds_of_obstacle_and_inspected(self):
        world = World(distances=lambda t: 15.0 if t >= 1.0 else 150.0)
        runner = build(world, drive_s=20.0, station_by_obstacle_s=2.0)
        start_at(world, 0.2)
        world.exit_at = 8.0
        self.assertEqual(runner.run(), "ROUTE_COMPLETED")
        snap = world.bus.latest()
        self.assertIn("STATION_BY_OBSTACLE", runner.logs)
        self.assertEqual(snap["local_decision"], "OK")
        self.assertGreaterEqual(snap["station_hold_s"], 2.0)
        self.assertLess(snap["elapsed_s"], 6.0)
        self.assertEqual(world.armed_calls, [True, False])

    def test_obstacle_removed_before_limit_resets_counter_and_resumes(self):
        world = World(distances=lambda t: 15.0 if 1.0 <= t < 2.0 else 150.0)
        runner = build(world, drive_s=6.0, station_by_obstacle_s=2.0)
        start_at(world, 0.2)
        seen = []
        world.script.append((1.8, lambda: seen.append(world.bus.latest()["station_hold_s"])))
        world.script.append((3.5, lambda: seen.append(world.bus.latest()["station_hold_s"])))
        world.exit_at = 9.0
        runner.run()
        self.assertNotIn("STATION_BY_OBSTACLE", runner.logs)
        self.assertGreater(seen[0], 0.0)
        self.assertIsNone(seen[1])

    def test_invalid_sensor_never_counts_as_bay(self):
        world = World(distances=lambda t: None if t >= 1.0 else 150.0)
        runner = build(world, drive_s=6.0, station_by_obstacle_s=1.0)
        start_at(world, 0.2)
        world.exit_at = 10.0
        runner.run()
        self.assertNotIn("STATION_BY_OBSTACLE", runner.logs)
        self.assertIsNone(world.bus.latest()["station_hold_s"])

    def test_require_station_without_bay_stops_without_inspection(self):
        world = World()
        runner = build(world, drive_s=2.0, station_by_obstacle_s=5.0, require_station=True)
        start_at(world, 0.2)
        world.exit_at = 6.0
        outcome = runner.run()
        snap = world.bus.latest()
        self.assertEqual(outcome, "STOPPED:MISSION")
        self.assertEqual(snap["stop_reason"], "STATION_NOT_REACHED")
        self.assertEqual(snap["local_photos"], 0)
        self.assertEqual(snap["local_decision"], "UNKNOWN")

    def test_without_bay_and_not_required_inspects_at_end(self):
        world = World()
        runner = build(world, drive_s=2.0, station_by_obstacle_s=5.0)
        start_at(world, 0.2)
        world.exit_at = 6.0
        self.assertEqual(runner.run(), "ROUTE_COMPLETED")
        self.assertEqual(world.bus.latest()["local_decision"], "OK")

    def test_config_validation(self):
        for extra in ({"station_by_obstacle_s": 0.5}, {"station_by_obstacle_s": 31},
                      {"station_by_obstacle_s": float("nan")}, {"rounds": 0}, {"rounds": 11},
                      {"rounds": True}, {"rounds": 2.0}):
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                MissionConfig(drive_s=5, **extra)


class RoundsTests(unittest.TestCase):
    def test_three_rounds_need_three_starts(self):
        world = World()
        reports = []
        runner = build(world, drive_s=1.5, rounds=3,
                       on_round_end=lambda k, o, snap: reports.append((k, o, snap)))
        for index, t in enumerate((0.3, 6.0, 12.0), start=1):
            start_at(world, t, f"inicio-{index}")
        confirm_at(world, runner, 5.0)
        confirm_at(world, runner, 11.0)
        world.exit_at = 18.0
        self.assertEqual(runner.run(), "ROUTE_COMPLETED")
        self.assertEqual([r[:2] for r in reports], [(1, "ROUTE_COMPLETED"), (2, "ROUTE_COMPLETED")])
        self.assertEqual(world.armed_calls, [True, False] * 3)
        self.assertEqual(runner.rounds_started, 3)
        snap = world.bus.latest()
        self.assertEqual((snap["ronda"], snap["rondas"]), (3, 3))
        self.assertEqual(reports[0][2]["ronda"], 1)
        self.assertEqual(sum(1 for m in runner.logs if m == "LOCAL_DECISION:OK"), 3)

    def test_round_two_does_not_start_without_new_start(self):
        world = World()
        runner = build(world, drive_s=1.5, rounds=2)
        start_at(world, 0.3, "inicio-1")
        world.exit_at = 12.0
        runner.run()
        self.assertEqual(world.armed_calls, [True, False])
        snap = world.bus.latest()
        self.assertEqual((snap["mission_phase"], snap["ronda"]), ("IDLE", 2))
        self.assertEqual(runner.rounds_started, 1)

    def test_start_pressed_during_round_does_not_start_next(self):
        world = World()
        runner = build(world, drive_s=2.0, rounds=2)
        start_at(world, 0.3, "inicio-1")
        world.script.append((1.0, lambda: world.bus.submit_start("pulsado-de-mas")))
        world.exit_at = 10.0
        runner.run()
        self.assertEqual(world.armed_calls, [True, False])

    def test_reused_start_id_is_rejected(self):
        world = World()
        runner = build(world, drive_s=1.5, rounds=2)
        start_at(world, 0.3, "inicio-1")
        start_at(world, 6.0, "inicio-1")
        confirm_at(world, runner, 5.0)
        world.exit_at = 10.0
        runner.run()
        self.assertEqual(world.armed_calls, [True, False])
        self.assertTrue(any("INTENT_ID_USED" in m for m in runner.logs))

    def test_round_two_requires_live_link(self):
        world = World()
        runner = build(world, drive_s=1.5, rounds=2)
        start_at(world, 0.3, "inicio-1")
        world.script.append((3.0, lambda: setattr(world, "heartbeat", False)))
        world.script.append((9.0, lambda: world.bus.submit_start("inicio-2")))
        confirm_at(world, runner, 8.0)
        world.exit_at = 12.0
        runner.run()
        self.assertEqual(world.armed_calls, [True, False])
        self.assertTrue(any("LINK_NOT_ALIVE" in m for m in runner.logs))

    def test_round_two_requires_supervisor_ready(self):
        world = World()
        state = {"ready": (True, "OK")}
        runner = build(world, drive_s=1.5, rounds=2)
        runner._hooks.supervisor_ready = lambda: state["ready"]
        start_at(world, 0.3, "inicio-1")
        world.script.append((3.0, lambda: state.update(ready=(False, "STALE"))))
        world.script.append((6.0, lambda: world.bus.submit_start("inicio-2")))
        confirm_at(world, runner, 5.0)
        world.exit_at = 9.0
        runner.run()
        self.assertEqual(world.armed_calls, [True, False])
        self.assertTrue(any("SUPERVISOR_NOT_READY" in m for m in runner.logs))

    def test_latched_stop_in_round_one_means_no_round_two(self):
        world = World()
        reports = []
        runner = build(world, drive_s=10.0, rounds=3,
                       on_round_end=lambda k, o, snap: reports.append(k))
        start_at(world, 0.2, "inicio-1")
        world.script.append((1.0, lambda: world.bus.submit_stop("p1")))
        world.script.append((3.0, lambda: world.bus.submit_start("inicio-2")))
        world.exit_at = 8.0
        self.assertEqual(runner.run(), "STOPPED:PANEL")
        self.assertEqual(reports, [])
        self.assertEqual(world.armed_calls, [True, False])
        snap = world.bus.latest()
        self.assertEqual((snap["mission_phase"], snap["stop_latched"]), ("SAFE_STOPPED", True))

    def test_latched_stop_while_waiting_round_two_never_moves(self):
        world = World()
        runner = build(world, drive_s=1.5, rounds=2)
        start_at(world, 0.3, "inicio-1")
        world.script.append((5.0, lambda: world.bus.submit_stop("p2")))
        world.script.append((6.0, lambda: world.bus.submit_start("inicio-2")))
        world.exit_at = 9.0
        runner.run()
        self.assertEqual(world.armed_calls, [True, False])
        self.assertTrue(world.bus.latest()["stop_latched"])

    def test_round_two_gets_clean_state_and_station_hold(self):
        world = World(distances=lambda t: 15.0 if t >= 7.0 else 150.0)
        runner = build(world, drive_s=3.0, rounds=2, station_by_obstacle_s=1.0)
        start_at(world, 0.3, "inicio-1")
        start_at(world, 6.0, "inicio-2")
        confirm_at(world, runner, 5.0)
        world.exit_at = 14.0
        runner.run()
        snap = world.bus.latest()
        self.assertEqual(snap["ronda"], 2)
        self.assertIn("STATION_BY_OBSTACLE", runner.logs)
        self.assertEqual(world.armed_calls, [True, False, True, False])

    def test_default_single_round_reports_round_one(self):
        world = World()
        runner = build(world, drive_s=1.5)
        start_at(world, 0.3)
        world.exit_at = 5.0
        runner.run()
        snap = world.bus.latest()
        self.assertEqual((snap["ronda"], snap["rondas"]), (1, 1))


class RoundConfirmationTests(unittest.TestCase):
    def test_round_two_rejected_without_r_and_accepted_after_r_plus_new_start(self):
        world = World()
        runner = build(world, drive_s=1.5, rounds=2)
        start_at(world, 0.3, "inicio-1")
        start_at(world, 6.0, "inicio-2")  # sin R: rechazado
        seen = []
        world.script.append((6.5, lambda: seen.append(world.bus.latest()["waiting_round_confirmation"])))
        confirm_at(world, runner, 7.0)
        start_at(world, 8.0, "inicio-3")
        world.exit_at = 14.0
        runner.run()
        self.assertTrue(any("START_REJECTED:inicio-2:ROUND_NOT_CONFIRMED" in m for m in runner.logs))
        self.assertEqual(seen, [True])
        self.assertEqual(runner.rounds_started, 2)
        self.assertEqual(world.armed_calls, [True, False, True, False])
        self.assertFalse(world.bus.latest()["waiting_round_confirmation"])

    def test_confirmation_is_consumed_when_round_starts(self):
        world = World()
        runner = build(world, drive_s=1.5, rounds=3)
        start_at(world, 0.3, "inicio-1")
        confirm_at(world, runner, 5.0)
        start_at(world, 6.0, "inicio-2")
        start_at(world, 12.0, "inicio-3")  # sin segunda R
        world.exit_at = 18.0
        runner.run()
        self.assertEqual(runner.rounds_started, 2)
        self.assertTrue(any("START_REJECTED:inicio-3:ROUND_NOT_CONFIRMED" in m for m in runner.logs))

    def test_r_in_round_one_or_while_driving_has_no_effect(self):
        world = World()
        runner = build(world, drive_s=3.0, rounds=2)
        results = []
        world.script.append((0.1, lambda: results.append(runner.confirm_next_round())))
        start_at(world, 0.3, "inicio-1")
        world.script.append((1.0, lambda: results.append(runner.confirm_next_round())))
        start_at(world, 8.0, "inicio-2")  # las R de antes no valen para la ronda 2
        world.exit_at = 12.0
        runner.run()
        self.assertEqual(results, [False, False])
        self.assertEqual(runner.rounds_started, 1)

    def test_start_sent_during_inspection_is_not_accepted_in_round_two(self):
        world = World()
        runner = build(world, drive_s=1.5, rounds=2,
                       classify=lambda path: world.bus.submit_start("durante") or FakeResult("OK", 0.9, 1.0, "C"))
        start_at(world, 0.3, "inicio-1")
        confirm_at(world, runner, 5.0)
        world.exit_at = 9.0
        runner.run()
        self.assertEqual(runner.rounds_started, 1)
        self.assertFalse(any("START_ACCEPTED:durante" in m for m in runner.logs))

    def test_start_queued_before_ready_is_rejected_as_stale(self):
        world = World()
        runner = build(world, drive_s=1.5, rounds=2)
        start_at(world, 0.3, "inicio-1")
        original = runner._begin_round

        def begin_with_old_start(number):
            world.bus.submit_start("viejo")  # llega antes de quedar lista
            world.t = round(world.t + 1.0, 6)
            original(number)
            runner._set_awaiting_confirmation(False)  # aísla el motivo: solo falta la marca de tiempo
        runner._begin_round = begin_with_old_start
        world.exit_at = 9.0
        runner.run()
        self.assertTrue(any("START_REJECTED:viejo:STALE_START" in m for m in runner.logs))
        self.assertEqual(runner.rounds_started, 1)

    def test_intermediate_round_waits_for_api_report(self):
        world, printed, gate = World(), [], threading.Event()
        result = SimpleNamespace(state="AVAILABLE", reason="OK", latency_ms=5.0, report=SimpleNamespace(
            observacion="obs", riesgo="BAJO", recomendacion="rec"))

        def send(request):
            gate.wait(2.0)
            return result
        runner = build(world, drive_s=1.5, rounds=2,
                       on_round_end=lambda k, o, snap: printed.append(snap["api_state"]))
        runner._hooks.prepare_report = lambda photo, **kw: SimpleNamespace(ok=True, request=object(), reason=None)
        runner._hooks.send_report = send
        world.script.append((1.0, gate.set))
        start_at(world, 0.3)
        world.exit_at = 6.0
        runner.run()
        self.assertEqual(printed, ["AVAILABLE"])

    def test_intermediate_round_reports_pending_if_api_times_out(self):
        import robotica.mission_runner as module

        world, printed, gate = World(), [], threading.Event()
        runner = build(world, drive_s=1.5, rounds=2,
                       on_round_end=lambda k, o, snap: printed.append(snap["api_state"]))
        runner._hooks.prepare_report = lambda photo, **kw: SimpleNamespace(ok=True, request=object(), reason=None)
        runner._hooks.send_report = lambda request: gate.wait(5.0)
        runner._hooks.api_timeout_s = 0.0
        original = module.API_JOIN_MARGIN_S
        module.API_JOIN_MARGIN_S = 0.3
        try:
            start_at(world, 0.3)
            world.exit_at = 6.0
            runner.run()
        finally:
            module.API_JOIN_MARGIN_S = original
            gate.set()
        self.assertEqual(printed, ["PENDING"])

    def test_rest_stop_after_clean_round_changes_outcome(self):
        world = World()
        runner = build(world, drive_s=1.5)
        start_at(world, 0.3)
        world.script.append((5.0, lambda: world.bus.submit_stop("reposo")))
        world.exit_at = 8.0
        self.assertEqual(runner.run(), "STOPPED:PANEL")

    def test_signal_after_clean_round_keeps_route_completed(self):
        world = World()
        runner = build(world, drive_s=1.5)
        start_at(world, 0.3)
        world.script.append((5.0, lambda: world.arbiter.request(StopSource.OPERATOR_SIGNAL, "SIGINT")))
        world.exit_at = 8.0
        self.assertEqual(runner.run(), "ROUTE_COMPLETED")


if __name__ == "__main__":
    unittest.main()
