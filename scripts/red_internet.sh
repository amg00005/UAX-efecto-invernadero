#!/bin/sh
# Corta y restaura la salida a Internet a mano, desde una SEGUNDA terminal, mientras la misión sigue viva.
# Uso: sh scripts/red_internet.sh cortar|restaurar|estado
# Misma lógica que scripts/p04_sin_internet.sh (guarda la ruta por defecto IPv4/IPv6, mantiene 10/8, 172.16/12 y
# 192.168/16 por la pasarela para no perder la LAN ni el panel) y el mismo directorio de estado (datos/p04), pero SIN
# restaurar sola al terminar: hay que ejecutar `restaurar`. Así se prueba el reintento del informe a la API (M5).
# Variables inyectables (pruebas): SUDO, IP_CMD, PING_CMD, DATOS_P04.
# AVISO: no lo uses por SSH sobre Wi-Fi si esa es tu ruta por defecto sin tener otra terminal/pantalla para restaurar.
set -eu
project_dir=$(CDPATH= cd -P -- "$(dirname -- "$0")/.." && pwd)
SUDO=${SUDO:-sudo}
IP_CMD=${IP_CMD:-ip}
PING_CMD=${PING_CMD:-ping}
DATOS_P04=${DATOS_P04:-$project_dir/datos/p04}

uso() {
    echo "Uso: sh scripts/red_internet.sh cortar|restaurar|estado"
    echo "  cortar     quita la ruta por defecto (IPv4/IPv6) y deja LAN/campus; guarda lo quitado en $DATOS_P04"
    echo "  restaurar  repone las rutas guardadas y borra las añadidas por 'cortar'"
    echo "  estado     dice si hay Internet (ruta por defecto o ping a 8.8.8.8)"
    echo "Ejemplo (misión viva en la terminal 1; en la terminal 2): cortar, esperar el aviso, restaurar."
}

ruta_file="$DATOS_P04/ruta_default.txt"
ruta6_file="$DATOS_P04/ruta_default_ipv6.txt"
anadidas="$DATOS_P04/rutas_añadidas.txt"
pasarela_file="$DATOS_P04/pasarela.txt"

hay_internet() { # 0 si hay ruta por defecto o ping
    v4=$($IP_CMD route show default 2>/dev/null || true)
    v6=$($IP_CMD -6 route show default 2>/dev/null || true)
    [ -n "$v4" ] || [ -n "$v6" ] || $PING_CMD -c1 -W2 8.8.8.8 >/dev/null 2>&1
}

restaurar_rutas() { # fichero familia
    [ -s "$1" ] || return 0
    fam=""; [ "$2" = -6 ] && fam=-6
    while IFS= read -r linea; do
        [ -n "$linea" ] || continue
        # La línea guardada se pasa en palabras a propósito.
        # shellcheck disable=SC2086
        if ! $SUDO $IP_CMD $fam route add $linea; then
            actuales=$($IP_CMD $fam route show default 2>/dev/null || true)
            printf '%s\n' "$actuales" | grep -qxF -- "$linea" \
                || echo "AVISO: no se pudo restaurar '$linea'. Hazlo a mano: sudo ip $fam route add $linea" >&2
        fi
    done < "$1"
}

cortar() {
    mkdir -p "$DATOS_P04"
    v4=$($IP_CMD route show default 2>/dev/null || true)
    if [ -z "$v4" ]; then
        echo "Ya no hay ruta por defecto IPv4: ya sin Internet (no se cambia nada; 'restaurar' repone lo guardado)."
        return 0
    fi
    printf '%s\n' "$v4" > "$ruta_file"
    $IP_CMD -6 route show default 2>/dev/null | sed 's/ expires [^ ]*//' > "$ruta6_file" || true
    primera=$(head -n 1 "$ruta_file")
    gw=$(printf '%s\n' "$primera" | sed -n 's/.* via \([^ ]*\).*/\1/p')
    dev=$(printf '%s\n' "$primera" | sed -n 's/.* dev \([^ ]*\).*/\1/p')
    if [ -z "$gw" ] || [ -z "$dev" ]; then
        echo "Error: no se pudo leer pasarela y dispositivo de '$primera'; no se toca nada." >&2
        return 1
    fi
    printf '%s %s\n' "$gw" "$dev" > "$pasarela_file"
    : > "$anadidas"
    for red in 10.0.0.0/8 172.16.0.0/12 192.168.0.0/16; do
        if [ -n "$($IP_CMD route show "$red" 2>/dev/null)" ]; then
            echo "  Ruta $red ya existe: se deja como está."
            continue
        fi
        if $SUDO $IP_CMD route add "$red" via "$gw" dev "$dev"; then
            echo "$red" >> "$anadidas"
            echo "  Ruta añadida: $red via $gw dev $dev"
        else
            echo "Error: no se pudo añadir $red; no se quita la ruta por defecto." >&2
            return 1
        fi
    done
    while IFS= read -r linea; do
        [ -n "$linea" ] || continue
        # shellcheck disable=SC2086
        $SUDO $IP_CMD route del $linea || { echo "Error: no se pudo quitar '$linea'. Ejecuta: sh scripts/red_internet.sh restaurar" >&2; return 1; }
    done < "$ruta_file"
    if [ -s "$ruta6_file" ]; then
        while IFS= read -r linea; do
            [ -n "$linea" ] || continue
            # shellcheck disable=SC2086
            $SUDO $IP_CMD -6 route del $linea || echo "AVISO: no se pudo quitar '$linea' (IPv6)." >&2
        done < "$ruta6_file"
    fi
    if hay_internet; then
        echo "AVISO: aún hay ruta o ping a Internet (¿NetworkManager la repuso?). Repite 'cortar'." >&2
        return 1
    fi
    echo "SIN Internet: la LAN sigue. Para volver: sh scripts/red_internet.sh restaurar"
}

restaurar() {
    if [ ! -s "$ruta_file" ] && [ ! -s "$ruta6_file" ] && [ ! -s "$anadidas" ]; then
        echo "No hay nada guardado que restaurar en $DATOS_P04."
        return 0
    fi
    actual=$($IP_CMD route show default 2>/dev/null || true)
    if [ -z "$actual" ]; then
        restaurar_rutas "$ruta_file" -4
    fi
    restaurar_rutas "$ruta6_file" -6
    if [ -s "$anadidas" ] && [ -s "$pasarela_file" ]; then
        read -r gw dev < "$pasarela_file" || true
        while IFS= read -r red; do
            [ -n "$red" ] || continue
            $SUDO $IP_CMD route del "$red" via "$gw" dev "$dev" || echo "AVISO: no se pudo borrar la ruta $red" >&2
        done < "$anadidas"
    fi
    : > "$ruta_file"; : > "$ruta6_file"; : > "$anadidas"
    if $PING_CMD -c1 -W2 8.8.8.8 >/dev/null 2>&1; then
        echo "CON Internet: ping 8.8.8.8 correcto."
    else
        echo "Rutas repuestas; ping 8.8.8.8 aún falla: espera unos segundos o revisa 'ip route'." >&2
    fi
}

estado() {
    v4=$($IP_CMD route show default 2>/dev/null || true)
    if hay_internet; then
        if [ -n "$v4" ]; then
            echo "CON Internet (ruta por defecto: $(printf '%s' "$v4" | head -n 1))"
        else
            echo "CON Internet (responde ping a 8.8.8.8)"
        fi
    else
        echo "SIN Internet (sin ruta por defecto ni ping)"
    fi
}

case ${1:-} in
    cortar) cortar ;;
    restaurar) restaurar ;;
    estado) estado ;;
    -h|--help) uso ;;
    *) uso >&2; exit 2 ;;
esac
