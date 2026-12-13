#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# F8 en la sesión real, sin cambiar nada: el shell responde por IPC con todos sus canales, cada
# panel abre y cierra sin errores en el registro, y los atajos llaman a paneles que existen.
set -uo pipefail
cd "$(dirname "$0")/../.."
if ! command -v qs >/dev/null || ! qs -c aunori ipc show >/dev/null 2>&1; then
    echo "Sin shell de Aunori corriendo: se omite (en sesión)."; exit 0
fi
mal=0
canales=$(qs -c aunori ipc show 2>&1)
for t in shell avisos indicador pantallas captura isla tarjeta; do
    grep -q "target $t" <<<"$canales" || { echo "  falta el canal IPC $t"; mal=1; }
done
desde=$(date '+%Y-%m-%d %H:%M:%S')
for p in centro avisos calendario medios apps portapapeles pantallas captura apagado; do
    qs -c aunori ipc call shell alternar "$p" >/dev/null 2>&1 || { echo "  no abre $p"; mal=1; }
    sleep 0.35
    qs -c aunori ipc call shell cerrar "" >/dev/null 2>&1
    sleep 0.15
done
qs -c aunori ipc call shell cerrar "" >/dev/null 2>&1
errores=$(journalctl --user -u aunori-shell --since "$desde" --no-pager -o cat 2>/dev/null | grep -iv 'built against' | grep -iE 'error|ReferenceError|TypeError' || true)
[ -z "$errores" ] || { echo "  errores en el registro:"; echo "$errores" | head -5; mal=1; }
# Los atajos «shell alternar|abrir X» llaman a paneles que el shell conoce
for p in $(grep -oE 'shell\("shell (alternar|abrir) [a-z-]+' hypr/lua/07-atajos.lua | awk '{print $3}' | sort -u); do
    grep -q "\"$p\"" shell/comun/Estado.qml || echo "  aviso: el atajo pide «$p», que llega en otra fase"
done
[ $mal -eq 0 ] && echo "En sesión: paneles y canales bien." || exit 1
