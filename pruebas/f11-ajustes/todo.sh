#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Pruebas de F11 (Ajustes).
set -uo pipefail
cd "$(dirname "$0")/../.."
bien=0; total=0
correr() { total=$((total + 1)); if "$@"; then bien=$((bien + 1)); fi; }
correr python3 -I pruebas/f11-ajustes/prueba.py
correr python3 -I pruebas/f11-ajustes/prueba_bluetooth.py
correr bash pruebas/colores.sh
correr python3 -I pruebas/f10-personalizacion/prueba_motor.py
echo
echo "F11: $bien de $total en verde."
[ "$bien" -eq "$total" ]
