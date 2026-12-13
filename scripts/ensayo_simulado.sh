#!/bin/sh
# Ensayo simulado del reto en la Pi, ANTES de poner el robot en el suelo (no mueve nada).
#
#   sh scripts/ensayo_simulado.sh [--salida DIR]
#
# Repite en la Pi, con el MISMO Python que la misión (UAX_PYTHON de datos/sesion.env), las
# simulaciones de cada punto del reto y del banco de seguridad, y dice PASA/FALLA por punto:
# línea con curva, obstáculo y reanudación, bahía, IA local y referencia de suelo, API externa,
# PARADA, pérdida de enlace con pausa y REANUDAR, atasco. Así se comprueba que el código nuevo
# funciona también en la Pi (versión de Python, paquetes) y no solo en el portátil.
# Guarda el resultado en datos/ensayos/ensayo_simulado_<fecha>.txt. Sale con 1 si algo falla.
set -eu
project_dir=$(CDPATH= cd -P -- "$(dirname -- "$0")/.." && pwd)
cd "$project_dir"
salida=datos/ensayos
while [ $# -gt 0 ]; do
    case $1 in
        --salida) [ $# -ge 2 ] || { echo "Falta el valor de --salida" >&2; exit 2; }; salida=$2; shift ;;
        -h|--help) sed -n '2,11p' "$0"; exit 0 ;;
        *) echo "Opción desconocida: $1" >&2; exit 2 ;;
    esac
    shift
done
if [ -z "${UAX_PYTHON:-}" ] && [ -f datos/sesion.env ]; then
    UAX_PYTHON=$(sed -n 's/^UAX_PYTHON=//p' datos/sesion.env | tail -n 1 | tr -d '"'"'"'"')
fi
py=${UAX_PYTHON:-python3}
case "$py" in '~/'*) py="${HOME:?HOME no disponible}/${py#??}" ;; esac
command -v "$py" >/dev/null 2>&1 || { echo "Error: no se encontró $py (UAX_PYTHON o python3)." >&2; exit 127; }
mkdir -p "$salida"
informe="$salida/ensayo_simulado_$(date +%Y%m%d-%H%M%S).txt"

# punto|prueba (módulo.Clase.método de tests/)
PUNTOS='
Línea con curva: llega a la bahía y espera la vía libre|test_line_e2e_sim_revision.RealMissionConfigTrackTests.test_curved_track_with_block_reaches_the_bay_and_waits_clear_confirm_s
Obstáculo: para antes del bloque y sigue al quitarlo|test_line_e2e_sim.LineModeEndToEndTests.test_stops_before_the_block_without_touching_it_and_resumes_when_removed
Obstáculo: no se mueve mientras sigue el bloque|test_line_e2e_sim.LineModeEndToEndTests.test_never_moves_while_the_block_is_still_there
Obstáculo nunca retirado: no vuelve a moverse|test_line_e2e_sim_revision.RealMissionConfigTrackTests.test_block_never_removed_never_moves_again
Sin ultrasonido: nunca avanza a ciegas|test_line_e2e_sim.LineModeEndToEndTests.test_no_ultrasound_never_drives_blind
Misión con panel: bahía + IA OK|test_e2e_mision.MisionE2ETests.test_a_estacion_por_obstaculo_con_ia_ok
IA: INCIDENCIA y revisada desde el panel|test_e2e_mision.MisionE2ETests.test_b_ia_incidencia_y_revisada
IA: foto oscura avisa e INCIDENCIA|test_e2e_mision.MisionE2ETests.test_b2_oscuridad_avisa_antes_e_incidencia_imagen_oscura
Referencia de suelo: suelo limpio → limpio|test_floor_reference.FloorReferenceTest.test_clean_floor_not_in_the_reference_is_clean
Referencia de suelo: objeto → INCIDENCIA|test_floor_reference.FloorReferenceTest.test_objects_on_the_floor_are_not_clean
API externa: informe con imagen y texto|test_e2e_mision.MisionE2ETests.test_e1_api_externa_disponible
API externa: reintenta y conserva la decisión local|test_e2e_mision.MisionE2ETests.test_e2_api_externa_reintenta_tras_503
PARADA desde el panel en marcha|test_e2e_mision.MisionE2ETests.test_c_parada_durante_el_desplazamiento
PARADA sin token también funciona|test_e2e_mision.MisionE2ETests.test_f_parada_sin_token_sigue_funcionando
Pérdida de enlace: para dentro del plazo|test_mission_runner.MissionRunnerTests.test_link_loss_stops_within_timeout
Pérdida de enlace en el panel (e2e)|test_e2e_mision.MisionE2ETests.test_d_perdida_de_enlace
Pérdida de enlace: pausa y REANUDAR sigue la misma ronda|test_mission_runner.LinkResumeTests.test_link_loss_pauses_and_inicio_resumes_the_same_round
Reanudaciones limitadas|test_mission_runner.LinkResumeTests.test_resumes_are_bounded
No arranca sin enlace con el panel|test_mission_runner.MissionRunnerTests.test_start_rejected_without_panel_link
Atasco: ruedas giran y no avanza → para|test_mission_runner.StallTests.test_constant_distance_while_driving_stops_with_stall
Atasco: acercarse a la pared no es atasco|test_mission_runner.StallTests.test_approaching_wall_is_not_a_stall
'

sha=$(git rev-parse --short HEAD 2>/dev/null || echo "?")
cambios=$(git status --porcelain 2>/dev/null | grep -c . || true)
{
    echo "Ensayo simulado ($(date '+%Y-%m-%d %H:%M')) · código $sha · cambios locales: $cambios · Python: $("$py" -c 'import sys; print(sys.version.split()[0])')"
    echo
} > "$informe"
tmp_out=$(mktemp)
trap 'rm -f "$tmp_out"' EXIT
printf '%s\n' "$PUNTOS" | while IFS='|' read -r punto prueba; do
    [ -n "$punto" ] || continue
    if timeout 240 "$py" -I -B -c '
import os, sys, unittest
sys.path[:0] = [sys.argv[1], sys.argv[2]]
suite = unittest.defaultTestLoader.loadTestsFromName(sys.argv[3])
result = unittest.TextTestRunner(stream=open(os.devnull, "w"), verbosity=0).run(suite)
sys.exit(1 if not result.wasSuccessful() or not result.testsRun else 3 if result.skipped else 0)
' "$project_dir/src" "$project_dir/tests" "$prueba" >"$tmp_out" 2>&1; then
        linea="PASA   $punto"
    elif [ $? -eq 3 ]; then
        # Saltada = falta una dependencia (numpy/Pillow) en ESTE Python: también cuenta como fallo.
        linea="FALLA  $punto  (SALTADA: falta numpy o Pillow en $py; usa el UAX_PYTHON de la IA)"
    else
        linea="FALLA  $punto  ($prueba)"
    fi
    echo "$linea"
    echo "$linea" >> "$informe"
done
total=$(grep -c '^\(PASA\|FALLA\)' "$informe" || true)
fallos=$(grep -c '^FALLA' "$informe" || true)
{
    echo
    if [ "$total" -eq 0 ]; then
        echo "RESULTADO: INCONCLUSO. No se ejecutó ningún escenario."
    elif [ "$fallos" -eq 0 ]; then
        echo "RESULTADO: $total de $total puntos PASAN. Se puede pasar al banco con el robot."
    else
        echo "RESULTADO: $fallos de $total puntos FALLAN. No pongas el robot en el suelo hasta resolverlo."
        echo "Detalle de una prueba (desde la raíz): PYTHONPATH=src:tests $py -B -m unittest -v NOMBRE_DE_PRUEBA"
    fi
} | tee -a "$informe"
echo "Informe: $informe"
[ "$total" -gt 0 ] && [ "$fallos" -eq 0 ]
