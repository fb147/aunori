#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Pruebas de F16 (validación y publicación): rendimiento, portabilidad y colores. Para todas las fases: pruebas/todas.sh.
set -uo pipefail
cd "$(dirname "$0")/../.."
bien=0; total=0
correr() { total=$((total + 1)); if "$@"; then bien=$((bien + 1)); fi; }
correr bash pruebas/f16-publicacion/rendimiento.sh
correr bash pruebas/f16-publicacion/reposo.sh
correr bash pruebas/colores.sh
correr bash pruebas/portabilidad.sh
echo
echo "F16: $bien de $total en verde."
[ "$bien" -eq "$total" ]
