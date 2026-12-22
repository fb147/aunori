# SPDX-License-Identifier: GPL-3.0-or-later
"""atajos.json contra la tabla de 09 §5.5–5.6 y contra las teclas registradas en Hyprland."""
import collections
import json
import re
import subprocess
import sys
from pathlib import Path

doc = (Path(__file__).resolve().parents[2] / "docs" / "09-PERSONALIZACION-Y-PRIMER-USO.md").read_text(encoding="utf-8")
tabla = doc.split("### 5.5", 1)[1].split("## 6.", 1)[0]
filas = json.load(open(sys.argv[1]))["atajos"]
fallas = []

# Cada tecla de la tabla aparece en atajos.json
def norm(t):
    return re.sub(r"\s+", " ", t.replace("`", "").replace("**(nuevo)**", "")).strip()
exportadas = " · ".join(norm(f["teclas"]) for f in filas)
for celda in re.findall(r"^\| `([^|]+?)` \|", tabla, re.M):
    partes = re.split(r"\s*·\s*", norm(celda))
    mods = partes[0].rsplit(" + ", 1)[0] + " + " if " + " in partes[0] else ""
    for t in partes:   # «Super + F1 · F2 · F3»: las siguientes llevan los modificadores de la primera
        if " + " not in t and t != "Impr Pant":
            t = mods + t
        if t not in exportadas:
            fallas.append(f"falta en atajos.json: {t}")

# Sin teclas repetidas entre las filas activas
c = collections.Counter(f["teclas"] for f in filas if f["activo"] and f["teclas"])   # los roles sin tecla no cuentan
fallas += [f"tecla repetida: {t}" for t, n in c.items() if n > 1]

# Hyprland sin choques
b = json.loads(subprocess.run(["hyprctl", "binds", "-j"], capture_output=True, text=True).stdout)
# la misma tecla al pulsar y al soltar no choca: así escucha el asistente mientras se mantiene (13 §10.2)
c = collections.Counter((x["submap"], x["modmask"], x["key"], x.get("mouse"), x.get("release")) for x in b)
fallas += [f"choque en Hyprland: {k}" for k, n in c.items() if n > 1]

for f in fallas:
    print("  " + f)
print(f"  atajos.json: {len(filas)} filas, {len(b)} teclas en Hyprland, {len(fallas)} fallas.")
sys.exit(1 if fallas else 0)
