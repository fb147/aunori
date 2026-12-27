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
        if rel.name not in ("Tema.qml", "CuerpoIndicador.qml", "Demo.qml") and re.search(r"\bduration\s*:\s*\d", l):
            fallos.append(f"{rel}:{n}: tiempo escrito a mano")
        # escala de letra fija (03 §4): ningún pixelSize ni pointSize suelto
        if rel.name not in ("Texto.qml", "Campo.qml") and re.search(r"font\.(pixelSize|pointSize)\s*:(?!\s*(Math\.round\()?Tema\.)", l):
            fallos.append(f"{rel}:{n}: tamaño de letra fuera de la escala")
        # subir dos o más padres sin id: al mover una pieza deja de encontrar el dato y no avisa (el muelle del
        # editor salía vacío). Se permite solo si comprueba que está
        if "parent.parent" in l and "undefined" not in l:
            fallos.append(f"{rel}:{n}: «parent.parent»: ponle un id")
        # lo que se abre para la persona, con Abrir: dentro del servicio de la interfaz se cerraría con ella
        if "execDetached" in l and re.search(r"xdg-open|gio\W+open|dolphin|kitty|wl-copy", l):
            fallos.append(f"{rel}:{n}: ábrelo con Abrir.cosa() o Abrir.app()")

# soltar algo que se arrastra: con Qt 6.12, «translation» ya vale 0 cuando «active» pasa a falso (un aviso arrastrado
# ni se descartaba ni se guardaba); lo que se recorrió queda en «persistentTranslation»
for f in qml:
    t = f.read_text(encoding="utf-8")
    for m in re.finditer(r"onActiveChanged:[^\n{]*(\{(?:[^{}]|\{[^{}]*\})*\}|[^\n]*)", t):
        codigo = re.sub(r"//[^\n]*", "", m.group(1))
        if "DragHandler" in t[max(0, m.start() - 400):m.start()] and re.search(r"(?<![A-Za-z])translation\b", codigo):
            fallos.append(f"{f.relative_to(RAIZ)}:{t[:m.start()].count(chr(10)) + 1}: al soltar, usa persistentTranslation")

# «Estado.x», «Tema.x»…: si x no existe, QML da undefined y no avisa. Todo lo que se pide a un dato compartido
# tiene que estar declarado en él
textos = {f: re.sub(r"/\*.*?\*/|//[^\n]*", "", f.read_text(encoding="utf-8"), flags=re.S) for f in qml}
comunes = {}
for f, t in textos.items():
    if "pragma Singleton" in f.read_text(encoding="utf-8"):
        d = {x for p in (r"\bproperty\s+(?:list<)?[\w.]+>?\s+(\w+)", r"\bproperty alias (\w+)", r"\bfunction (\w+)", r"\bsignal (\w+)")
             for x in re.findall(p, t)}
        comunes[f.stem] = d | {x + "Changed" for x in d}
for f, t in textos.items():
    for m in re.finditer(r"(?<![\w.\"'])(" + "|".join(comunes) + r")\.([a-zA-Z_]\w*)", t):
        if m.group(2) not in comunes[m.group(1)] and m.group(2) != "qml":
            fallos.append(f"{f.relative_to(RAIZ)}: {m.group(0)} no existe")

# «parent.x» dentro de un control que guarda su contenido aparte (Vidrio, Seccion…): ahí «parent» es ese contenido, no el
# control, y un dato propio sale undefined sin avisar (el letrero de un escritorio vacío decía siempre «Libre»)
DE_ITEM = set("""x y z width height implicitWidth implicitHeight top bottom left right horizontalCenter verticalCenter baseline parent
opacity visible enabled scale rotation focus activeFocus clip state children childrenRect data resources mapToItem mapFromItem forceActiveFocus""".split())
aparte = {f.stem for f, t in textos.items() if re.search(r"default property alias \w+:\s*\w+\.(?:data|children)", t)}
for f, t in textos.items():
    pila = []
    for m in re.finditer(r'"(?:\\.|[^"\\\n])*"|([A-Z]\w*)\s*\{|\{|\}|\bparent\.([A-Za-z_]\w*)', t):
        if m[0] == "}":
            pila = pila[:-1]
        elif m[0].endswith("{"):
            pila.append(m[1])
        elif m[2] and m[2] not in DE_ITEM and [x for x in pila if x][-2:-1] and [x for x in pila if x][-2] in aparte:
            fallos.append(f"{f.relative_to(RAIZ)}:{t[:m.start()].count(chr(10)) + 1}: «{m[0]}» no llega al control: ponle un id")

fuente = json.loads((RAIZ / "tema/paletas/fuente.json").read_text(encoding="utf-8"))
tokens = fuente["paisajes"]["tierra"]["dia"]
tema = (RAIZ / "shell/comun/Tema.qml").read_text(encoding="utf-8")
def camel(t):
    p = t.split("_")
    return p[0] + "".join(x.capitalize() for x in p[1:])
for t in tokens:
    if f'property color {camel(t)}: _c("{t}")' not in tema or f"Behavior on {camel(t)} " not in tema:
        fallos.append(f"Tema.qml: falta el token {t} o su fundido")

# Un texto que se ve y tiene traducción, escrito sin Idioma.t: en inglés salía en español («Libre»)
ingles = json.loads((RAIZ / "idiomas/en.json").read_text(encoding="utf-8"))
for p in qml:
    if p.parent.name == "galeria" or p.name.startswith("galeria"):
        continue
    for n, l in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
        if m := re.search(r"\b(?:text|texto|titulo|detalle|pista|ayuda|subtitulo|etiqueta)\s*:\s*(.+)$", l):
            for c in re.findall(r'(?:^|[?:+]|\|\|)\s*"([A-ZÁÉÍÓÚÑ¿¡][^"\\]+)"', re.sub(r'Idioma\.t\([^()"]*"[^"]*"\)', "", m[1])):
                if ingles.get(c, c) != c:
                    fallos.append(f"{p.relative_to(RAIZ)}:{n}: «{c}» se ve sin traducir (Idioma.t)")

for f in fallos:
    print("  " + f)
print(f"Estáticas del tema: {len(fallos)} fallos ({len(qml)} archivos QML, {len(tokens)} tokens).")
sys.exit(1 if fallos else 0)
