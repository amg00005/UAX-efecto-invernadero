#!/bin/sh
# Guía interactiva de los ensayos de banco B1-B3 de parada (H3). OBLIGATORIOS
# antes de confiar en el supervisor. Este script NO mueve motores: solo ejecuta
# kill -9 / pinctrl cuando usted pulsa Enter; los motores los mueve usted en
# OTRA terminal con terminal_drive.sh. Guarda un registro con fecha.
#
#   sh scripts/bench_stop_tests.sh        (pinctrl suele requerir sudo)
#
# AVISO (incidente 30-nov-2026): con el supervisor activo, un reset del MCU
# MANTENIDO en bajo (lo que ensaya B3) dejó girar solo el motor de P13/D4. El
# supervisor ahora da un pulso de reset y pone D4/D5 (GPIO23/24) como entrada pd;
# eso está PENDIENTE DE VALIDAR con B1-B3 y el ensayo de pérdida de enlace.
# Haga B3 solo con ruedas en el aire y la mano en el interruptor de la HAT.
#
# Variables: PINCTRL (pinctrl), BENCH_LOG_DIR (carpeta actual), RESET_PIN (5).
set -u
PINCTRL=${PINCTRL:-pinctrl}
RESET_PIN=${RESET_PIN:-5}
LOG_DIR=${BENCH_LOG_DIR:-.}
LOG="$LOG_DIR/bench_stop_$(date '+%Y%m%d-%H%M%S').txt"
DRIVE_CMD='sh scripts/terminal_drive.sh --ultrasonido D2:D3 --umbral-obstaculo-cm 25 --recorrido-s 3 --cableado-verificado --zona-despejada-confirmada --interruptor-hat-accesible --avance-fisico-supervisado'

say() { printf '%s\n' "$*" | tee -a "$LOG"; }
record() { printf '%s\n' "$*" >> "$LOG"; }
now() { date '+%s.%N'; }

ask() {
    printf '%s ' "$1"
    read -r ANSWER || { say 'Entrada cerrada: se aborta.'; exit 1; }
    record "  > $1 $ANSWER"
}

confirm() {
    printf '%s (escriba SI para continuar, otra cosa aborta): ' "$1"
    read -r ANSWER || ANSWER=
    if [ "$ANSWER" != "SI" ]; then
        say "Abortado en: $1"
        exit 1
    fi
    record "  confirmado: $1"
}

press_enter() {
    printf '%s [Enter] ' "$1"
    read -r _ || exit 1
}

safety_checks() {
    say '--- Comprobaciones previas de seguridad ---'
    confirm 'Las ruedas están ELEVADAS (robot sin tocar el suelo)'
    confirm 'Hay una persona con la mano en el interruptor de la HAT'
    confirm 'Entiende que el reset del MCU puede mover servos o dejarlos en posición indeterminada'
}

show_pins() {
    say "Estado de GPIO$RESET_PIN (reset MCU) y GPIO25 (botón USR):"
    "$PINCTRL" get "$RESET_PIN" 2>&1 | tee -a "$LOG"
    "$PINCTRL" get 25 2>&1 | tee -a "$LOG"
}

start_motion_instructions() {
    say 'En OTRA terminal, desde la carpeta del proyecto, lance (los motores girarán 3 s por tramo):'
    say "  $DRIVE_CMD"
    say 'Siga las preguntas de ese programa. Cuando las ruedas giren, vuelva aquí.'
}

b1() {
    say ''
    say '=== B1: kill -9 del proceso de control con los motores girando ==='
    say 'Pregunta: ¿siguen girando los motores tras matar Python?'
    start_motion_instructions
    say 'Busque el PID en otra terminal con: pgrep -f robotica.terminal_drive_cli'
    ask 'PID del proceso de control (vacío = omitir B1):'
    pid=$ANSWER
    [ -n "$pid" ] || { say 'B1 omitido.'; return 0; }
    case $pid in *[!0-9]*) say 'PID no numérico; B1 omitido.'; return 0 ;; esac
    confirm 'Los motores están GIRANDO ahora y el PID es el correcto'
    press_enter "Pulse Enter para ejecutar kill -9 $pid"
    t0=$(now)
    kill -9 "$pid" 2>&1 | tee -a "$LOG"
    t1=$(now)
    record "B1 kill ejecutado t0=$t0 t1=$t1"
    ask '¿Siguen girando los motores? (si/no) y cuántos segundos hasta parar (o "no paran"):'
    ask 'Observaciones:'
    say 'Si los motores siguen: el supervisor/reset del MCU es imprescindible. Pare con el interruptor de la HAT.'
}

b2() {
    say ''
    say "=== B2: pulso de reset de 10 ms en GPIO$RESET_PIN con los motores girando ==="
    say 'Pregunta: ¿paran los motores con un reset corto del MCU?'
    start_motion_instructions
    confirm 'Los motores están GIRANDO ahora (el proceso de control sigue vivo)'
    press_enter "Pulse Enter para ejecutar: pinctrl set $RESET_PIN op dl ; 10 ms ; pinctrl set $RESET_PIN op dh"
    t0=$(now)
    "$PINCTRL" set "$RESET_PIN" op dl 2>&1 | tee -a "$LOG"
    sleep 0.01
    "$PINCTRL" set "$RESET_PIN" op dh 2>&1 | tee -a "$LOG"
    t1=$(now)
    record "B2 pulso ejecutado t0=$t0 t1=$t1"
    ask '¿Pararon los motores? (si/no) y cuánto tardaron (s):'
    ask '¿Se movieron servos (dirección/cámara)? ¿Volvieron a girar los motores solos?'
}

b3() {
    say ''
    say "=== B3: GPIO$RESET_PIN mantenido en bajo y después intentar mover ==="
    say 'AVISO: el 30-nov-2026 un reset mantenido dejó girar un motor solo (P13/D4). Mano en el interruptor de la HAT.'
    say 'Pregunta: con el MCU en reset sostenido, ¿queda el robot parado aunque Python ordene mover?'
    confirm 'Ruedas elevadas y mano en el interruptor'
    press_enter "Pulse Enter para ejecutar: pinctrl set $RESET_PIN op dl (se mantiene bajo)"
    t0=$(now)
    "$PINCTRL" set "$RESET_PIN" op dl 2>&1 | tee -a "$LOG"
    record "B3 GPIO$RESET_PIN bajo desde t0=$t0"
    show_pins
    start_motion_instructions
    say 'Intente mover mientras el reset está sostenido. Nota: el SDK robot-hat puede pulsar el reset por su cuenta al iniciar; anote si los motores giran.'
    ask '¿Giraron los motores durante el reset sostenido? (si/no). Observaciones:'
    press_enter "Pulse Enter para LIBERAR: pinctrl set $RESET_PIN op dh"
    "$PINCTRL" set "$RESET_PIN" op dh 2>&1 | tee -a "$LOG"
    record "B3 GPIO$RESET_PIN liberado en $(now)"
    show_pins
}

mkdir -p "$LOG_DIR" 2>/dev/null
say "Registro de ensayos de banco de parada - $(date '+%Y-%m-%d %H:%M:%S') - archivo: $LOG"
ask 'Nombre de quien realiza el ensayo:'
ask 'Notas (versión de HAT, alimentación, batería):'
safety_checks
show_pins
b1
b2
b3
say ''
say "Ensayos terminados. Registro guardado en $LOG"
say 'Criterio: solo si B2/B3 paran los motores de forma fiable puede considerarse eficaz el reset del MCU como parada.'
