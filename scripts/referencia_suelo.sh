#!/bin/sh
# Referencia de suelo limpio para la bahía (robot DETENIDO; solo se mueve la cámara, como en la misión).
# Uso (en la Pi, en la bahía LIMPIA, justo antes de los intentos y con la misma luz):
#   sh scripts/referencia_suelo.sh --pan-pin P0 --tilt-pin P2 --camara-verificada [--n 20] [--salida datos/referencia_suelo]
# Usa el MISMO --tilt-suelo/--pan-suelo que la misión. Después, en la misión:
#   sh scripts/ensayo_mision.sh --linea ... -- --referencia-suelo datos/referencia_suelo
# Solo crear (sin capturar) con fotos ya hechas: --solo-crear CARPETA_FOTOS
set -eu
project_dir=$(CDPATH= cd -P -- "$(dirname -- "$0")/.." && pwd)
if ! command -v python3 >/dev/null 2>&1; then
    printf '%s\n' 'Error: no se encontró python3 en el PATH.' >&2
    exit 127
fi
cd "$project_dir"
# Sin -S: necesita Pillow y numpy (los mismos que el modelo local).
exec python3 -I -B -c '
import runpy
import sys
sys.path.insert(0, sys.argv.pop(1))
runpy.run_module("robotica.floor_reference_capture", run_name="__main__", alter_sys=True)
' "$project_dir/src" "$@"
