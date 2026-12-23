#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Pruebas de F11 (Ajustes).
set -uo pipefail
cd "$(dirname "$0")/../.."
bien=0; pids=()
for p in "python3 -I pruebas/f11-ajustes/prueba.py" "python3 -I pruebas/f11-ajustes/prueba_bluetooth.py" "python3 -I pruebas/f11-ajustes/prueba_vpn.py" "python3 -I pruebas/f11-ajustes/prueba_al_entrar.py" "python3 -I pruebas/f11-ajustes/prueba_discos.py" "python3 -I pruebas/f11-ajustes/prueba_wifi.py" \
         "bash pruebas/colores.sh" "python3 -I pruebas/f10-personalizacion/prueba_motor.py"; do
    $p & pids+=($!)          # a la vez: no se tocan entre sí
done
total=${#pids[@]}
for p in "${pids[@]}"; do wait "$p" && bien=$((bien + 1)); done
echo
echo "F11: $bien de $total en verde."
[ "$bien" -eq "$total" ]
