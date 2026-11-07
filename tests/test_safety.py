"""Invariantes de seguridad lógica que no dependen de la marca del robot.

Los valores numéricos son de prueba, no medidas del robot.
"""

import math
import unittest

from robotica.safety import movement_allowed

VALID = {
    "emergency_stop": False,
    "network_connected": True,
    "obstacle_cm": 100,
    "obstacle_age_s": 0.1,
    "minimum_obstacle_cm": 25,
    "max_obstacle_age_s": 0.5,
}


def allowed(**overrides):
    return movement_allowed(**{**VALID, **overrides})


class SafetyTests(unittest.TestCase):
    def test_emergency_stop_blocks_motion_even_with_clear_path(self):
        self.assertFalse(allowed(emergency_stop=True))

    def test_link_loss_blocks_motion_even_with_clear_path(self):
        self.assertFalse(allowed(network_connected=False))

    def test_non_boolean_flags_block_motion(self):
        for value in ("false", "true", 0, 1, None):
            with self.subTest(network_connected=value):
                self.assertFalse(allowed(network_connected=value))
            with self.subTest(emergency_stop=value):
                self.assertFalse(allowed(emergency_stop=value))

    def test_fresh_clear_reading_allows_new_order(self):
        self.assertTrue(allowed())

    def test_distance_equal_to_threshold_blocks_motion(self):
        self.assertFalse(allowed(obstacle_cm=25))

    def test_invalid_distances_block_motion(self):
        for value in (None, 0, -1, math.nan, math.inf, -math.inf, True, "100", 10**1000):
            with self.subTest(obstacle_cm=value):
                self.assertFalse(allowed(obstacle_cm=value))

    def test_stale_or_unknown_reading_blocks_motion(self):
        for value in (None, 0.6, -0.1, math.nan, math.inf, True, 10**1000):
            with self.subTest(obstacle_age_s=value):
                self.assertFalse(allowed(obstacle_age_s=value))

    def test_reading_at_age_limit_is_still_valid(self):
        self.assertTrue(allowed(obstacle_age_s=0.5))

    def test_invalid_thresholds_raise_even_when_stopped(self):
        for name in ("minimum_obstacle_cm", "max_obstacle_age_s"):
            for value in (0, -1, math.nan, math.inf, True, "25", 10**1000):
                with self.subTest(name=name, value=value):
                    with self.assertRaises(ValueError):
                        allowed(emergency_stop=True, **{name: value})


if __name__ == "__main__":
    unittest.main()
