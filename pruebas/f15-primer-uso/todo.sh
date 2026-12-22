#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Pruebas de F15 (primer uso y respaldo): bienvenida, recorrido y el respaldo con restic de verdad, si está.
set -uo pipefail
cd "$(dirname "$0")/../.."
bien=0; total=0
correr() { total=$((total + 1)); if "$@"; then bien=$((bien + 1)); fi; }
correr python3 -I pruebas/f15-primer-uso/prueba.py
correr python3 -I pruebas/f15-primer-uso/prueba_respaldo.py
correr python3 -I pruebas/f11-ajustes/prueba.py
correr bash pruebas/colores.sh
correr bash pruebas/portabilidad.sh
echo
echo "F15: $bien de $total en verde."
[ "$bien" -eq "$total" ]
