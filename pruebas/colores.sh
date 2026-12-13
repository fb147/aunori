#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# 03 §3.1 y 11 §3: ningún archivo del shell escribe un color; todo sale de Tema.qml.
# Tampoco la configuración de Hyprland: sus colores llegan en datos.lua.
# La única palabra de color permitida fuera de Tema.qml es "transparent" (solo cuenta si se asigna a
# una propiedad de color: «red» también es la red Wi-Fi).
set -uo pipefail
cd "$(dirname "$0")/.."
mal=$(grep -rn --include='*.qml' -E '#[0-9a-fA-F]{3,8}\b|Qt\.(rgba|hsla|hsva|rgb)\(|[cC]olor[A-Za-z.]*\s*:\s*"(white|black|red|green|blue|gray|grey|yellow|orange|purple|pink)"' shell \
      | grep -v '^shell/comun/Tema.qml:' || true)
mal_h=$(grep -rn --include='*.lua' -E 'rgba?\([0-9a-fA-F]{6,8}\)|0x[0-9a-fA-F]{8}|#[0-9a-fA-F]{6}\b' hypr || true)
[ -n "$mal_h" ] && mal=$(printf '%s\n%s' "$mal" "$mal_h")
n=$(printf '%s' "$mal" | grep -c . || true)
[ "$n" -gt 0 ] && printf '%s\n' "$mal" | sed 's/^/  /'
echo "Colores: $n escritos a mano."
[ "$n" -eq 0 ]
