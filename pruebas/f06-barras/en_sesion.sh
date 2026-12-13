#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# F6 en la sesión real: el servicio del shell, sus capas por pantalla, los receptores de IPC,
# el tamaño de los archivos QML (02 §4.1: ~400 líneas) y la CPU en reposo (< 1 %).
set -uo pipefail
AUNORI_DIR="$(cd "$(dirname "$0")/../.." && pwd)"
export HYPRLAND_INSTANCE_SIGNATURE="${HYPRLAND_INSTANCE_SIGNATURE:-$(ls -t "$XDG_RUNTIME_DIR/hypr/" 2>/dev/null | head -1)}"
bien=0; total=0
cumple() { total=$((total + 1)); if eval "$2"; then bien=$((bien + 1)); else echo "  falla: $1"; fi; }

cumple "ningún QML pasa de 400 líneas" '! find "$AUNORI_DIR/shell" -name "*.qml" -exec awk "END{if(NR>400)print FILENAME}" {} \; | grep -q .'
cumple "colores: ninguno a mano" 'bash "$AUNORI_DIR/pruebas/colores.sh" >/dev/null'
if ! systemctl --user is-active -q aunori-shell; then
    echo "En sesión: aunori-shell no está activo, se salta lo demás."
else
    pantallas=$(hyprctl monitors -j | python3 -I -c 'import json,sys;print(len(json.load(sys.stdin)))')
    for capa in aunori-fondo aunori-barra aunori-muelle aunori-lateral; do
        cumple "una capa $capa por pantalla" "[ \$(hyprctl layers -j | grep -c '\"namespace\": \"$capa\"') -eq $pantallas ]"
    done
    cumple "receptores de IPC (barra, shell, avisos, vista, entornos)" '[ "$(qs -c aunori ipc show | grep -c "^target")" -ge 5 ]'
    cumple "sin errores de QML" '! journalctl --user -u aunori-shell --since "$(systemctl --user show -p ActiveEnterTimestamp --value aunori-shell)" --no-pager -o cat | grep -E "ERROR|TypeError|ReferenceError" | grep -q .'
    P=$(systemctl --user show -p MainPID --value aunori-shell)
    sleep 4   # que termine lo que dejó la prueba anterior (el indicador de F5 brilla unos segundos)
    # Dos intentos: si la primera ventana de 10 s cae en un remate de la prueba anterior, la segunda mide el reposo
    qs -c aunori ipc call fondo quieto 30 >/dev/null 2>&1   # el fondo vivo se mide en F16
    for intento in 1 2; do
        a=$(awk '{print $14+$15}' /proc/$P/stat); sleep 10; b=$(awk '{print $14+$15}' /proc/$P/stat)
        [ $((b - a)) -lt 10 ] && break
    done
    qs -c aunori ipc call fondo quieto 0 >/dev/null 2>&1
    cumple "CPU en reposo < 1 % ($((b - a)) ticks en 10 s)" '[ $((b - a)) -lt 10 ]'
fi
echo "F6 en sesión: $bien de $total."
[ "$bien" -eq "$total" ]
