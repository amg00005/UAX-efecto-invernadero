"""Pruebas del lanzador del modo búsqueda: validación, enrutado desde mission_cli y límites."""

from __future__ import annotations

import unittest
from unittest import mock

from robotica import mission_cli, search_cli


class SearchCliTests(unittest.TestCase):
    def parse(self, *argv: str):  # noqa: ANN201
        return search_cli.build_parser().parse_args(list(argv))

    def test_real_exige_ultrasonido_modelo_y_confirmaciones(self) -> None:
        self.assertEqual(search_cli.validate(self.parse()), "ULTRASONIDO_REQUIRED")
        self.assertEqual(search_cli.validate(self.parse("--ultrasonido", "D2:D3")), "MODELO_DIR_REQUIRED")
        args = self.parse("--ultrasonido", "D2:D3", "--modelo-dir", "m")
        self.assertEqual(search_cli.validate(args), "SUPERVISED_PHYSICAL_CONFIRMATION_REQUIRED")

    def test_real_exige_servo_verificado_para_girar(self) -> None:
        args = self.parse("--ultrasonido", "D2:D3", "--modelo-dir", "m", "--cableado-verificado",
                          "--zona-despejada-confirmada", "--interruptor-hat-accesible", "--avance-fisico-supervisado")
        self.assertEqual(search_cli.validate(args), "SEARCH_REQUIRES_VERIFIED_STEERING_SERVO")
        args.servo_verificado = True
        args.calibracion_grises = "g.json"
        self.assertIsNone(search_cli.validate(args))

    def test_simulado_no_exige_nada_fisico_ni_boton_hat(self) -> None:
        self.assertIsNone(search_cli.validate(self.parse("--simulado")))
        self.assertEqual(search_cli.validate(self.parse("--simulado", "--parada-boton-hat")),
                         "SIMULATION_CANNOT_USE_HAT_BUTTON")

    def test_velocidad_tope_y_valores_por_defecto(self) -> None:
        self.assertEqual(self.parse().velocidad, 0.5)
        self.assertEqual(self.parse().busqueda_aviso_max_s, 60.0)
        with self.assertRaises(SystemExit):
            with mock.patch("sys.stderr"):
                self.parse("--velocidad", "0.7")

    def test_sin_vuelta_desactiva_la_vuelta_a_la_salida(self) -> None:
        self.assertTrue(search_cli._search_config(self.parse()).homing.enabled)  # noqa: SLF001
        config = search_cli._search_config(self.parse("--sin-vuelta"))  # noqa: SLF001
        self.assertFalse(config.homing.enabled)  # el fin es FIN:TIEMPO_AGOTADO como antes
        self.assertIsNone(search_cli.validate(self.parse("--simulado", "--sin-vuelta")))

    def test_bateria_sin_dato_desde_el_arranque_solo_cuenta_si_el_preflight_no_se_omitio(self) -> None:
        self.assertTrue(search_cli._search_config(self.parse()).battery_required)  # noqa: SLF001
        omitted = self.parse("--sin-preflight-autorizado-por", "Ana")
        self.assertFalse(search_cli._search_config(omitted).battery_required)  # noqa: SLF001

    def test_mission_cli_enruta_modo_busqueda(self) -> None:
        with mock.patch("robotica.search_cli.main", return_value=0) as search_main:
            self.assertEqual(mission_cli.main(["--modo", "busqueda", "--simulado"]), 0)
            search_main.assert_called_once_with(["--simulado"])
            search_main.reset_mock()
            self.assertEqual(mission_cli.main(["--modo=busqueda", "--velocidad", "0.4"]), 0)
            search_main.assert_called_once_with(["--velocidad", "0.4"])

    def test_otros_modos_no_se_enrutan(self) -> None:
        self.assertIsNone(mission_cli._search_argv(["--modo", "esperar"]))  # noqa: SLF001


if __name__ == "__main__":
    unittest.main()
