#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""03 §12: color1…6 de kitty son rojo, verde, amarillo, azul, magenta y cian (y sus brillantes)
en los cinco paisajes y en las tres fases, y se leen sobre el fondo (contraste 4.5)."""
import datetime as dt
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tema"))
import color as c  # noqa: E402
import generar_apps as a  # noqa: E402
import generar_paletas as g  # noqa: E402

PROMESA = {1: 28, 2: 140, 3: 85, 4: 250, 5: 330, 6: 195}
mal = 0
for p in g.fuente()["orden"]:
    A = a.ansi(p)
    for hora in (13, 19, 23):   # día, atardecer, noche
        fondo = g.paleta(p, 0, dt.datetime(2026, 1, 1, hora))["colores"]["fondo"]
        for n, matiz in PROMESA.items():
            for k in (n, n + 8):
                _, _, h = c.a_oklch(A[k])
                d = abs((h - matiz + 180) % 360 - 180)
                r = c.contraste(A[k], fondo)
                if d > 12 or r < 4.5:
                    mal += 1
                    print(f"  {p} {hora}h color{k}: matiz desviado {d:.0f}°, contraste {r:.2f}")
print(f"Colores de kitty: {mal} fuera de lo prometido (5 paisajes × 3 fases × 12).")
sys.exit(1 if mal else 0)
