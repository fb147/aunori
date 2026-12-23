#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# El deslizador (03 §8.5): arrastrarlo dice al soltar el valor final y de dónde partió, para que Deshacer vuelva ahí.
# Sin ventana a la vista.
set -uo pipefail
cd "$(dirname "$0")/../.."
if [ -z "${WAYLAND_DISPLAY:-}" ] || ! command -v qs >/dev/null || ! command -v dbus-run-session >/dev/null; then
    echo "Deslizador: sin sesión gráfica o sin lo necesario, se salta."; exit 0
fi
h=$(mktemp -d); trap 'rm -rf "$h"' EXIT
mkdir -p "$h/.config/aunori" "$h/.cache/aunori"
python3 tema/generar_paletas.py --tablas "$h/.cache/aunori/paletas" >/dev/null 2>&1 || cp -r "${XDG_CACHE_HOME:-$HOME/.cache}/aunori/paletas" "$h/.cache/aunori/"
python3 tema/generar_iconos.py "$h/.cache/aunori/iconos" >/dev/null
printf '{"version":1,"apariencia":{"paisaje":"bosque","lite":true}}' >"$h/.config/aunori/ajustes.json"
sal=$(HOME="$h" XDG_CONFIG_HOME="$h/.config" XDG_CACHE_HOME="$h/.cache" XDG_STATE_HOME="$h/.state" QT_QPA_PLATFORM=offscreen AUNORI_SIN_SISTEMA=1 \
      timeout 30 dbus-run-session --config-file=pruebas/bus_limpio.conf -- qs -p shell/galeria_deslizador.qml 2>&1 | sed 's/\x1b\[[0-9;]*m//g')
grep -E "DESLIZADOR|TypeError|ReferenceError|Binding loop" <<<"$sal" | sort -u | head -12 | sed 's/^.*DESLIZADOR/Deslizador:/'
grep -q "DESLIZADOR bien" <<<"$sal" && ! grep -qE "TypeError|ReferenceError|Binding loop" <<<"$sal"
