#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Pruebas de F5 (Hyprland base).
set -uo pipefail
cd "$(dirname "$0")/../.."
bien=0; total=0
correr() { total=$((total + 1)); if "$@"; then bien=$((bien + 1)); fi; }
correr python3 -I pruebas/f05-hypr/prueba_datos.py
correr python3 -I pruebas/f05-hypr/prueba_lua.py
correr python3 -I pruebas/f05-hypr/prueba_pantallas.py
correr bash -c 'AUNORI_HYPR_ESTRICTO=1 Hyprland --verify-config -c hypr/hyprland.lua 2>&1 | grep -q "config ok" && echo "verify-config: config ok."'
correr bash -c 'for f in hypr/hyprland.lua hypr/lua/*.lua; do luac -p "$f" || exit 1; done; echo "Lua: sintaxis bien."'
correr bash pruebas/f05-hypr/en_sesion.sh
echo
echo "F5: $bien de $total en verde."
[ "$bien" -eq "$total" ]
