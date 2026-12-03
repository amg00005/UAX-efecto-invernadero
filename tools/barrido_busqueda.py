#!/usr/bin/env python3
"""Barrido del modo BÚSQUEDA en simulación (reloj falso, sin hardware ni red).

Ejecuta N semillas sobre la sala de ensayo con fallos del ultrasonido y saca una tabla:
choques, separación mínima (global = altos + paredes + bajos, y solo bajos), esquivas, atascos,
incidencias, cobertura aproximada (celdas de 20 cm de la sala pisadas por el centro del chasis)
y cómo acabó (TIEMPO o ATASCADO). Uso:
    python tools/barrido_busqueda.py --semillas 8 --segundos 240 --fallos 0.3
"""

from __future__ import annotations

import argparse
import math
import random
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from robotica.search_runner import SearchConfig, search_explore_config  # noqa: E402
from robotica.search_sim import SearchWorld, SearchWorldConfig, default_layout  # noqa: E402
from robotica.search_sim_ai import build_sim_runner  # noqa: E402
from robotica.stop_arbiter import StopArbiter  # noqa: E402
from robotica.zones import load_zones  # noqa: E402

ZONAS = RAIZ / "config" / "zonas.example.json"
CELDA_CM = 20.0
SEPARACION_OBJETIVO_CM = 5.0


class _Reloj:
    def __init__(self) -> None:
        self.t = 1000.0

    def __call__(self) -> float:
        return self.t

    def esperar(self, dt: float) -> None:
        self.t += dt


class _Voz:
    def __init__(self) -> None:
        self.eventos: list[str] = []

    def say(self, event: str, **params: object) -> None:
        self.eventos.append(event)


@dataclass(frozen=True)
class Resultado:
    semilla: int
    choques: int
    sep_global_cm: float
    sep_bajos_cm: float
    esquivas: int
    atascos: int
    incidencias: int
    cobertura_pct: float
    fin: str
    recorrido_cm: float = 0.0


def _celda(x: float, y: float) -> tuple[int, int]:
    return math.floor(x / CELDA_CM), math.floor(y / CELDA_CM)


def _celdas_totales(layout: SearchWorldConfig) -> int:
    room = layout.room
    return max(1, math.ceil((room.x1 - room.x0) / CELDA_CM) * math.ceil((room.y1 - room.y0) / CELDA_CM))


def _fin(salida: str) -> str:
    return "ATASCADO" if "ATASCADO" in salida else "TIEMPO" if "TIEMPO_AGOTADO" in salida else salida[:20]


def ejecutar_semilla(semilla: int, *, segundos: float = 240.0, fallos: float = 0.3,
                     layout: SearchWorldConfig | None = None) -> Resultado:
    base_layout = layout or default_layout(invalid_prob=fallos)
    layout = base_layout.__class__(**{**base_layout.__dict__, "seed": semilla})
    reloj, voz = _Reloj(), _Voz()
    mundo = SearchWorld(layout, clock=reloj)
    config = SearchConfig(explore=search_explore_config(cruise=0.5, max_s=segundos))
    carpeta = Path(tempfile.mkdtemp(prefix="barrido-busqueda-"))
    runner, kit = build_sim_runner(mundo, carpeta, zones=load_zones(ZONAS), config=config, voice=voz,
                                   arbiter=StopArbiter(), clock=reloj, wait=reloj.esperar, inline=True,
                                   rng=random.Random(semilla))
    visitadas: set[tuple[int, int]] = set()
    persona, hooks = kit["hooks"].on_cycle, kit["hooks"]

    def ciclo() -> None:
        persona()
        x, y, _ = mundo.pose()
        visitadas.add(_celda(x, y))

    hooks.on_cycle = ciclo
    salida = runner.run()
    stats = runner.stats
    return Resultado(semilla, len(mundo.collision_events), mundo.min_clearance_cm, mundo.low_min_clearance_cm, stats.dodges,
                     stats.unstuck, stats.incidents, 100.0 * len(visitadas) / _celdas_totales(layout), _fin(salida),
                     mundo.travelled_cm)


def formatear_tabla(resultados: list[Resultado]) -> str:
    cab = "semilla choques sep_global sep_bajos esquivas atascos incid cobertura% recorrido fin".split()
    filas = [[str(r.semilla), str(r.choques), f"{r.sep_global_cm:.1f}", f"{r.sep_bajos_cm:.1f}", str(r.esquivas),
              str(r.atascos), str(r.incidencias), f"{r.cobertura_pct:.1f}", f"{r.recorrido_cm:.0f}", r.fin] for r in resultados]
    anchos = [max(len(c), *(len(f[i]) for f in filas)) for i, c in enumerate(cab)]
    lineas = [" ".join(c.rjust(a) for c, a in zip(cab, anchos))]
    lineas += [" ".join(c.rjust(a) for c, a in zip(f, anchos)) for f in filas]
    lineas.append(resumen(resultados))
    return "\n".join(lineas)


def resumen(resultados: list[Resultado]) -> str:
    malas = [r.semilla for r in resultados if r.sep_global_cm < SEPARACION_OBJETIVO_CM or r.choques]
    n = max(1, len(resultados))
    return (f"RESUMEN: semillas con separación < {SEPARACION_OBJETIVO_CM:.0f} cm o choque: {malas or 'ninguna'}; "
            f"choques {sum(r.choques for r in resultados)}, atascados {sum(r.fin == 'ATASCADO' for r in resultados)}, "
            f"esquivas {sum(r.esquivas for r in resultados) / n:.1f}, "
            f"incidencias {sum(r.incidencias for r in resultados) / n:.2f}, "
            f"cobertura {sum(r.cobertura_pct for r in resultados) / n:.1f}%")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--semillas", type=int, default=8)
    ap.add_argument("--segundos", type=float, default=240.0)
    ap.add_argument("--fallos", type=float, default=0.3)
    args = ap.parse_args(argv)
    if args.semillas < 1 or args.segundos <= 0 or not 0.0 <= args.fallos <= 1.0:
        ap.error("semillas >= 1, segundos > 0 y fallos en [0, 1]")
    resultados = [ejecutar_semilla(s, segundos=args.segundos, fallos=args.fallos) for s in range(1, args.semillas + 1)]
    print(formatear_tabla(resultados))
    return 0


if __name__ == "__main__":
    sys.exit(main())
