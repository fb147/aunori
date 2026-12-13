#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Estáticas del tema (03 §12, 04 §9, 11 §3): curvas, tiempos, tamaño de los QML y tokens."""
import json
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
fallos = []
qml = sorted((RAIZ / "shell").rglob("*.qml"))

for f in qml:
    rel = f.relative_to(RAIZ)
    lineas = f.read_text(encoding="utf-8").split("\n")
    if len(lineas) > 400:
        fallos.append(f"{rel}: {len(lineas)} líneas (máximo 400)")
    for n, l in enumerate(lineas, 1):
        # curvas: solo las tres de tema.json (BezierSpline con Tema.curva); Linear y InOutQuad donde se dijo
        for e in re.findall(r"Easing\.(\w+)", l):
            if e not in ("BezierSpline", "Linear", "InOutQuad"):
                fallos.append(f"{rel}:{n}: curva Easing.{e}")
        # tiempos de movimiento: duration con un número, fuera de Tema.qml y de los micromovimientos del
        # indicador (04 §5.4). Los «interval» de los Timer son lógica (sondeos, pausas de escritura), no
        # movimiento; las esperas que la persona ve sí van por Tema.espera.
        if rel.name not in ("Tema.qml", "Indicador.qml", "Demo.qml") and re.search(r"\bduration\s*:\s*\d", l):
            fallos.append(f"{rel}:{n}: tiempo escrito a mano")
        # escala de letra fija (03 §4): ningún pixelSize ni pointSize suelto
        if rel.name not in ("Texto.qml", "Campo.qml") and re.search(r"font\.(pixelSize|pointSize)\s*:(?!\s*(Math\.round\()?Tema\.)", l):
            fallos.append(f"{rel}:{n}: tamaño de letra fuera de la escala")

fuente = json.loads((RAIZ / "tema/paletas/fuente.json").read_text(encoding="utf-8"))
tokens = fuente["paisajes"]["tierra"]["dia"]
tema = (RAIZ / "shell/comun/Tema.qml").read_text(encoding="utf-8")
def camel(t):
    p = t.split("_")
    return p[0] + "".join(x.capitalize() for x in p[1:])
for t in tokens:
    if f'property color {camel(t)}: _c("{t}")' not in tema or f"Behavior on {camel(t)} " not in tema:
        fallos.append(f"Tema.qml: falta el token {t} o su fundido")

for f in fallos:
    print("  " + f)
print(f"Estáticas del tema: {len(fallos)} fallos ({len(qml)} archivos QML, {len(tokens)} tokens).")
sys.exit(1 if fallos else 0)
