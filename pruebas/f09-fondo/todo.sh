#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Pruebas de F9 (fondo y ciclo de vida).
set -uo pipefail
cd "$(dirname "$0")/../.."
bien=0; total=0
correr() { total=$((total + 1)); if "$@"; then bien=$((bien + 1)); fi; }
correr python3 -I pruebas/f09-fondo/prueba.py
correr bash pruebas/colores.sh
correr python3 -I pruebas/f09-fondo/puerta.py
correr bash pruebas/f09-fondo/bloqueo.sh
correr bash -c 'f="${XDG_CACHE_HOME:-$HOME/.cache}/aunori/fondo-actual.png"; if qs -c aunori ipc show >/dev/null 2>&1; then [ -s "$f" ] && echo "fondo-actual.png: bien." || { echo "  falta $f"; exit 1; }; else echo "Sin shell: se omite fondo-actual.png."; fi'
echo
echo "F9: $bien de $total en verde."
[ "$bien" -eq "$total" ]
