"""Memoria corta de obstáculos y vigilante de huella; cola de voz del explorador; dedup de incidencias."""

from __future__ import annotations

import math
import random
import unittest
from dataclasses import replace

from robotica.explore import A_ADVANCE, A_BACK, A_STOP, A_TURN, ExploreCommand, ExploreConfig, ExploreInputs, Explorer
from robotica.obstacle_fusion import ObstacleView
from robotica.search_memory import MemoryConfig, MotionGuard, ObstacleMemory
from robotica.vision_obstacle import VisionAssessment

POSE = (0.0, 0.0, 0.0)  # eje trasero en el origen, mirando a +x


def command(action: str = A_TURN, speed: float = 0.3, steer: float = 25.0) -> ExploreCommand:
    return ExploreCommand(action, speed, steer, None, "ESQUIVAR", "test")


class MemoryTests(unittest.TestCase):
    def test_ultrasonido_guarda_un_punto_delante_del_sensor(self) -> None:
        memory = ObstacleMemory()
        memory.observe(0.0, POSE, 12.0, None, 0.0)
        self.assertEqual(len(memory), 3)  # el eco y dos puntos a los lados: se supone un obstáculo con ancho
        self.assertLess(memory.clearance(0.0, POSE, 0.0, False)[0], 1.0)  # el punto queda dentro del avance recto

    def test_camara_lateral_guarda_punto_hacia_ese_lado(self) -> None:
        memory = ObstacleMemory()
        vision = VisionAssessment(False, 0.0, None, "t", left=0.0, right=0.3)
        memory.observe(0.0, POSE, None, vision, 0.0)
        self.assertEqual(len(memory), 1)
        _, y, _ = memory._points[0]  # noqa: SLF001
        self.assertGreater(y, 0.0)  # derecha = y positiva en la convención del mapa

    def test_los_puntos_caducan_y_se_deduplican(self) -> None:
        memory = ObstacleMemory(MemoryConfig(ttl_s=5.0))
        memory.add(0.0, 30.0, 0.0)
        memory.add(1.0, 30.5, 0.0)
        self.assertEqual(len(memory), 1)
        self.assertEqual(memory.clearance(10.0, POSE, 0.0, False)[0], math.inf)

    def test_valores_no_finitos_se_ignoran(self) -> None:
        memory = ObstacleMemory()
        memory.add(0.0, float("nan"), 1.0)
        self.assertEqual(len(memory), 0)


class GuardTests(unittest.TestCase):
    def guard_with(self, *points: tuple[float, float]) -> MotionGuard:
        memory = ObstacleMemory()
        for x, y in points:
            memory.add(0.0, x, y)
        return MotionGuard(memory)

    def test_sin_memoria_no_toca_la_orden(self) -> None:
        cmd = command()
        self.assertEqual(MotionGuard(ObstacleMemory()).review(0.0, POSE, cmd), cmd)

    def test_giro_a_la_derecha_contra_una_esquina_recordada_cambia_de_lado(self) -> None:
        guard = self.guard_with((16.0, 20.0))  # esquina delante a la derecha, fuera del haz
        out = guard.review(0.0, POSE, command(A_TURN, 0.3, 25.0))
        self.assertNotEqual((out.action, out.steer_deg), (A_TURN, 25.0))
        clearance, _ = guard.memory.clearance(0.0, POSE, out.steer_deg, out.action == A_BACK)
        self.assertGreaterEqual(clearance, MemoryConfig().margin_cm - 0.01)
        self.assertEqual(guard.vetoes, 1)

    def test_marcha_atras_contra_un_punto_trasero_recordado_se_evita(self) -> None:
        guard = self.guard_with((-16.0, 0.0))
        out = guard.review(0.0, POSE, command(A_BACK, 0.3, 0.0))
        self.assertNotEqual(out.action, A_BACK)

    def test_rodeado_se_para(self) -> None:
        points = [(x, y) for x in (-14.0, 0.0, 14.0, 24.0) for y in (-14.0, 14.0)] + [(26.0, 0.0), (-14.0, 0.0)]
        guard = self.guard_with(*points)
        out = guard.review(0.0, POSE, command(A_ADVANCE, 0.4, 0.0))
        self.assertEqual((out.action, out.speed), (A_STOP, 0.0))

    def test_no_se_veta_alejarse_de_algo_ya_cercano(self) -> None:
        guard = self.guard_with((0.0, 12.0))  # pegado al costado derecho
        out = guard.review(0.0, POSE, command(A_ADVANCE, 0.4, -10.0))  # hacia la izquierda: se aleja
        self.assertEqual(out.action, A_ADVANCE)

    def test_cerca_de_lo_recordado_reduce_la_velocidad(self) -> None:
        guard = self.guard_with((0.0, 15.0))  # a 6,5 cm del costado: entre margen y margen de lentitud
        out = guard.review(0.0, POSE, command(A_ADVANCE, 0.5, 0.0))
        self.assertEqual(out.action, A_ADVANCE)
        self.assertLess(out.speed, 0.5)


def view(verdict: str = "LIBRE", cliff: str | None = None, distance: float = 200.0) -> ObstacleView:
    return ObstacleView(distance, "OK", None, cliff, verdict, 1.0, "t")


class VoiceQueueTests(unittest.TestCase):
    def test_aviso_recibido_no_se_pierde_si_una_esquiva_empieza_en_el_mismo_ciclo(self) -> None:
        explorer = Explorer(ExploreConfig(), rng=random.Random(1))
        heard = [explorer.step(ExploreInputs(0.0, view(), None, True)).speech]  # EN_MARCHA y luego ESPERANDO_AVISO
        heard.append(explorer.step(ExploreInputs(0.1, view(), None, True)).speech)
        heard.append(explorer.step(ExploreInputs(1.0, view("BLOQUEADO", cliff="precipicio"), None, False)).speech)
        for i in range(2, 6):
            heard.append(explorer.step(ExploreInputs(float(i), view(), None, False)).speech)
        heard = [h for h in heard if h]
        self.assertEqual(heard[:4], ["EN_MARCHA", "ESPERANDO_AVISO", "AVISO_RECIBIDO", "PRECIPICIO"])

    def test_fin_tiene_prioridad(self) -> None:
        explorer = Explorer(ExploreConfig(max_s=1.0), rng=random.Random(1))
        explorer.step(ExploreInputs(0.0, view(), None, False))
        cmd = explorer.step(ExploreInputs(2.0, view(), None, False))
        self.assertEqual((cmd.state, cmd.speech), ("FIN", "FIN"))


if __name__ == "__main__":
    unittest.main()
