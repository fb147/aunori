#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Pruebas de F6 (barras). La aprobación visual es con la persona.
set -uo pipefail
cd "$(dirname "$0")/../.."
bien=0; total=0
correr() { total=$((total + 1)); if "$@"; then bien=$((bien + 1)); fi; }
correr bash pruebas/f06-barras/bandeja.sh
correr bash pruebas/f06-barras/barra.sh
correr bash pruebas/f06-barras/muelle.sh
correr bash pruebas/f06-barras/deslizador.sh
correr bash pruebas/f06-barras/rueda.sh
correr python3 pruebas/f06-barras/copiado.py
correr python3 -I pruebas/f06-barras/camara.py
correr bash pruebas/f06-barras/en_sesion.sh
echo
echo "F6: $bien de $total en verde."
[ "$bien" -eq "$total" ]
