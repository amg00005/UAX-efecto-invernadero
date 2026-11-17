"""Contrato de telemetría de H3; pruebas sin red, Pi ni actuadores."""

from datetime import datetime, timedelta, timezone
import unittest

from robotica.contracts import ObservationQuality, SensorObservation
from robotica.mission_state import MissionPhase, MissionStatus
from robotica.sensor_ids import ULTRASONIC_FRONT
from robotica.telemetry import (
    ApiReportState,
    DistanceState,
    LocalDecision,
    build_telemetry,
)


NOW = datetime(2026, 11, 17, 19, 0, tzinfo=timezone.utc)


def mission(*, phase=MissionPhase.ACTIVE, connected=True) -> MissionStatus:
    return MissionStatus(
        phase=phase,
        active_start_id="start-1" if phase is MissionPhase.ACTIVE else None,
        local_link_connected=connected,
        reason="TEST",
        observed_at=NOW,
    )


def distance(*, value=40.0, observed_at=NOW, quality=ObservationQuality.VALID) -> SensorObservation:
    if quality is ObservationQuality.VALID:
        return SensorObservation(ULTRASONIC_FRONT, value, "cm", observed_at, quality, sequence=1)
    return SensorObservation(ULTRASONIC_FRONT, None, "cm", observed_at, quality, "TEST", sequence=1)


class TelemetryTests(unittest.TestCase):
    def build(self, **changes):
        parameters = {
            "mission": mission(),
            "distance": distance(),
            "local_decision": LocalDecision.OK,
            "api_state": ApiReportState.NOT_REQUESTED,
            "now": NOW,
            "max_distance_age": timedelta(seconds=1),
        }
        parameters.update(changes)
        return build_telemetry(**parameters)

    def test_recent_valid_distance_keeps_value_quality_and_timestamp(self):
        snapshot = self.build()

        self.assertEqual(snapshot.distance_state, DistanceState.FRESH)
        self.assertEqual(snapshot.distance_cm, 40.0)
        self.assertEqual(snapshot.distance_quality, ObservationQuality.VALID)
        self.assertEqual(snapshot.distance_observed_at, NOW)
        self.assertTrue(snapshot.local_link_connected)

    def test_old_distance_is_explicitly_stale_and_not_presented_as_current_value(self):
        snapshot = self.build(distance=distance(observed_at=NOW - timedelta(seconds=2)))

        self.assertEqual(snapshot.distance_state, DistanceState.STALE)
        self.assertIsNone(snapshot.distance_cm)
        self.assertEqual(snapshot.distance_observed_at, NOW - timedelta(seconds=2))

    def test_invalid_distance_is_explicitly_invalid_and_has_no_value(self):
        snapshot = self.build(distance=distance(quality=ObservationQuality.INVALID))

        self.assertEqual(snapshot.distance_state, DistanceState.INVALID)
        self.assertIsNone(snapshot.distance_cm)
        self.assertEqual(snapshot.distance_quality, ObservationQuality.INVALID)

    def test_non_positive_valid_ultrasonic_value_is_never_presented_as_current_distance(self):
        for value in (0.0, -1.0):
            with self.subTest(value=value):
                snapshot = self.build(distance=distance(value=value))

                self.assertEqual(snapshot.distance_state, DistanceState.INVALID)
                self.assertIsNone(snapshot.distance_cm)

    def test_unknown_distance_is_explicitly_unknown(self):
        snapshot = self.build(distance=distance(quality=ObservationQuality.UNKNOWN))

        self.assertEqual(snapshot.distance_state, DistanceState.UNKNOWN)
        self.assertIsNone(snapshot.distance_cm)

    def test_link_loss_remains_visible_in_telemetry(self):
        snapshot = self.build(mission=mission(phase=MissionPhase.SAFE_STOPPED, connected=False))

        self.assertFalse(snapshot.local_link_connected)
        self.assertEqual(snapshot.mission_phase, MissionPhase.SAFE_STOPPED)

    def test_api_failure_does_not_replace_local_decision(self):
        snapshot = self.build(local_decision=LocalDecision.INCIDENCIA, api_state=ApiReportState.UNAVAILABLE)

        self.assertEqual(snapshot.local_decision, LocalDecision.INCIDENCIA)
        self.assertEqual(snapshot.api_state, ApiReportState.UNAVAILABLE)

    def test_naive_now_or_invalid_maximum_age_is_rejected(self):
        with self.assertRaises(ValueError):
            self.build(now=datetime(2026, 11, 17, 19, 0))
        with self.assertRaises(ValueError):
            self.build(max_distance_age=timedelta(0))

    def test_wrong_distance_source_or_unit_is_rejected(self):
        wrong_source = SensorObservation("other", 40.0, "cm", NOW, ObservationQuality.VALID, sequence=1)
        wrong_unit = SensorObservation(ULTRASONIC_FRONT, 40.0, "mm", NOW, ObservationQuality.VALID, sequence=1)

        with self.assertRaises(ValueError):
            self.build(distance=wrong_source)
        with self.assertRaises(ValueError):
            self.build(distance=wrong_unit)


if __name__ == "__main__":
    unittest.main()
