#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Pruebas de F8 (paneles y avisos).
set -uo pipefail
cd "$(dirname "$0")/../.."
bien=0; total=0
correr() { total=$((total + 1)); if "$@"; then bien=$((bien + 1)); fi; }
correr python3 -I pruebas/f08-paneles/prueba_motor.py
correr bash -c 'for n in agenda tareas ajustes; do python3 -I -c "import sys;sys.path.insert(0,\"motor\");from aunori import datos;e=datos.validar(datos.fabrica(\"$n\"),datos.esquema(\"$n\"));sys.exit(1 if e else 0)" || exit 1; done; echo "Fábrica contra esquemas: bien."'
correr bash pruebas/colores.sh
correr bash pruebas/f08-paneles/avisos.sh
correr bash pruebas/f08-paneles/en_sesion.sh
echo
echo "F8: $bien de $total en verde."
[ "$bien" -eq "$total" ]
