#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Pruebas de F13 (cuentas): conciliación con un Google falso, controles ↔ catálogo y sin secretos.
set -uo pipefail
cd "$(dirname "$0")/../.."
bien=0; total=0
correr() { total=$((total + 1)); if "$@"; then bien=$((bien + 1)); fi; }
correr python3 -I pruebas/f13-cuentas/prueba.py
correr python3 -I pruebas/f13-cuentas/prueba_conciliar.py
correr python3 -I pruebas/f13-cuentas/recordatorios.py
correr python3 -I pruebas/f13-cuentas/enlace.py
correr python3 -I pruebas/f13-cuentas/carpetas.py
correr python3 -I pruebas/f13-cuentas/encargos_web.py
correr python3 -I pruebas/f13-cuentas/rumbo.py
correr python3 -I pruebas/f13-cuentas/drive_cifrado.py
correr python3 -I pruebas/f11-ajustes/prueba.py
correr bash pruebas/portabilidad.sh
echo
echo "F13: $bien de $total en verde. Las comprobaciones con un teléfono real (12 §10) las hace la persona."
[ "$bien" -eq "$total" ]
