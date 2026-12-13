#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Todas las pruebas de Aunori, fase por fase (11 §2). Sale con 1 si alguna fase no queda en verde.
# Las de F2 (módulos del sistema) y F3 (galería) necesitan la sesión de Hyprland abierta.
set -uo pipefail
cd "$(dirname "$0")/.."
bien=0; total=0; malas=()
# Las pruebas en sesión cambian de entorno y escritorio: al final, la persona vuelve a donde estaba
if [ -n "${HYPRLAND_INSTANCE_SIGNATURE:-}" ]; then
    estado="${XDG_STATE_HOME:-$HOME/.local/state}/aunori/entorno"
    entorno0=$(cat "$estado" 2>/dev/null || true)
    ventana0=$(hyprctl activewindow -j 2>/dev/null | python3 -I -c 'import json,sys
try: print(json.load(sys.stdin).get("address",""))
except Exception: pass')
    volver() {
        [ -n "$entorno0" ] && hyprctl eval "AUNORI.escritorios.entorno_cambiar($entorno0)" >/dev/null && sleep 1.2
        [ -n "$ventana0" ] && hyprctl eval "AUNORI.escritorios.ir_a_ventana('$ventana0')" >/dev/null
    }
    trap volver EXIT
fi
# la salida completa de cada fase queda en su bitácora; aquí se ve solo la última línea
bitacoras="${XDG_CACHE_HOME:-$HOME/.cache}/aunori/pruebas/bitacoras"
mkdir -p "$bitacoras"
for d in pruebas/f*/; do
    [ -f "$d/todo.sh" ] || continue
    total=$((total + 1))
    t0=$(date +%s)
    log="$bitacoras/$(basename "$d").log"
    timeout 900 bash "$d/todo.sh" >"$log" 2>&1; r=$?
    linea=$(tail -n 1 "$log")
    printf '  %-22s %s (%s s)\n' "$(basename "$d")" "$linea" "$(( $(date +%s) - t0 ))"
    if [ "$r" -eq 0 ]; then bien=$((bien + 1)); else malas+=("$(basename "$d")"); fi
done
echo
echo "Aunori: $bien de $total fases en verde.${malas:+ Fallan: ${malas[*]}}"
[ ${#malas[@]} -eq 0 ] || echo "La salida completa de cada fase: $bitacoras"
[ "$bien" -eq "$total" ]
