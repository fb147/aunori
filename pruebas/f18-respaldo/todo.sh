#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Pruebas de la sesión de respaldo y de la pantalla de entrada (02 §5.1, 04 §6.2). Nada de aquí abre ni cierra una
# sesión de verdad: los compositores son de mentira y viven en carpetas temporales.
set -uo pipefail
cd "$(dirname "$0")/../.."
bien=0; total=0
correr() { total=$((total + 1)); if "$@"; then bien=$((bien + 1)); fi; }
for f in pruebas/f18-respaldo/*.py; do correr python3 -I "$f"; done
echo
echo "F18, respaldo: $bien de $total en verde."
[ "$bien" -eq "$total" ]
