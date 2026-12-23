#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Compila los shaders de esta carpeta a .qsb (qsb viene en qt6-shadertools). Los .qsb van en el repositorio: quien
# instala Aunori no necesita compilar. <nombre>.glsl se inserta en «//INCLUIR».
set -euo pipefail
cd "$(dirname "$0")"
QSB=${QSB:-/usr/lib/qt6/bin/qsb}
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
for f in *.vert *.frag; do
    python3 -I -c 'import sys; s=open(sys.argv[1]).read(); c=open(sys.argv[2]).read(); assert "//INCLUIR" in s; open(sys.argv[3],"w").write(s.replace("//INCLUIR", c))' "$f" "${f%.*}.glsl" "$tmp/$f"
    "$QSB" --glsl "100 es,120,150" --hlsl 50 --msl 12 -o "$f.qsb" "$tmp/$f"
done
echo "Shaders compilados: $(ls *.vert *.frag | tr '\n' ' ')"
