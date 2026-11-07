#!/bin/sh
# Pruebas de lógica, sin conexión ni acceso a los actuadores.
# No ejecuta el diagnóstico scripts/preflight.sh; se lanza por separado.
set -eu
project_dir=$(CDPATH= cd -P -- "$(dirname -- "$0")/.." && pwd)

# Mismo arranque aislado que preflight.sh: -I ignora PYTHONPATH, las demás
# variables PYTHON* y los paquetes del usuario; -S no carga el módulo site
# (ni sitecustomize, usercustomize o archivos .pth). Las pruebas solo usan la
# biblioteca estándar. -B no escribe bytecode. Esto aísla este proceso; no
# controla lo que el sistema ya ejecute por su cuenta.
exec python3 -I -S -B -c '
import sys
import unittest
src, tests = sys.argv[1], sys.argv[2]
sys.path.insert(0, src)
unittest.main(module=None, argv=["scripts/test.sh", "discover", "-s", tests, "-t", tests, "-v"])
' "$project_dir/src" "$project_dir/tests"
