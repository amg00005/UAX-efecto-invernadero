#!/bin/sh
# Proceso separado: requiere PID, latido y una factoría de backend de solo parada.
# No instala servicios ni inicia movimiento.
set -eu
root=$(CDPATH= cd -P -- "$(dirname -- "$0")/.." && pwd)
exec python3 -I -B -c '
import runpy, sys
sys.path.insert(0, sys.argv.pop(1))
runpy.run_module("robotica.guardia_motores", run_name="__main__", alter_sys=True)
' "$root/src" "$@"
