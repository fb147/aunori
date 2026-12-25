#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# En reposo no se dibuja (11 §4): nada de animaciones infinitas en lo que siempre está a la vista, y lo que respira, a pasos.
# Se cuentan los cuadros sin ventana a la vista y con datos inventados (una tarea para mañana en un HOME temporal).
set -uo pipefail
cd "$(dirname "$0")/../.."
mal=0
# Una animación infinita redibuja su ventana entera a la frecuencia del monitor. En estas ventanas solo caben las de un
# momento corto: el punto del modo editar y el ícono de una app que se está abriendo. Para lo demás, «Vaiven»
sobran=$(grep -rnE 'Animation\.Infinite|loops: *-1' shell/superficies/{barra,fondo,inicio,lateral,muelle} --include='*.qml' \
         | grep -vE '^shell/superficies/inicio/Inicio\.qml:[0-9]+:.*running: v\.editando |^shell/superficies/muelle/IconoApp\.qml:[0-9]+:.*running: a\.abriendo ')
if [ -n "$sobran" ]; then echo "Reposo: animación infinita en lo que siempre se ve (usa «Vaiven»):"; echo "$sobran" | cut -c1-160 | sed 's/^/  /'; mal=1; fi
if [ -z "${WAYLAND_DISPLAY:-}" ] || ! command -v qs >/dev/null || ! command -v dbus-run-session >/dev/null; then
    echo "Reposo: sin sesión gráfica o sin lo necesario, se salta la cuenta de cuadros."; exit $mal
fi
h=$(mktemp -d); trap 'rm -rf "$h"' EXIT
mkdir -p "$h/.config/aunori" "$h/.cache/aunori" "$h/.state/aunori" "$h/run"; chmod 700 "$h/run"
python3 tema/generar_paletas.py --tablas "$h/.cache/aunori/paletas" >/dev/null 2>&1 || cp -r "${XDG_CACHE_HOME:-$HOME/.cache}/aunori/paletas" "$h/.cache/aunori/"
python3 tema/generar_iconos.py "$h/.cache/aunori/iconos" >/dev/null
echo '{"version":1,"apariencia":{"paisaje":"bosque","efectos":"fuerte","botones":{"rendimiento":false}}}' >"$h/.config/aunori/ajustes.json"
printf '{"cosas":[{"id":"pen-prueba","clase":"tarea","texto":"Tarea inventada","fecha":"%s","elemento":"","falta":"","lista":false}],"proyectos":{}}' \
    "$(date -d tomorrow +%F)" >"$h/.state/aunori/rumbo.json"
HOME="$h" XDG_CONFIG_HOME="$h/.config" XDG_CACHE_HOME="$h/.cache" XDG_STATE_HOME="$h/.state" QT_QPA_PLATFORM=offscreen AUNORI_SIN_SISTEMA=1 \
    timeout 45 dbus-run-session --config-file=pruebas/bus_limpio.conf -- qs -p shell/galeria_reposo.qml 2>&1 | sed 's/\x1b\[[0-9;]*m//g' >"$h/sal.txt"
grep -E "REPOSO (mal|bien)|REPOSO [0-9]+ mal|TypeError|ReferenceError|Binding loop|is not a type" "$h/sal.txt" | sort -u | head -12 | sed 's/^.*REPOSO/Reposo:/'
[ "${VER:-}" = 1 ] && grep "REPOSO ok" "$h/sal.txt" | sed 's/^.*REPOSO/   /'
grep -q "REPOSO bien" "$h/sal.txt" && ! grep -qE "TypeError|ReferenceError|Binding loop" "$h/sal.txt" || mal=1
exit $mal
