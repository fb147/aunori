#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Pruebas de F3 (color y tema).
set -uo pipefail
cd "$(dirname "$0")/../.."
bien=0; total=0
correr() { total=$((total + 1)); if "$@"; then bien=$((bien + 1)); fi; }
correr python3 -I tema/extraer.py --comprobar
correr python3 -I tema/generar_paletas.py --revisar
correr python3 -I pruebas/f03-tema/ansi.py
correr python3 -I pruebas/f03-tema/apps.py
correr bash pruebas/colores.sh
correr bash pruebas/compila_qml.sh
correr python3 -I pruebas/f03-tema/estaticas.py
correr bash pruebas/f03-tema/galeria.sh
# textos que se salen, se cortan o se enciman: solo en una sesión con el shell andando
if qs -c aunori ipc show >/dev/null 2>&1; then correr python3 -I pruebas/f03-tema/revisar_diseno.py; fi
echo
echo "F3: $bien de $total en verde."
[ "$bien" -eq "$total" ]
