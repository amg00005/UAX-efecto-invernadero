#!/bin/sh
# Lanza un ensayo de la misión, guarda todo el texto en datos/ensayos/ y lo anota en datos/ensayos.csv.
# Uso: sh scripts/ensayo_mision.sh --ensayo N [--banco|--suelo] [--rondas K] [--api] [--simulado]
#                                  [--persona NOMBRE] [--notas TEXTO] [-- args extra para mission.sh]
# Con --simulado la misión se lanza con --simulado (ensayo de la guía en el portátil, sin robot).
# Lee datos/sesion.env (UAX_PANEL_TOKEN, UAX_PYTHON, SERVO_ARGS, BOTON_ARGS, UAX_API_*).
# Ctrl+C detiene la misión; el log no se pierde (tee -i) y el ensayo se anota igualmente.
# Antes de lanzar exige escribir `s` en la terminal tras una lista de comprobación de seguridad.
# Variables inyectables (pruebas): MISSION_SH, RESUMEN_PY, PYTHON_BIN, SESION_ENV, HOSTNAME_CMD,
# ENTRADA_CONFIRMACION (fichero del que se lee la confirmación; por defecto /dev/tty).
set -eu
project_dir=$(CDPATH= cd -P -- "$(dirname -- "$0")/.." && pwd)
MISSION_SH=${MISSION_SH:-$project_dir/scripts/mission.sh}
RESUMEN_PY=${RESUMEN_PY:-$project_dir/tools/resumen_ensayos.py}
PYTHON_BIN=${PYTHON_BIN:-python3}
SESION_ENV=${SESION_ENV:-$project_dir/datos/sesion.env}
HOSTNAME_CMD=${HOSTNAME_CMD:-hostname}
PUERTO_PANEL=${PUERTO_PANEL:-8080}
ENTRADA_CONFIRMACION=${ENTRADA_CONFIRMACION:-/dev/tty}

uso() {
    cat <<'EOF'
Uso: sh scripts/ensayo_mision.sh --ensayo N [--banco|--suelo] [--rondas K] [--api] [--simulado]
                                 [--persona NOMBRE] [--notas TEXTO] [-- args extra para mission.sh]
  --banco   ruedas elevadas, caja a ~75 cm, 8 s, sin estación (por defecto)
  --suelo   salida a 100 cm de la caja con pared detrás, 20 s, estación de 3 s ante la caja
  --api     añade --api-externa (necesita UAX_API_* en datos/sesion.env)
  --simulado  ensaya la guía en el portátil SIN robot: lanza la misión con --simulado (mundo
            simulado; no pasa --ultrasonido, SERVO_ARGS, BOTON_ARGS ni las confirmaciones
            físicas de hardware). Mantiene la lista de comprobación y la confirmación «s»;
            las notas del ensayo se marcan con [SIMULADO]
  --sin-supervisor-confirmado  imprescindible para pasar --sin-supervisor-autorizado-por en los args extra
EOF
}

ensayo=""; tipo=banco; rondas=""; api=0; simulado=0; sin_supervisor=0; persona=${USER:-}; notas=""
while [ $# -gt 0 ]; do
    case $1 in
        --ensayo|--rondas|--persona|--notas)
            [ $# -ge 2 ] || { echo "Falta el valor tras $1." >&2; exit 2; }
            case $1 in
                --ensayo) ensayo=$2 ;; --rondas) rondas=$2 ;;
                --persona) persona=$2 ;; --notas) notas=$2 ;;
            esac
            shift 2 ;;
        --banco) tipo=banco; shift ;;
        --suelo) tipo=suelo; shift ;;
        --api) api=1; shift ;;
        --simulado) simulado=1; shift ;;
        --sin-supervisor-confirmado) sin_supervisor=1; shift ;;
        -h|--help) uso; exit 0 ;;
        --) shift; break ;;
        *) echo "Opción desconocida: $1 (use --help)." >&2; exit 2 ;;
    esac
done

case $ensayo in
    ''|*[!A-Za-z0-9_-]*) echo "Error: --ensayo N es obligatorio (letras, cifras, - y _)." >&2; exit 2 ;;
esac
case $rondas in
    '') ;;
    *[!0-9]*|0) echo "Error: --rondas debe ser un entero positivo." >&2; exit 2 ;;
esac
[ -n "$persona" ] || { echo "Error: indica --persona NOMBRE." >&2; exit 2; }
for extra in "$@"; do
    if [ "$extra" = --sin-supervisor-autorizado-por ] && [ "$sin_supervisor" -ne 1 ]; then
        echo "Error: --sin-supervisor-autorizado-por está rechazado en los args extra." >&2
        echo "Si de verdad hay autorización expresa, añade también --sin-supervisor-confirmado." >&2
        exit 2
    fi
done

cd "$project_dir"
if [ ! -f "$SESION_ENV" ]; then
    echo "Error: falta $SESION_ENV. Ejecuta antes: sh scripts/preparar_sesion.sh" >&2
    exit 1
fi
set -a
# shellcheck disable=SC1090
. "$SESION_ENV"
set +a
if [ -z "${UAX_PANEL_TOKEN:-}" ]; then
    echo "Error: UAX_PANEL_TOKEN vacío en $SESION_ENV. Ejecuta: sh scripts/preparar_sesion.sh" >&2
    exit 1
fi
if [ "$api" -eq 1 ] && [ -z "${UAX_API_KEY:-}" ]; then
    echo "Error: --api necesita UAX_API_KEY en datos/sesion.env (edítalo con: nano datos/sesion.env)." >&2
    exit 1
fi

if [ "$sin_supervisor" -eq 1 ]; then
    echo "######################################################################"
    echo "# ATENCIÓN: MODO SIN SUPERVISOR (--sin-supervisor-confirmado).       #"
    echo "# Solo con autorización expresa; el robot se mueve sin vigilancia.   #"
    echo "######################################################################"
fi
if [ "$simulado" -eq 1 ]; then
    echo "LISTA DE COMPROBACIÓN DE SIMULACIÓN (no hay robot: no se mueve nada):"
    echo "  [ ] SIMULACIÓN: se ensaya la lógica y el flujo en este portátil, no el robot."
    echo "  [ ] Panel abierto en el navegador con la clave; INICIO cuando lo pida la guía."
else
    echo "LISTA DE COMPROBACIÓN DE SEGURIDAD (antes de mover el robot):"
    echo "  [ ] Zona despejada, sin personas delante del robot."
    echo "  [ ] Mano en el interruptor de la HAT (parada de emergencia a mano)."
    if [ "$tipo" = suelo ]; then
        echo "  [ ] SUELO: robot en la marca de salida a 100 cm de la caja, con pared detrás de la caja."
    else
        echo "  [ ] BANCO: ruedas ELEVADAS (que no toquen la mesa), caja a ~75 cm del sensor."
    fi
fi
if [ -n "$rondas" ] && [ "$rondas" -gt 1 ]; then
    echo "Tras cada ronda: coloca el robot en la salida y pulsa R en ESTA terminal; después INICIO en el móvil."
fi
printf 'Escribe s para confirmar y lanzar la misión (cualquier otra cosa aborta): '
resp=""
{ read -r resp; } 2>/dev/null < "$ENTRADA_CONFIRMACION" || resp=""
if [ "$resp" != s ]; then
    echo >&2
    echo "Abortado: no se confirmó la lista de comprobación. No se ha lanzado nada." >&2
    exit 2
fi
ip=$($HOSTNAME_CMD -I 2>/dev/null | awk '{print $1}' || true)
if [ -n "$ip" ]; then
    echo "Panel (no compartir fuera del equipo): http://$ip:$PUERTO_PANEL/?clave=$UAX_PANEL_TOKEN"
else
    echo "Panel: sin IP detectada (hostname -I vacío)."
fi

mkdir -p datos/ensayos
log="datos/ensayos/ensayo_${ensayo}_$(date +%Y%m%d-%H%M%S).log"
estado="$log.estado"
echo "Log: $log"

# Ctrl+C llega a la misión (que se detiene) pero no a este script ni a tee -i.
trap ':' INT
api_arg=""
[ "$api" -eq 1 ] && api_arg="--api-externa"
if [ "$tipo" = suelo ]; then
    duracion="--duracion-s 20 --estacion-por-obstaculo 3"
else
    duracion="--duracion-s 8"
fi
if [ "$tipo" = suelo ]; then sim_caja=100; else sim_caja=75; fi
[ "$simulado" -eq 1 ] && notas="[SIMULADO] $notas"
# SERVO_ARGS, BOTON_ARGS y $duracion se separan en palabras a propósito.
# shellcheck disable=SC2086
{
    if [ "$simulado" -eq 1 ]; then
        # Sin hardware: ni ultrasonido, ni servo, ni botón, ni confirmaciones físicas.
        sh "$MISSION_SH" --simulado --modo esperar $duracion --sim-caja-cm "$sim_caja" \
            ${rondas:+--rondas "$rondas"} $api_arg "$@" \
            && echo 0 > "$estado" || echo $? > "$estado"
    else
        sh "$MISSION_SH" --ultrasonido D2:D3 --modo esperar $duracion --modelo-dir models \
            --cableado-verificado --zona-despejada-confirmada --interruptor-hat-accesible \
            --avance-fisico-supervisado ${SERVO_ARGS:-} ${BOTON_ARGS:-} \
            ${rondas:+--rondas "$rondas"} $api_arg "$@" \
            && echo 0 > "$estado" || echo $? > "$estado"
    fi
} 2>&1 | tee -i "$log"
# Sin fichero de estado el grupo murió por SIGINT (Ctrl+C): se trata como interrumpido.
if [ -f "$estado" ]; then
    codigo=$(cat "$estado" 2>/dev/null || echo 1)
    rm -f "$estado"
    interrumpido=0
else
    codigo=130
    interrumpido=1
fi
trap - INT
if [ "$interrumpido" -eq 1 ]; then
    echo "Misión detenida con Ctrl+C: el log y la fila del ensayo se han guardado."
else
    echo "La misión terminó con código $codigo."
fi

if "$PYTHON_BIN" "$RESUMEN_PY" anotar --log "$log" --ensayo "$ensayo" --tipo "$tipo" \
    --persona="$persona" --notas="$notas"; then
    echo "Anotado en datos/ensayos.csv."
else
    echo "AVISO: no se pudo anotar el ensayo; el log sigue en $log." >&2
fi
if [ "$simulado" -eq 1 ]; then
    echo "Ensayo SIMULADO: no hay robot, así que no hay distancia de frenado que medir."
    exit "$codigo"
fi
cat <<EOF

Ahora mide con cinta la distancia entre el robot parado y la caja y anótala:
  sh scripts/mediciones.sh anotar --ensayo distancia_frenado --valor <cm> --persona "$persona"
EOF
exit "$codigo"
