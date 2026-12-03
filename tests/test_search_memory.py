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
        guard.memory.observe(0.0, POSE, 60.0, None, 0.0)  # delante se ha mirado: libre
        out = guard.review(0.0, POSE, command(A_ADVANCE, 0.4, -10.0))  # hacia la izquierda: se aleja
        self.assertEqual(out.action, A_ADVANCE)

    def test_cerca_de_lo_recordado_reduce_la_velocidad(self) -> None:
        guard = self.guard_with((0.0, 15.0))  # a 6,5 cm del costado: entre margen y margen de lentitud
        out = guard.review(0.0, POSE, command(A_ADVANCE, 0.5, 0.0))
        self.assertEqual(out.action, A_ADVANCE)
        self.assertLess(out.speed, 0.5)


class NeverInvertDirectionTests(unittest.TestCase):
    """S3/S4: el guardián solo cambia dentro del mismo sentido o PARA; jamás invierte avance <-> marcha atrás."""

    WALL_AHEAD = [(x, y) for x in (22.0, 30.0) for y in range(-20, 21, 5)]
    WALL_BEHIND = [(x, y) for x in (-22.0, -30.0) for y in range(-20, 21, 5)]

    def guard_with(self, points: list[tuple[float, float]]) -> MotionGuard:
        memory = ObstacleMemory()
        for x, y in points:
            memory.add(0.0, float(x), float(y))
        return MotionGuard(memory)

    def test_avance_vetado_con_atras_libre_para_en_vez_de_retroceder(self) -> None:
        for action in (A_ADVANCE, A_TURN):
            out = self.guard_with(self.WALL_AHEAD).review(0.0, POSE, command(action, 0.3, 0.0))
            self.assertEqual((out.action, out.speed), (A_STOP, 0.0), action)

    def test_marcha_atras_vetada_con_delante_libre_para_en_vez_de_avanzar(self) -> None:
        out = self.guard_with(self.WALL_BEHIND).review(0.0, POSE, command(A_BACK, 0.3, 0.0))
        self.assertEqual((out.action, out.speed), (A_STOP, 0.0))

    def test_ninguna_alternativa_invierte_el_sentido(self) -> None:
        for points in (self.WALL_AHEAD, self.WALL_BEHIND, [(16.0, 20.0)], [(-16.0, 0.0)], [(12.0, 14.0), (12.0, -14.0)]):
            for action in (A_ADVANCE, A_TURN, A_BACK):
                for steer in (-25.0, 0.0, 25.0):
                    out = self.guard_with(points).review(0.0, POSE, command(action, 0.3, steer))
                    if out.action == A_STOP:
                        continue
                    self.assertEqual(out.action == A_BACK, action == A_BACK, (points[:1], action, steer, out.action))

    def test_con_precipicio_nada_hacia_delante(self) -> None:
        guard = self.guard_with([(16.0, 20.0)])
        for action in (A_ADVANCE, A_TURN):
            out = guard.review(0.0, POSE, command(action, 0.3, 0.0), cliff=True)
            self.assertEqual((out.action, out.speed), (A_STOP, 0.0), action)
        out = MotionGuard(ObstacleMemory()).review(0.0, POSE, command(A_ADVANCE, 0.3, 0.0), cliff=True)
        self.assertEqual((out.action, out.speed), (A_STOP, 0.0))  # incluso sin memoria
        back = MotionGuard(ObstacleMemory()).review(0.0, POSE, command(A_BACK, 0.3, 0.0), cliff=True)
        self.assertEqual((back.action, back.speed), (A_BACK, 0.3))  # alejarse del borde hacia atrás sí vale


class BestClearanceTests(unittest.TestCase):
    """A: entre las alternativas permitidas gana la de MAYOR holgura; nunca una por debajo del margen (5 cm)."""

    class Stub:
        def __init__(self, table: dict[float, float], default: float = 1.0) -> None:
            self.table, self.default = table, default

        def __len__(self) -> int:
            return 1

        def clearance(self, now, pose, steer, reverse):  # noqa: ANN001, ANN201
            value = self.table.get(round(steer, 1), self.default)
            return value, 20.0

        def observed(self, now, pose, steer):  # noqa: ANN001, ANN201
            return True

    def review(self, table: dict[float, float], steer: float = 25.0, default: float = 1.0):  # noqa: ANN201
        guard = MotionGuard(self.Stub(table, default))
        return guard.review(0.0, POSE, command(A_TURN, 0.3, steer))

    def test_elige_la_alternativa_de_mayor_holgura(self) -> None:
        out = self.review({25.0: 1.0, -25.0: 5.5, 0.0: 30.0, 15.0: 12.0, -15.0: 8.0})
        self.assertEqual((out.action, out.steer_deg), (A_TURN, 0.0))

    def test_no_acepta_una_alternativa_por_debajo_del_margen_prefiere_parar(self) -> None:
        out = self.review({25.0: 1.0, -25.0: 4.0, 0.0: 3.6, 15.0: 4.9, -15.0: 4.2})  # todas entre 3,5 y 5 cm
        self.assertEqual((out.action, out.speed), (A_STOP, 0.0))


class UnobservedAdvanceTests(unittest.TestCase):
    def test_el_guardian_frena_el_avance_nuevo_hacia_un_sitio_no_observado(self) -> None:
        memory = ObstacleMemory()
        memory.add(0.0, 16.0, 20.0)  # esquina delante a la derecha: veta el giro a la derecha
        out = MotionGuard(memory).review(0.0, POSE, command(A_TURN, 0.3, 25.0))
        if out.action not in (A_BACK, A_STOP) and out.steer_deg != 25.0:
            self.assertLess(out.speed, 0.3)  # nunca a la misma velocidad hacia donde nadie ha mirado

    def test_si_se_miro_hacia_ese_lado_el_cambio_hacia_delante_vale(self) -> None:
        memory = ObstacleMemory()
        memory.add(0.0, 16.0, 20.0)
        memory.observe(0.0, POSE, 60.0, VisionAssessment(False, 0.0, None, "t"), -25.0)  # cámara mirando a la izquierda
        out = MotionGuard(memory).review(0.0, POSE, command(A_TURN, 0.3, 25.0))
        self.assertNotEqual((out.action, out.steer_deg), (A_TURN, 25.0))

    def test_observado_caduca_y_exige_mirar_hacia_ese_rumbo(self) -> None:
        memory = ObstacleMemory()
        memory.observe(0.0, POSE, 60.0, None, 0.0)
        self.assertTrue(memory.observed(1.0, POSE, 0.0))
        self.assertFalse(memory.observed(1.0, POSE, -25.0))  # giro marcado: apunta fuera del haz mirado
        self.assertFalse(memory.observed(60.0, POSE, 0.0))

    def test_lo_que_ve_la_camara_a_los_lados_persiste_mas(self) -> None:
        memory = ObstacleMemory()
        memory.observe(0.0, POSE, None, VisionAssessment(False, 0.0, None, "t", left=0.0, right=0.3), 0.0)
        self.assertEqual(len(memory.points(7.0)), 1)  # sigue vivo pasado ttl_s (6 s)


class MemoryQueryTests(unittest.TestCase):
    def test_points_devuelve_solo_los_vigentes_como_copia(self) -> None:
        memory = ObstacleMemory(MemoryConfig(ttl_s=5.0))
        memory.add(0.0, 30.0, 0.0)
        memory.add(0.0, 50.0, 10.0, ttl_s=100.0)
        self.assertEqual(memory.points(1.0), [(30.0, 0.0), (50.0, 10.0)])
        self.assertEqual(memory.points(10.0), [(50.0, 10.0)])  # el primero ya caducó
        memory.points(1.0).clear()
        self.assertEqual(len(memory), 2)  # es una copia

    def test_forget_near_olvida_solo_lo_cercano(self) -> None:
        memory = ObstacleMemory()
        for x in (10.0, 20.0, 90.0):
            memory.add(0.0, x, 0.0)
        self.assertEqual(memory.forget_near(POSE, 30.0), 2)
        self.assertEqual(memory.points(0.0), [(90.0, 0.0)])

    def test_forget_near_conserva_lo_pegado_al_chasis(self) -> None:
        memory = ObstacleMemory()
        for x in (10.0, 20.0, 40.0, 90.0):
            memory.add(0.0, x, 0.0)
        self.assertEqual(memory.forget_near(POSE, 60.0, keep_cm=25.0), 1)  # solo olvida el de 40 cm
        self.assertEqual(sorted(memory.points(0.0)), [(10.0, 0.0), (20.0, 0.0), (90.0, 0.0)])

    def test_forget_near_ignora_entradas_no_finitas(self) -> None:
        memory = ObstacleMemory()
        memory.add(0.0, 10.0, 0.0)
        self.assertEqual(memory.forget_near((float("nan"), 0.0, 0.0), 30.0), 0)
        self.assertEqual(memory.forget_near(POSE, float("inf")), 0)
        self.assertEqual(len(memory), 1)


class SlowdownZoneTests(unittest.TestCase):
    def guard_with(self, *points: tuple[float, float]) -> MotionGuard:
        memory = ObstacleMemory()
        for x, y in points:
            memory.add(0.0, x, y)
        return MotionGuard(memory)

    def test_la_velocidad_baja_gradualmente_dentro_de_la_zona_de_frenado(self) -> None:
        speeds = []
        for lateral in (8.5 + 9.0, 8.5 + 7.0, 8.5 + 5.8, 8.5 + 5.2):  # separación 9; 7; 5,8; 5,2 cm (>= margen)
            out = self.guard_with((0.0, lateral)).review(0.0, POSE, command(A_ADVANCE, 0.5, 0.0))
            self.assertEqual(out.action, A_ADVANCE)
            speeds.append(out.speed)
        self.assertEqual(speeds, sorted(speeds, reverse=True))
        self.assertLess(speeds[-1], speeds[0])
        self.assertTrue(all(speed <= 0.5 for speed in speeds))

    def test_nunca_sube_la_velocidad(self) -> None:
        out = self.guard_with((0.0, 15.0)).review(0.0, POSE, command(A_ADVANCE, 0.1, 0.0))
        self.assertLessEqual(out.speed, 0.1)

    def test_fuera_de_la_zona_no_toca_la_velocidad(self) -> None:
        out = self.guard_with((0.0, 40.0)).review(0.0, POSE, command(A_ADVANCE, 0.5, 0.0))
        self.assertEqual(out.speed, 0.5)

    def test_parada_solo_cuando_no_hay_alternativa(self) -> None:
        guard = self.guard_with((0.0, 14.0))  # a 5,5 cm del costado: frena pero no para
        self.assertEqual(guard.review(0.0, POSE, command(A_ADVANCE, 0.4, 0.0)).action, A_ADVANCE)
        self.assertEqual(guard.consecutive_stops, 0)


class VetoCounterTests(unittest.TestCase):
    SURROUNDED = [(x, y) for x in (-14.0, 0.0, 14.0, 24.0) for y in (-14.0, 14.0)] + [(26.0, 0.0), (-14.0, 0.0)]

    def guard(self, points) -> MotionGuard:  # noqa: ANN001
        memory = ObstacleMemory()
        for x, y in points:
            memory.add(0.0, x, y)
        return MotionGuard(memory)

    def test_vetos_y_paradas_seguidas_se_acumulan(self) -> None:
        guard = self.guard(self.SURROUNDED)
        for expected in (1, 2, 3):
            guard.review(0.0, POSE, command(A_ADVANCE, 0.4, 0.0))
            self.assertEqual((guard.consecutive_vetoes, guard.consecutive_stops), (expected, expected))

    def test_una_orden_aceptada_reinicia_la_racha(self) -> None:
        guard = self.guard(self.SURROUNDED)
        guard.review(0.0, POSE, command(A_ADVANCE, 0.4, 0.0))
        guard.review(0.0, (500.0, 500.0, 0.0), command(A_ADVANCE, 0.4, 0.0))  # lejos de todo
        self.assertEqual((guard.consecutive_vetoes, guard.consecutive_stops), (0, 0))

    def test_un_veto_con_alternativa_no_cuenta_como_parada(self) -> None:
        guard = self.guard([(16.0, 20.0)])
        guard.review(0.0, POSE, command(A_TURN, 0.3, 25.0))
        self.assertEqual((guard.consecutive_vetoes, guard.consecutive_stops), (1, 0))

    def test_las_ordenes_sin_movimiento_no_reinician_y_reset_vetoes_si(self) -> None:
        guard = self.guard(self.SURROUNDED)
        guard.review(0.0, POSE, command(A_ADVANCE, 0.4, 0.0))
        guard.review(0.0, POSE, command(A_STOP, 0.0, 0.0))
        self.assertEqual(guard.consecutive_vetoes, 1)
        guard.reset_vetoes()
        self.assertEqual((guard.consecutive_vetoes, guard.consecutive_stops), (0, 0))
        self.assertEqual(guard.vetoes, 1)  # el total no se toca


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
