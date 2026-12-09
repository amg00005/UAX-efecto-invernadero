import csv
import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

from robotica.local_inference import LocalInferenceResult

ROOT = Path(__file__).resolve().parents[1]
HEADER = "id,archivo,etiqueta_humana,objeto,iluminacion,distancia_cm,autor_alias,opinion_api\n"


def tool():
    spec = importlib.util.spec_from_file_location("validar_modelo_escenas", ROOT / "tools" / "validar_modelo_escenas.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def result(label, confidence, reason=None, latency=20.0):
    ok = label == "sin_residuo"
    return LocalInferenceResult(
        "OK" if ok else "INCIDENCIA", confidence, latency,
        reason or ("CLASSIFIED" if ok else "WASTE_DETECTED"), {label: confidence}, "sha", label, True)


class FakeModel:
    """Decide por nombre de archivo; guarda las rutas pedidas (sin modelo real ni red)."""

    def __init__(self, table):
        self.table, self.calls = table, []

    def __call__(self, path):
        self.calls.append(Path(path).name)
        value = self.table[Path(path).name]
        if isinstance(value, Exception):
            raise value
        return value


class ValidarModeloTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)

    def write(self, rows, header=HEADER, images=True):
        for row in rows:
            if images and row.split(",")[1] != "falta.jpg":
                (self.dir / row.split(",")[1]).write_bytes(b"x")
        path = self.dir / "ref.csv"
        path.write_text(header + "\n".join(rows) + "\n", encoding="utf-8")
        return path

    def run_tool(self, rows, table, **kw):
        t = tool()
        refs = t.read_reference(self.write(rows))
        model = FakeModel(table)
        return t, t.evaluate(refs, self.dir, model, **kw), model

    def test_matriz_y_metricas(self):
        rows = ["1,a.jpg,OK,,n,30,x,", "2,b.jpg,OK,,n,30,x,", "3,c.jpg,INCIDENCIA,botella,n,30,x,",
                "4,d.jpg,INCIDENCIA,caja,n,30,x,", "5,e.jpg,INCIDENCIA,lata,n,30,x,"]
        table = {"a.jpg": result("sin_residuo", .95), "b.jpg": result("carton_papel", .9),
                 "c.jpg": result("plastico", .9), "d.jpg": result("sin_residuo", .9),
                 "e.jpg": result("metal", .5, "LOW_CONFIDENCE")}
        t, results, _ = self.run_tool(rows, table)
        s = t.summarize(results)
        self.assertEqual(s["matriz"], {"tn": 1, "fp": 1, "fn": 1, "tp": 2})
        self.assertAlmostEqual(s["precision"], 2 / 3)
        self.assertAlmostEqual(s["recall"], 2 / 3)
        self.assertAlmostEqual(s["f1"], 2 / 3)
        self.assertEqual(s["falsos_ok"], 1)
        self.assertEqual(s["tasa_falso_incidencia_suelo_limpio"], 0.5)
        self.assertEqual(s["no_evaluadas"], 0)

    def test_usa_la_decision_real_de_la_mision(self):
        # Una foto con confianza baja es INCIDENCIA aunque la clase sea sin_residuo.
        t, results, _ = self.run_tool(["1,a.jpg,OK,,n,30,x,"], {"a.jpg": result("sin_residuo", .5, "LOW_CONFIDENCE")})
        self.assertEqual(results[0].decision, "INCIDENCIA")
        self.assertFalse(results[0].acierto)

    def test_sin_division_por_cero(self):
        t, results, _ = self.run_tool(["1,a.jpg,OK,,n,30,x,"], {"a.jpg": result("sin_residuo", .9)})
        s = t.summarize(results)
        self.assertIsNone(s["precision"])
        self.assertIsNone(s["recall"])
        self.assertIsNone(s["f1"])
        self.assertEqual(s["tasa_falso_incidencia_suelo_limpio"], 0.0)

    def test_percentiles_de_latencia(self):
        rows = [f"{i},{i}.jpg,OK,,n,30,x," for i in range(1, 21)]
        table = {f"{i}.jpg": result("sin_residuo", .9, latency=float(i)) for i in range(1, 21)}
        t, results, _ = self.run_tool(rows, table)
        lat = t.summarize(results)["latencia_ms"]
        self.assertEqual((lat["p50"], lat["p95"]), (10.0, 19.0))

    def test_fallo_del_modelo_se_conserva_y_no_aborta(self):
        rows = ["1,a.jpg,INCIDENCIA,x,n,30,x,", "2,b.jpg,OK,,n,30,x,"]
        table = {"a.jpg": RuntimeError("boom"), "b.jpg": result("sin_residuo", .9)}
        t, results, _ = self.run_tool(rows, table)
        self.assertEqual(len(results), 2)
        self.assertEqual(results[1].decision, "OK")
        report = t.markdown_report(t.summarize(results), results)
        self.assertIn("FALLOS", report)
        self.assertIn("a.jpg", report)

    def test_imagen_ausente_va_a_no_evaluadas(self):
        t = tool()
        refs = t.read_reference(self.write(["1,falta.jpg,OK,,n,30,x,"]))
        model = FakeModel({})
        results = t.evaluate(refs, self.dir, model)
        s = t.summarize(results)
        self.assertEqual(s["no_evaluadas"], 1)
        self.assertEqual(sum(s["matriz"].values()), 0)
        self.assertEqual(model.calls, [])
        self.assertIn("falta.jpg", t.markdown_report(s, results))

    def test_discrepancia_api_es_aparte_y_no_cambia_metricas(self):
        rows = ["1,a.jpg,INCIDENCIA,x,n,30,x,OK", "2,b.jpg,OK,,n,30,x,"]
        table = {"a.jpg": result("plastico", .9), "b.jpg": result("sin_residuo", .9)}
        t, results, _ = self.run_tool(rows, table)
        s = t.summarize(results)
        self.assertEqual(s["matriz"], {"tn": 1, "fp": 0, "fn": 0, "tp": 1})
        self.assertEqual(s["discrepancias_api"]["con_opinion"], 1)
        self.assertEqual(s["discrepancias_api"]["distinta_de_local"], 1)
        self.assertEqual(s["discrepancias_api"]["distinta_de_humana"], 1)
        self.assertIn("indicio", t.markdown_report(s, results).lower())

    def test_csv_invalido(self):
        t = tool()
        with self.assertRaises(ValueError):
            t.read_reference(self.write(["1,a.jpg,TAL VEZ,,n,30,x,"]))
        with self.assertRaises(ValueError):
            t.read_reference(self.write(["1,a.jpg,OK,,n,30,x,", "1,b.jpg,OK,,n,30,x,"]))
        with self.assertRaises(ValueError):
            t.read_reference(self.write(["1,a.jpg,OK"], header="id,archivo,etiqueta_humana\n"))
        with self.assertRaises(ValueError):
            t.read_reference(self.write(["1,../a.jpg,OK,,n,30,x,"]))

    def test_main_escribe_salidas_sin_red(self):
        ref = self.write(["1,a.jpg,OK,,n,30,x,", "2,b.jpg,INCIDENCIA,x,n,30,x,"])
        out_dir = self.dir / "salida"
        table = {"a.jpg": result("carton_papel", .9), "b.jpg": result("plastico", .9)}
        lines = []
        code = tool().main(["--referencia", str(ref), "--imagenes", str(self.dir), "--salida", str(out_dir)],
                           classify=FakeModel(table), out=lines.append)
        self.assertEqual(code, 0)
        self.assertTrue((out_dir / "informe.md").is_file())
        self.assertTrue((out_dir / "resumen.json").is_file())
        with (out_dir / "por_imagen.csv").open(encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual([r["acierto"] for r in rows], ["NO", "SI"])
        self.assertEqual(rows[0]["decision"], "INCIDENCIA")
        self.assertEqual(rows[0]["clase"], "carton_papel")
        self.assertIn("FALLOS", (out_dir / "informe.md").read_text(encoding="utf-8"))

    def test_main_error_de_uso(self):
        code = tool().main(["--referencia", str(self.dir / "no.csv"), "--imagenes", str(self.dir)],
                           classify=FakeModel({}), out=lambda _: None)
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
