#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# La tarjeta y la píldora del asistente (05 §20) en cada estado y en los cinco paisajes, dibujadas
# fuera de pantalla (QT_QPA_PLATFORM=offscreen: no se ve ninguna ventana). Falla si QML avisa algo o
# falta una captura. Sin sesión gráfica o sin qs, se salta.
set -uo pipefail
cd "$(dirname "$0")/../.."
if [ -z "${WAYLAND_DISPLAY:-}" ] || ! command -v qs >/dev/null; then
    echo "Galería del asistente: sin sesión gráfica, se salta."; exit 0
fi
sal="${XDG_CACHE_HOME:-$HOME/.cache}/aunori/pruebas/galeria-asistente"
mkdir -p "$sal"
export QT_QPA_PLATFORMTHEME= QT_PLUGIN_PATH= QS_ICON_THEME=breeze      # como la interfaz de verdad (systemd/aunori-shell.service)
mal=0
for caso in tierra,0,780 pradera,1,420 bosque,2,1120 mar,0,1380 montana,0,1130; do
    png="$sal/${caso//,/-}.png"
    rm -f "$png"
    avisos=$(QT_QPA_PLATFORM=offscreen AUNORI_GALERIA="$caso,$png" timeout 25 qs -p shell/galeria_asistente.qml 2>&1 \
             | grep -E 'WARN|ERROR' | grep -v -e 'built against' -e 'quickshell.hyprland.ipc' -e 'QT_QPA_PLATFORM' \
                 -e 'actually running wayland' -e 'toplevel-mapping' -e 'window masks' -e 'WARNING ---' || true)
    if [ -n "$avisos" ] || [ ! -s "$png" ]; then
        mal=$((mal + 1)); echo "  $caso: ${avisos:-sin captura}" | head -5
    fi
done
echo "Galería del asistente: $mal casos con avisos (capturas en $sal)."
[ "$mal" -eq 0 ]
