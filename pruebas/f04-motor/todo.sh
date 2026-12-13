#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Pruebas de F4 (motor base).
set -uo pipefail
cd "$(dirname "$0")/../.."
bien=0; total=0
correr() { total=$((total + 1)); if "$@"; then bien=$((bien + 1)); fi; }
correr python3 -I pruebas/f04-motor/prueba_motor.py
correr bash -c 'python3 -I -B -c "import sys; [compile(open(f).read(), f, \"exec\") for f in sys.argv[1:]]" motor/aunori/*.py motor/bin/* tema/*.py && echo "Compilación: bien."'
echo
echo "F4: $bien de $total en verde."
[ "$bien" -eq "$total" ]
