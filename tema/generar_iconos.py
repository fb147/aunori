#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Íconos de sistema en degradado (03 §9.1).

Lee shell/iconos/*.svg (lineales, trazo blanco) y escribe cada uno con el degradado
brillo_fin → acento2 → acento, de la esquina superior izquierda a la inferior derecha, en
~/.cache/aunori/iconos/<paisaje>-<variante>/. Usa la paleta de día: los íconos cambian con el
paisaje, no con la hora. Cero efectos en tiempo real.

Uso: generar_iconos.py [CARPETA]
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import generar_paletas as g  # noqa: E402
from textos import n  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
ORIGEN = RAIZ / "shell" / "iconos"


def degradado(svg: str, p: dict) -> str:
    defs = ('<defs><linearGradient id="r" x1="3" y1="3" x2="21" y2="21" gradientUnits="userSpaceOnUse">'
            f'<stop offset="0" stop-color="{p["brillo_fin"]}"/><stop offset="0.5" stop-color="{p["acento2"]}"/>'
            f'<stop offset="1" stop-color="{p["acento"]}"/></linearGradient></defs>')
    svg = svg.replace('stroke="currentColor"', 'stroke="url(#r)"').replace('fill="currentColor"', 'fill="url(#r)"')
    i = svg.index(">") + 1
    return svg[:i] + defs + svg[i:]


def generar(destino: Path) -> int:
    datos = g.fuente()
    n = 0
    for paisaje in datos["orden"]:
        for variante in range(3):
            p = g.paleta_dia(paisaje, variante, datos)
            d = destino / f"{paisaje}-{variante}"
            d.mkdir(parents=True, exist_ok=True)
            for svg in sorted(ORIGEN.glob("*.svg")):
                (d / svg.name).write_text(degradado(svg.read_text(encoding="utf-8"), p), encoding="utf-8")
                n += 1
    return n


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1].startswith("-"):   # «--help» no es una carpeta
        print(__doc__.strip())
        sys.exit(0 if sys.argv[1] in ("-h", "--help", "--ayuda") else 2)
    destino = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
        os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "aunori" / "iconos"
    print(n(generar(destino), "1 ícono en {destino}", "{n} íconos en {destino}", destino=destino))
