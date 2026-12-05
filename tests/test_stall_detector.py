import unittest

from robotica.stall_detector import StallDetector


class FakeClock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


def make(clock: FakeClock) -> StallDetector:
    return StallDetector(window_s=2.0, min_change_cm=3.0, max_range_cm=150.0, monotonic=clock)


class StallDetectorTests(unittest.TestCase):
    def test_constant_distance_while_driving_is_stall(self):
        clock = FakeClock()
        d = make(clock)
        self.assertFalse(d.update(driving=True, distance_cm=100.0))
        clock.now = 1.9
        self.assertFalse(d.update(driving=True, distance_cm=100.5))
        clock.now = 2.0
        self.assertTrue(d.update(driving=True, distance_cm=100.0))

    def test_changing_distance_is_not_stall(self):
        clock = FakeClock()
        d = make(clock)
        for i, distance in enumerate([100.0, 95.0, 90.0, 85.0, 80.0]):
            clock.now = i * 1.5
            self.assertFalse(d.update(driving=True, distance_cm=distance))

    def test_not_driving_resets(self):
        clock = FakeClock()
        d = make(clock)
        d.update(driving=True, distance_cm=100.0)
        clock.now = 1.5
        d.update(driving=False, distance_cm=100.0)
        clock.now = 3.0
        self.assertFalse(d.update(driving=True, distance_cm=100.0))

    def test_out_of_range_is_not_evidence(self):
        clock = FakeClock()
        d = make(clock)
        for i in range(5):
            clock.now = i * 1.0
            self.assertFalse(d.update(driving=True, distance_cm=300.0))

    def test_invalid_reading_is_not_evidence(self):
        clock = FakeClock()
        d = make(clock)
        d.update(driving=True, distance_cm=100.0)
        clock.now = 3.0
        self.assertFalse(d.update(driving=True, distance_cm=None))
        self.assertFalse(d.update(driving=True, distance_cm=float("nan")))

    def test_invalid_config_raises(self):
        with self.assertRaises(ValueError):
            StallDetector(window_s=0, min_change_cm=3.0, max_range_cm=150.0)
        with self.assertRaises(ValueError):
            StallDetector(window_s=2.0, min_change_cm=float("inf"), max_range_cm=150.0)


if __name__ == "__main__":
    unittest.main()