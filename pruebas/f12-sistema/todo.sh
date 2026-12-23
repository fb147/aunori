#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Pruebas de F12 (sistema): el árbitro, el módulo nvidia y el reposo (sin dormir el equipo).
set -uo pipefail
cd "$(dirname "$0")/../.."
bien=0; total=0
correr() { total=$((total + 1)); if "$@"; then bien=$((bien + 1)); fi; }
correr python3 -I pruebas/f12-sistema/prueba.py
correr python3 -I pruebas/f12-sistema/juegos.py
correr python3 -I pruebas/f12-sistema/prueba_brillo.py
correr bash -c '[ -f "${XDG_RUNTIME_DIR:-/tmp}/aunori/energia.json" ] && echo "energia.json: bien." || { echo "  aunori-sesion no escribió energia.json"; exit 1; }'
for m in nvidia reposo; do
    if grep -q "\"$m\"" "${XDG_CONFIG_HOME:-$HOME/.config}/aunori/instalacion.json" 2>/dev/null; then correr bash "modulos/$m/probar"; fi
done
echo
echo "F12: $bien de $total en verde. Las pruebas físicas del reposo (08 §10) las hace la persona."
[ "$bien" -eq "$total" ]
