#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# La galería carga sin avisos de QML y se captura en cada paisaje (pruebas visuales).
# Necesita una sesión gráfica; sin ella se salta.
set -uo pipefail
cd "$(dirname "$0")/../.."
if [ -z "${WAYLAND_DISPLAY:-}" ] || ! command -v qs >/dev/null; then
    echo "Galería: sin sesión gráfica, se salta."; exit 0
fi
sal="${XDG_CACHE_HOME:-$HOME/.cache}/aunori/pruebas/galeria"
mkdir -p "$sal"
export QT_QPA_PLATFORMTHEME= QT_PLUGIN_PATH= QS_ICON_THEME=breeze      # como la interfaz de verdad (systemd/aunori-shell.service)
mal=0
for caso in tierra,0,780 pradera,1,420 bosque,2,1120 mar,0,1380 montana,0,1130; do
    png="$sal/${caso//,/-}.png"
    rm -f "$png"
    avisos=$(AUNORI_GALERIA="$caso,$png" timeout 25 qs -p shell/galeria.qml 2>&1 \
             | grep -E 'WARN|ERROR' | grep -v -e 'built against' -e 'quickshell.hyprland.ipc' || true)
    if [ -n "$avisos" ] || [ ! -s "$png" ]; then
        mal=$((mal + 1)); echo "  $caso: ${avisos:-sin captura}" | head -5
    fi
done
echo "Galería: $mal casos con avisos (capturas en $sal)."
[ "$mal" -eq 0 ]
