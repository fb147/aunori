#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# El muelle cuando no cabe (05 §8): a seis anchos, con hasta 60 apps y juegos y con la lupa en cada orilla, nada se
# sale de la pantalla ni se pierde. Sin ventana a la vista.   muelle.sh [FOTO.png]
set -uo pipefail
cd "$(dirname "$0")/../.."
if [ -z "${WAYLAND_DISPLAY:-}" ] || ! command -v qs >/dev/null || ! command -v dbus-run-session >/dev/null; then
    echo "Muelle: sin sesión gráfica o sin lo necesario, se salta."; exit 0
fi
h=$(mktemp -d); trap 'rm -rf "$h"' EXIT
mkdir -p "$h/.config/aunori" "$h/.cache/aunori"
python3 tema/generar_paletas.py --tablas "$h/.cache/aunori/paletas" >/dev/null 2>&1 || cp -r "${XDG_CACHE_HOME:-$HOME/.cache}/aunori/paletas" "$h/.cache/aunori/"
python3 tema/generar_iconos.py "$h/.cache/aunori/iconos" >/dev/null
printf '{"version":1,"apariencia":{"paisaje":"bosque","lite":true}}' >"$h/.config/aunori/ajustes.json"
sal=$(HOME="$h" XDG_CONFIG_HOME="$h/.config" XDG_CACHE_HOME="$h/.cache" XDG_STATE_HOME="$h/.state" QT_QPA_PLATFORM=offscreen AUNORI_SIN_SISTEMA=1 \
      AUNORI_MUELLE_FOTO="${1:-}" timeout 60 dbus-run-session --config-file=pruebas/bus_limpio.conf -- qs -p shell/galeria_muelle.qml 2>&1 | sed 's/\x1b\[[0-9;]*m//g')
grep -E "MUELLE|TypeError|ReferenceError|Binding loop" <<<"$sal" | sort -u | head -12 | sed 's/^.*MUELLE/Muelle:/'
grep -q "MUELLE [0-9]* casos, 0 mal" <<<"$sal" && ! grep -qE "TypeError|ReferenceError|Binding loop" <<<"$sal"
