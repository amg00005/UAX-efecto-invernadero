"""Pruebas del histograma polar (VFH+ simplificado)."""

import math
import unittest

from robotica.polar_histogram import free_side

POSE = (0.0, 0.0, 0.0)


def wall(x0, y0, x1, y1, n=30):
    return [(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n) for i in range(n + 1)]


class PolarHistogramTests(unittest.TestCase):
    def test_vacio_es_none(self) -> None:
        self.assertIsNone(free_side([], POSE))
        self.assertIsNone(free_side([(500.0, 0.0)], POSE))  # fuera de radio
        self.assertIsNone(free_side(None, POSE))

    def test_rincon_en_u_es_cero(self) -> None:
        pts = wall(0, -30, 60, -30) + wall(0, 30, 60, 30) + wall(60, -30, 60, 30)
        self.assertEqual(free_side(pts, POSE), 0)

    def test_pared_a_la_derecha_gira_a_la_izquierda(self) -> None:
        self.assertEqual(free_side(wall(-50, 25, 100, 25), POSE), -1)

    def test_pared_a_la_izquierda_gira_a_la_derecha(self) -> None:
        self.assertEqual(free_side(wall(-50, -25, 100, -25), POSE), 1)

    def test_pared_delante_con_hueco_a_la_izquierda(self) -> None:
        pts = wall(40, -5, 40, 60)  # y positivo = derecha
        self.assertEqual(free_side(pts, POSE), -1)

    def test_respeta_el_rumbo(self) -> None:
        pts = wall(25, -50, 25, 100)  # pared en x=25; robot mira a +y (90 deg): pared a su izquierda
        self.assertEqual(free_side(pts, (0.0, 0.0, 90.0)), 1)

    def test_entradas_raras(self) -> None:
        self.assertIsNone(free_side([(math.nan, 1.0), (1.0, math.inf)], POSE))
        self.assertIsNone(free_side([(10.0, 0.0)], (math.nan, 0.0, 0.0)))
        self.assertIsNone(free_side([(10.0, 0.0)], None))
        self.assertIsNone(free_side([("a", 1)], POSE))

    def test_acepta_generador(self) -> None:
        self.assertEqual(free_side((p for p in wall(-50, 25, 100, 25)), POSE), -1)


if __name__ == "__main__":
    unittest.main()
