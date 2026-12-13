"""Voz en la misión de línea (H4): cada evento de la misión dice su frase."""

from __future__ import annotations

import unittest

from robotica.mission_voice import MissionVoice, voice_event_for
from robotica.voice import EVENTS, render_phrase


class FakeVoice:
    def __init__(self, fail: bool = False) -> None:
        self.said: list[str] = []
        self.fail = fail

    def say(self, event: str, **params: object) -> bool:
        if self.fail:
            raise RuntimeError("altavoz roto")
        self.said.append(event)
        return True


class VoiceEventMappingTests(unittest.TestCase):
    def test_mission_events_map_to_known_phrases(self) -> None:
        cases = {
            "START_ACCEPTED:abc123": "MISION_EN_MARCHA",
            "OBSTACLE_HOLD": "OBSTACULO_PARO",
            "RESUMED": "SIGO",
            "STATION_REACHED": "BAHIA",
            "STATION_BY_OBSTACLE": "BAHIA",
            "LOCAL_DECISION:OK": "ZONA_LIMPIA",
            "LOCAL_DECISION:INCIDENCIA": "INCIDENCIA",
            "SAFE_STOPPED:MISSION_COMPLETE": "FIN_MISION",
            "SAFE_STOPPED:PANEL_STOP": "PARADA",
            "SAFE_STOPPED:LINK_LOST": "PARADA_ENLACE",
            "STOPPED:MISSION_COMPLETE": "FIN_MISION",
            "STOPPED:PANEL_STOP": "PARADA",
            "BLOCKED:LINE_LOST": "LINEA_PERDIDA",
            "BLOCKED:LINE_NOT_SEEN_TIMEOUT": "LINEA_PERDIDA",
            "BLOCKED:LINE_RECOVERY_EXHAUSTED": "LINEA_PERDIDA",
            "BLOCKED:CLIFF": "PARADA",
            "START_REJECTED:abc:SUPERVISOR_NOT_READY": "NO_ARRANCO_SUPERVISOR",
        }
        for event, expected in cases.items():
            with self.subTest(event=event):
                self.assertEqual(voice_event_for(event), expected)
                self.assertIn(expected, EVENTS)
                self.assertTrue(render_phrase(expected, {}))

    def test_specific_reasons_get_specific_phrases(self) -> None:
        cases = {
            "START_REJECTED:abc:SUPERVISOR_NOT_READY:BOOT": "NO_ARRANCO_SUPERVISOR",
            "START_REJECTED:abc:LINK_NOT_ALIVE": "NO_ARRANCO_ENLACE",
            "START_REJECTED:abc:BATTERY_LOW": "NO_ARRANCO_BATERIA",
            "START_REJECTED:abc:INCIDENT_NOT_ACKNOWLEDGED": "NO_ARRANCO_INCIDENCIA",
            "START_REJECTED:abc:STALE_START": "NO_ARRANCO",
            "STOPPED:LINK_LOST": "PARADA_ENLACE",
            "SAFE_STOPPED:STOPPED:LINK_LOST": "PARADA_ENLACE",
            "BLOCKED:ALL_LINE_TIMEOUT": "SIN_SUELO",
            "BLOCKED:EARLY_STATION_MARK": "MARCA_ANTICIPADA",
            "BLOCKED:STALL_DETECTED": "ATASCADO_PARO",
            "STALL_DETECTED": "ATASCADO_PARO",
            "LINK_LOST_PAUSED": "ENLACE_PAUSA",
            "LINK_RESUMED:abc": "ENLACE_REANUDA",
            "START_REJECTED:abc:LINK_NOT_STABLE": "ENLACE_ESPERA",
            "HOLD:SENSOR_INVALID": "SENSOR_DISTANCIA",
        }
        for event, expected in cases.items():
            with self.subTest(event=event):
                self.assertEqual(voice_event_for(event), expected)
                self.assertTrue(render_phrase(expected, {}))

    def test_unrelated_events_are_silent(self) -> None:
        for event in ("MOVING", "HOLD:WAITING", "FINAL_STATE:BAHIA_LIMPIA", "INCIDENT_ACK", "", None, 42):
            with self.subTest(event=event):
                self.assertIsNone(voice_event_for(event))  # type: ignore[arg-type]


class MissionVoiceTests(unittest.TestCase):
    def test_says_mapped_event(self) -> None:
        voice = FakeVoice()
        MissionVoice(voice)("OBSTACLE_HOLD")
        self.assertEqual(voice.said, ["OBSTACULO_PARO"])

    def test_ignores_unmapped_event(self) -> None:
        voice = FakeVoice()
        MissionVoice(voice)("MOVING")
        self.assertEqual(voice.said, [])

    def test_broken_voice_never_raises(self) -> None:
        MissionVoice(FakeVoice(fail=True))("OBSTACLE_HOLD")  # no debe lanzar


class RunnerOnEventHookTests(unittest.TestCase):
    def test_hooks_have_on_event_default(self) -> None:
        from robotica.mission_runner import MissionHooks

        hooks = MissionHooks(read_distance=lambda: None, drive=object(), steering=object())
        hooks.on_event("START_ACCEPTED:x")  # por defecto no hace nada


if __name__ == "__main__":
    unittest.main()
