#!/bin/sh
# Modo MANDO: conducir el PiCar-X y ver la cámara desde el móvil (misma wifi). Proceso aparte de la
# misión (no conviven). Opcional UAX_PANEL_TOKEN (si falta se genera una clave y se imprime en la
# terminal). La parada que no depende de este proceso es el supervisor externo; la física, el
# interruptor de la HAT. Prueba en el PC: sh scripts/mando.sh --simulado --host 127.0.0.1
set -eu
project_dir=$(CDPATH= cd -P -- "$(dirname -- "$0")/.." && pwd)
python_bin=${UAX_PYTHON:-python3}
if ! command -v "$python_bin" >/dev/null 2>&1; then
    printf '%s\n' "Error: no se encontró $python_bin." >&2
    exit 127
fi
# -I ignora PYTHONPATH y ~/.local pero respeta un venv: con la IA local,
# UAX_PYTHON=~/uax-venv/bin/python (venv creado con --system-site-packages).
exec "$python_bin" -I -B -c '
import runpy
import sys
sys.path.insert(0, sys.argv.pop(1))
runpy.run_module("robotica.teleop_cli", run_name="__main__", alter_sys=True)
' "$project_dir/src" "$@"
