"""--sin-eco-es-libre: sin eco del ultrasonido el robot avanza; una lectura válida cercana sigue parando."""

from __future__ import annotations

import unittest

from robotica.mission_cli import _parser as build_parser
from robotica.mission_runner import MissionConfig
from test_mission_runner import World, build, start_at


def _forward(world) -> list:
    return [e for e in world.events if e[0] == "forward" and e[1] > 0]


class SinEcoLibreTests(unittest.TestCase):
    def test_sin_eco_por_defecto_el_robot_no_avanza(self):
        world = World(distances=lambda t: None)
        runner = build(world, drive_s=3.0)
        start_at(world, 0.2)
        world.exit_at = 3.0
        runner.run()
        self.assertEqual(_forward(world), [])
        self.assertTrue(any("SIN LECTURA VÁLIDA" in line for line in runner.logs))

    def test_sin_eco_con_la_opcion_el_robot_avanza(self):
        world = World(distances=lambda t: None)
        runner = build(world, drive_s=3.0, no_echo_is_clear=True)
        start_at(world, 0.2)
        world.exit_at = 5.0
        runner.run()
        self.assertTrue(_forward(world))
        self.assertFalse(any("SIN LECTURA VÁLIDA" in line for line in runner.logs))

    def test_con_la_opcion_una_lectura_valida_cercana_sigue_parando(self):
        # sin eco hasta 1,5 s; después una mano a 10 cm (por debajo de stop_cm=20)
        world = World(distances=lambda t: None if t < 1.5 else 10.0)
        runner = build(world, drive_s=10.0, no_echo_is_clear=True)
        start_at(world, 0.2)
        world.exit_at = 3.0
        runner.run()
        self.assertTrue(_forward(world))
        last_move = max(i for i, e in enumerate(world.events) if e[0] == "forward" and e[1] > 0)
        self.assertIn(("stop",), world.events[last_move:])
        self.assertEqual(world.bus.latest()["sensors"]["speed"], 0.0)

    def test_con_la_opcion_un_fallo_del_lector_sigue_parando(self):
        # El lector real convierte una excepción del backend (I2C/GPIO) en UNKNOWN: eso NO es «sin eco».
        from datetime import datetime, timezone
        from robotica.contracts import ObservationQuality, SensorObservation
        world = World(distances=lambda t: None)
        runner = build(world, drive_s=3.0, no_echo_is_clear=True)
        runner._hooks.read_distance = lambda: SensorObservation(
            "ultrasonic_front", None, "cm", datetime.now(timezone.utc), ObservationQuality.UNKNOWN,
            "BACKEND_READ_ERROR")
        start_at(world, 0.2)
        world.exit_at = 3.0
        runner.run()
        self.assertEqual(_forward(world), [])
        self.assertTrue(any("SIN LECTURA VÁLIDA" in line for line in runner.logs))

    def test_con_la_opcion_un_bloque_que_deja_de_dar_eco_no_hace_reanudar(self):
        # Bloque a 10 cm (para) y después sin eco con el bloque delante (muy cerca, inclinado o blando).
        world = World(distances=lambda t: 150.0 if t < 1.0 else (10.0 if t < 1.5 else None))
        runner = build(world, drive_s=10.0, no_echo_is_clear=True)
        start_at(world, 0.2)
        world.exit_at = 5.0
        runner.run()
        moves = [i for i, e in enumerate(world.events) if e[0] == "forward" and e[1] > 0]
        self.assertTrue(moves)  # avanzó al principio con la vía libre
        stopped_at = next(i for i in range(moves[0], len(world.events)) if world.events[i][0] == "stop")
        later = [e for e in world.events[stopped_at:] if e[0] == "forward" and e[1] > 0]
        self.assertEqual(later, [], "reanudó contra el bloque al perder el eco")
        self.assertGreaterEqual(len(world.events) - stopped_at, 20)  # siguió parado hasta el final

    def test_con_la_opcion_el_panel_avisa_de_que_no_hay_eco(self):
        world = World(distances=lambda t: None)
        runner = build(world, drive_s=2.0, no_echo_is_clear=True)
        start_at(world, 0.2)
        world.exit_at = 1.5
        runner.run()
        self.assertIn("SIN ECO", runner._sensor_warning or "")

    def test_sin_la_opcion_lecturas_alternas_sin_eco_dejan_arrancar(self):
        # Causa real de «no arrancaba»: parado, cada lectura sin eco reiniciaba la cuenta de vía libre.
        world = World(distances=lambda t: 150.0 if int(round(t * 10)) % 2 == 0 else None)
        runner = build(world, drive_s=3.0)
        start_at(world, 0.2)
        world.exit_at = 4.0
        runner.run()
        self.assertTrue(_forward(world))

    def test_sin_la_opcion_alternas_con_el_bloque_delante_no_arranca(self):
        world = World(distances=lambda t: 10.0 if int(round(t * 10)) % 2 == 0 else None)
        runner = build(world, drive_s=3.0)
        start_at(world, 0.2)
        world.exit_at = 4.0
        runner.run()
        self.assertEqual(_forward(world), [])

    def test_config_exige_booleano(self):
        with self.assertRaises(ValueError):
            MissionConfig(drive_s=2.0, no_echo_is_clear="si")

    def test_opcion_cli(self):
        args = build_parser().parse_args(["--modo", "linea", "--sin-eco-es-libre"])
        self.assertTrue(args.sin_eco_es_libre)
        self.assertFalse(build_parser().parse_args(["--modo", "linea"]).sin_eco_es_libre)


if __name__ == "__main__":
    unittest.main()
