#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Pruebas de F10 (personalización).
set -uo pipefail
cd "$(dirname "$0")/../.."
bien=0; total=0
correr() { total=$((total + 1)); if "$@"; then bien=$((bien + 1)); fi; }
correr python3 -I pruebas/f10-personalizacion/prueba_motor.py
correr python3 pruebas/f10-personalizacion/prueba_inicio.py
correr bash pruebas/colores.sh
correr bash -c 'if qs -c aunori ipc show >/dev/null 2>&1; then qs -c aunori ipc show | grep -q "target inicio" && echo "IPC inicio: bien." || { echo "  falta el objetivo IPC inicio"; exit 1; }; else echo "Sin shell: se omite el IPC."; fi'
echo
echo "F10: $bien de $total en verde."
[ "$bien" -eq "$total" ]
