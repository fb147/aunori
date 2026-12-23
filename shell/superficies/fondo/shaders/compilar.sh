#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Compila los shaders del fondo a .qsb (qsb viene en qt6-shadertools). Los .qsb van en el
# repositorio: quien instala Aunori no necesita compilar. comun.glsl se inserta en «//INCLUIR».
set -euo pipefail
cd "$(dirname "$0")"
QSB=${QSB:-/usr/lib/qt6/bin/qsb}
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
for f in *.frag; do
    python3 -I -c 'import sys; s=open(sys.argv[1]).read(); c=open("comun.glsl").read(); assert "//INCLUIR" in s; open(sys.argv[2],"w").write(s.replace("//INCLUIR", c))' "$f" "$tmp/$f"
    "$QSB" --glsl "100 es,120,150" --hlsl 50 --msl 12 -o "$f.qsb" "$tmp/$f"
done
# el fondo del Modo lite: el mismo, sin la transición entre estilos
"$QSB" --glsl "100 es,120,150" --hlsl 50 --msl 12 -DQUIETA -o luz-quieta.frag.qsb "$tmp/luz.frag"
echo "Shaders compilados: $(ls *.frag | tr '\n' ' ')"
