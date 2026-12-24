#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# La rueda del ratón (03 §8.10): una muesca avanza lo mismo con cualquier ratón, también en Modo lite; y todo lo que se
# desplaza la usa. Sin ventana a la vista.
set -uo pipefail
cd "$(dirname "$0")/../.."
mal=0
while IFS= read -r a; do
    python3 -I - "$a" <<'P' || mal=1
import re, sys
s = open(sys.argv[1], encoding="utf-8").read()
hay = len(re.findall(r"^\s*(?:Flickable|ListView|GridView)\s*\{", s, re.M)); tiene = len(re.findall(r"\bRueda\s*\{", s))
if tiene < hay:
    print(f"Rueda: {sys.argv[1]}: {hay} que se desplazan y {tiene} con «Rueda {{}}»"); sys.exit(1)
P
done < <(grep -rlE '^\s*(Flickable|ListView|GridView)\s*\{' shell --include=*.qml | grep -v 'vista/Ventanas.qml')   # esa sigue a Alt + Tab
if [ -z "${WAYLAND_DISPLAY:-}" ] || ! command -v qs >/dev/null || ! command -v dbus-run-session >/dev/null; then
    echo "Rueda: sin sesión gráfica o sin lo necesario, se salta."; exit $mal
fi
base=$(mktemp -d); trap 'rm -rf "$base"' EXIT
banco() {   # banco <lite>
    local h="$base/$1"
    mkdir -p "$h/.config/aunori" "$h/.cache/aunori"
    python3 tema/generar_paletas.py --tablas "$h/.cache/aunori/paletas" >/dev/null 2>&1 || cp -r "${XDG_CACHE_HOME:-$HOME/.cache}/aunori/paletas" "$h/.cache/aunori/"
    python3 tema/generar_iconos.py "$h/.cache/aunori/iconos" >/dev/null
    printf '{"version":1,"apariencia":{"paisaje":"bosque","lite":%s}}' "$1" >"$h/.config/aunori/ajustes.json"
    HOME="$h" XDG_CONFIG_HOME="$h/.config" XDG_CACHE_HOME="$h/.cache" XDG_STATE_HOME="$h/.state" QT_QPA_PLATFORM=offscreen AUNORI_SIN_SISTEMA=1 \
        timeout 45 dbus-run-session --config-file=pruebas/bus_limpio.conf -- qs -p shell/galeria_rueda.qml 2>&1 | sed 's/\x1b\[[0-9;]*m//g' >"$base/$1.txt"
}
banco false & banco true & wait
for l in false true; do
    n=$([ $l = true ] && echo "Rueda, Modo lite" || echo "Rueda")
    grep -E "RUEDA mal|RUEDA bien|RUEDA [0-9]+ mal|TypeError|ReferenceError|Binding loop|is not a type|Error" "$base/$l.txt" | sort -u | head -12 | sed "s/^.*RUEDA/$n:/"
    grep -q "RUEDA bien" "$base/$l.txt" && ! grep -qE "TypeError|ReferenceError|Binding loop" "$base/$l.txt" || mal=1
    [ "${VER:-}" = 1 ] && grep "RUEDA ok" "$base/$l.txt" | sed 's/^.*RUEDA/   /'
done
exit $mal
