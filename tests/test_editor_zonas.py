from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest


def editor():
    spec = importlib.util.spec_from_file_location("editor_zonas", Path("tools/editor_zonas.py"))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def zones() -> dict:
    return {"mapa": {"ancho_cm": 100, "alto_cm": 100}, "responsables": [
        {"id": "A", "alias": "Responsable A"}], "por_defecto": ["A"], "zonas": [
        {"id": "uno", "nombre": "Uno", "x_cm": [0, 50], "y_cm": [0, 100], "responsables": ["A"]},
        {"id": "dos", "nombre": "Dos", "x_cm": [50, 100], "y_cm": [0, 100], "responsables": ["A"]}]}


class EditorZonasTests(unittest.TestCase):
    def test_valida_formato_real_y_detecta_solape_y_hueco(self) -> None:
        tool = editor()
        self.assertEqual(tool.layout_warnings(zones()), ())
        broken = zones(); broken["zonas"][1]["x_cm"] = [40, 80]
        warnings = tool.layout_warnings(broken)
        self.assertTrue(any("SOLAPE" in item for item in warnings))
        self.assertTrue(any("HUECO" in item for item in warnings))

    def test_guarda_solo_json_validado_por_el_cargador(self) -> None:
        tool = editor()
        with TemporaryDirectory() as directory:
            target = Path(directory) / "zonas.json"
            tool.save_zones(target, zones())
            self.assertEqual(json.loads(target.read_text(encoding="utf-8"))["zonas"][0]["id"], "uno")
