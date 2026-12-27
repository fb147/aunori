#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Pruebas de F15 (primer uso y respaldo): bienvenida, recorrido y el respaldo con restic de verdad, si está.
set -uo pipefail
cd "$(dirname "$0")/../.."
bien=0; pids=()
# a la vez: no se tocan entre sí, y la del respaldo tarda un minuto (cada orden de restic deriva su clave)
for p in "python3 -I pruebas/f15-primer-uso/prueba.py" "python3 -I pruebas/f15-primer-uso/prueba_respaldo.py" "python3 -I pruebas/f15-primer-uso/prueba_programas.py" "python3 -I pruebas/f11-ajustes/prueba.py" \
         "bash pruebas/f15-primer-uso/prueba_instalador.sh" "bash pruebas/colores.sh" "bash pruebas/portabilidad.sh"; do
    $p & pids+=($!)
done
total=${#pids[@]}
for p in "${pids[@]}"; do wait "$p" && bien=$((bien + 1)); done
echo
echo "F15: $bien de $total en verde."
[ "$bien" -eq "$total" ]
