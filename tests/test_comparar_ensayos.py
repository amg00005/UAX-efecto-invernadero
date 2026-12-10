"""Pruebas de tools/comparar_ensayos.py (solo biblioteca estándar)."""

import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import comparar_ensayos as ce  # noqa: E402
import mediciones  # noqa: E402
import resumen_ensayos as re_  # noqa: E402

CABECERA = ",".join(re_.CABECERA)


def fila(ensayo, tipo, outcome, elapsed="", **extra):
    datos = {c: "" for c in re_.CABECERA}
    datos.update(fecha_hora_utc="2026-12-01T10:00:00Z", ensayo=ensayo, ronda="1", tipo=tipo,
                 outcome=outcome, elapsed_s=elapsed, **extra)
    return ",".join(datos[c] for c in re_.CABECERA)


class CompararEnsayosTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="cmp")
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)

    def escribir(self, nombre, lineas):
        ruta = self.tmp / nombre
        ruta.write_text("\n".join(lineas) + "\n", encoding="utf-8-sig")
        return ruta

    def ejecutar(self, *args):
        salida, errores = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(salida), contextlib.redirect_stderr(errores):
            codigo = ce.main(list(args))
        return codigo, salida.getvalue(), errores.getvalue()

    def csv_mixto(self):
        return self.escribir("e.csv", [
            CABECERA,
            fila("1", "suelo", "ROUTE_COMPLETED", "10", local_decision="INCIDENCIA", local_latency_ms="80",
                 api_latency_ms="700", stop_reason="OBSTACLE"),
            fila("2", "banco", "MISSION_ABORTED", "6", stop_reason="USER_STOP"),
            fila("1", "linea", "ROUTE_COMPLETED", "30", local_decision="INCIDENCIA", local_latency_ms="100"),
            fila("2", "linea", "STATION_NOT_REACHED", "45", stop_reason="TIMEOUT"),
        ])

    def test_resumen_por_grupo_y_tabla_por_intento(self):
        codigo, texto, errores = self.ejecutar("--archivo", str(self.csv_mixto()))
        self.assertEqual(codigo, 0, errores)
        self.assertIn("### H3 (suelo/banco)", texto)
        self.assertIn("### H4 (línea, reto)", texto)
        self.assertIn("Éxitos (ROUTE_COMPLETED/MISSION_COMPLETE): 1 de 2", texto)
        self.assertIn("media 8 / mín 6 / máx 10 (n=2)", texto)
        self.assertIn("media 37.5 / mín 30 / máx 45 (n=2)", texto)
        self.assertIn("Motivos de parada: OBSTACLE: 1, USER_STOP: 1", texto)
        self.assertIn("Fallos (outcome): STATION_NOT_REACHED: 1", texto)
        self.assertIn("Decisiones locales: INCIDENCIA: 1", texto)
        self.assertIn("| 2 | 1 | linea | STATION_NOT_REACHED | 45 | TIMEOUT |", texto)

    def test_salida_a_archivo(self):
        destino = self.tmp / "comparacion.md"
        codigo, texto, _ = self.ejecutar("--archivo", str(self.csv_mixto()), "--salida", str(destino))
        self.assertEqual(codigo, 0)
        self.assertNotIn("### H3", texto)
        self.assertIn("### H4 (línea, reto)", destino.read_text(encoding="utf-8"))

    def test_varios_csv_se_combinan(self):
        a = self.escribir("a.csv", [CABECERA, fila("1", "suelo", "ROUTE_COMPLETED", "10")])
        b = self.escribir("b.csv", [CABECERA, fila("1", "linea", "ROUTE_COMPLETED", "20")])
        _, texto, errores = self.ejecutar("--archivo", str(a), "--archivo", str(b))
        self.assertEqual(errores, "")
        self.assertIn("Éxitos (ROUTE_COMPLETED/MISSION_COMPLETE): 1 de 1", texto)
        self.assertNotIn("Sin datos.", texto.split("## Detalle")[0])

    def test_csv_vacio_o_inexistente_avisa_sin_fallar(self):
        vacio = self.tmp / "vacio.csv"
        vacio.write_text("", encoding="utf-8")
        codigo, texto, errores = self.ejecutar("--archivo", str(vacio), "--archivo", str(self.tmp / "no.csv"))
        self.assertEqual(codigo, 0)
        self.assertIn("vacío", errores)
        self.assertIn("No existe", errores)
        self.assertIn("Sin datos.", texto)

    def test_columnas_antiguas_avisan_pero_se_usan(self):
        antiguo = self.escribir("old.csv", ["ensayo,tipo,outcome,elapsed_s", "1,suelo,ROUTE_COMPLETED,12"])
        codigo, texto, errores = self.ejecutar("--archivo", str(antiguo))
        self.assertEqual(codigo, 0)
        self.assertIn("CSV antiguo", errores)
        self.assertIn("media 12 / mín 12 / máx 12 (n=1)", texto)

    def test_csv_sin_columnas_minimas_se_omite_y_tipo_desconocido_avisa(self):
        malo = self.escribir("malo.csv", ["a,b", "1,2"])
        _, _, errores = self.ejecutar("--archivo", str(malo))
        self.assertIn("no tiene las columnas", errores)
        raro = self.escribir("raro.csv", [CABECERA, fila("1", "otro", "ROUTE_COMPLETED", "1")])
        _, _, errores = self.ejecutar("--archivo", str(raro))
        self.assertIn("tipo desconocido", errores)

    def test_celdas_con_barra_vertical_no_rompen_la_tabla(self):
        ruta = self.escribir("p.csv", [CABECERA, fila("1", "linea", "ROUTE_COMPLETED", "1", notas="a|b")])
        _, texto, _ = self.ejecutar("--archivo", str(ruta))
        self.assertIn("a/b", texto)

    def test_columnas_local_e_intervenciones(self):
        self.assertIn("local_category", ce.COLUMNAS_TABLA)
        self.assertIn("local_confidence", ce.COLUMNAS_TABLA)
        self.assertIn("intervenciones", ce.COLUMNAS_TABLA)
        for col in ("local_category", "local_confidence"):
            self.assertIn(col, re_.CABECERA)
        self.assertNotIn("intervenciones", re_.CABECERA)

    def test_extrae_intervenciones_de_notas(self):
        casos = {"intervenciones=2": "2", "ok; intervenciones=0": "0", "x intervenciones=13 y": "13",
                 "mis_intervenciones=4": "", "intervenciones=": "", "intervenciones=a": "", "": "",
                 "intervenciones=1;intervenciones=2": "1"}
        for notas, esperado in casos.items():
            self.assertEqual(ce.extraer_intervenciones(notas), esperado, notas)

    def test_tabla_muestra_intervenciones_y_local(self):
        ruta = self.escribir("i.csv", [CABECERA, fila(
            "1", "linea", "ROUTE_COMPLETED", "5", notas="intervenciones=3", local_category="botella",
            local_confidence="0.9")])
        _, texto, _ = self.ejecutar("--archivo", str(ruta))
        cabecera = next(l for l in texto.splitlines() if l.startswith("| ensayo"))
        cols = [c.strip() for c in cabecera.strip("|").split("|")]
        filas = [l for l in texto.splitlines() if l.startswith("| 1 |")]
        celdas = [c.strip() for c in filas[0].strip("|").split("|")]
        datos = dict(zip(cols, celdas))
        self.assertEqual(datos["intervenciones"], "3")
        self.assertEqual(datos["local_category"], "botella")
        self.assertEqual(datos["local_confidence"], "0.9")

    def test_mediciones_media_y_minimo_de_distancia_parada(self):
        med = self.tmp / "m.csv"
        filas = ["t,distancia_parada,1,12,cm,A,,,,", "t,distancia_parada,2,8,cm,A,,,,",
                 "t,altura_camara,1,12,cm,A,,,,"]
        cuerpo = [",".join(mediciones.CABECERA), *filas]
        med.write_text("\n".join(cuerpo) + "\n", encoding="utf-8-sig")
        codigo, texto, errores = self.ejecutar("--archivo", str(self.csv_mixto()), "--mediciones", str(med))
        self.assertEqual(codigo, 0, errores)
        self.assertIn("distancia_parada (cm): media 10 / mín 8 (n=2)", texto)

    def test_mediciones_ausente_avisa_y_no_falla(self):
        codigo, texto, errores = self.ejecutar("--archivo", str(self.csv_mixto()),
                                               "--mediciones", str(self.tmp / "no.csv"))
        self.assertEqual(codigo, 0)
        self.assertIn("AVISO", errores)
        self.assertIn("distancia_parada (cm): sin datos", texto)


    def csv_intentos(self):
        return self.escribir("i.csv", [
            CABECERA,
            fila("1", "linea", "ROUTE_COMPLETED", "30"),
            fila("2", "linea", "STATION_NOT_REACHED", "45"),
            fila("3", "linea", "ROUTE_COMPLETED", "31"),
            fila("H4-banco", "linea", "ROUTE_COMPLETED", "20"),
        ])

    def test_filtro_ensayos_deja_solo_esos_intentos(self):
        codigo, texto, errores = self.ejecutar("--archivo", str(self.csv_intentos()), "--ensayos", "1,2")
        self.assertEqual(codigo, 0, errores)
        self.assertIn("| 1 | 1 | linea |", texto)
        self.assertIn("| 2 | 1 | linea |", texto)
        self.assertNotIn("| 3 | 1 | linea |", texto)
        self.assertNotIn("H4-banco", texto)
        self.assertIn("Éxitos (ROUTE_COMPLETED/MISSION_COMPLETE): 1 de 2", texto)

    def test_filtro_prefijo_por_nombre_de_ensayo(self):
        codigo, texto, _ = self.ejecutar("--archivo", str(self.csv_intentos()), "--prefijo", "H4-")
        self.assertEqual(codigo, 0)
        self.assertIn("| H4-banco | 1 | linea |", texto)
        self.assertNotIn("| 1 | 1 | linea |", texto)

    def test_filtros_combinados_y_ensayos_invalidos(self):
        _, texto, _ = self.ejecutar("--archivo", str(self.csv_intentos()), "--ensayos", "1", "--prefijo", "H4-")
        self.assertNotIn("| 1 | 1 | linea |", texto)
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            self.ejecutar("--archivo", str(self.csv_intentos()), "--ensayos", "a,,")


if __name__ == "__main__":
    unittest.main()
