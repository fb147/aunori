# SPDX-License-Identifier: GPL-3.0-or-later
"""F8: áreas agenda, tareas, pantalla, sesión y captura del motor, en carpetas XDG temporales.

Agenda y tareas: agregar, marcar, borrar y Deshacer. Pantalla: el modo valida sin una segunda
pantalla. Sesión: apagar con --simular no apaga. Captura: el
catálogo tiene sus lecturas. Nada toca la sesión real (sin Hyprland en el entorno).
"""
import json
import os
import subprocess
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
T = Path(tempfile.mkdtemp(prefix="aunori-f8-"))
ENV = {**os.environ, "AUNORI_IDIOMA": "es", "XDG_CONFIG_HOME": str(T / "config"), "XDG_CACHE_HOME": str(T / "cache"),
       "XDG_STATE_HOME": str(T / "state"), "XDG_DATA_HOME": str(T / "data"),
       "XDG_RUNTIME_DIR": str(T / "run"), "AUNORI_SIN_SISTEMA": "1"}
ENV.pop("HYPRLAND_INSTANCE_SIGNATURE", None)
(T / "run").mkdir()
bien = total = 0


def aunori(*a):
    r = subprocess.run([str(REPO / "motor/bin/aunori"), *a, "--json"], env=ENV, capture_output=True, text=True)
    try:
        return json.loads(r.stdout)
    except ValueError:
        return {"ok": False, "mensaje": (r.stdout + r.stderr).strip()}


def es(nombre, cond):
    global bien, total
    total += 1
    bien += bool(cond)
    if not cond:
        print("  falla:", nombre)


def datos(n):
    p = T / "config/aunori" / f"{n}.json"
    return json.loads(p.read_text()) if p.exists() else {}


# Agenda
r = aunori("agenda", "agregar", "Examen", "2027-01-15", "09:00", "11:00")
es("agenda agregar", r.get("ok") and len(datos("agenda")["eventos"]) == 1)
es("agenda hora mala", not aunori("agenda", "agregar", "X", "hoy", "25:00").get("ok"))
es("agenda sin duración", not aunori("agenda", "agregar", "X", "hoy", "10:00", "10:00").get("ok"))
ev = datos("agenda")["eventos"][0]["id"]
es("agenda borrar", aunori("agenda", "borrar", ev).get("ok") and not datos("agenda")["eventos"])
es("agenda deshacer", aunori("accion", "deshacer").get("ok") and len(datos("agenda")["eventos"]) == 1)
d = aunori("agenda", "dia", "2027-01-15")
es("agenda día", d.get("ok") and "Examen" in d.get("mensaje", ""))

# Tareas
es("tareas agregar", aunori("tareas", "agregar", "Leer cap. 3", "mañana").get("ok"))
t = datos("tareas")["tareas"][0]
es("tareas hecha", aunori("tareas", "hecha", t["id"]).get("ok") and datos("tareas")["tareas"][0]["hecha"])
es("tareas deshacer", aunori("accion", "deshacer").get("ok") and not datos("tareas")["tareas"][0]["hecha"])
es("tareas sin texto", not aunori("tareas", "agregar", "  ").get("ok"))
es("tareas borrar", aunori("tareas", "borrar", t["id"]).get("ok") and not datos("tareas")["tareas"])

# Catálogo: lo que llaman los atajos y el shell existe
cat = subprocess.run([str(REPO / "motor/bin/aunori"), "accion", "catalogo", "--json"], env=ENV, capture_output=True, text=True).stdout
for x in ("pan.modo", "pan.brillo", "ses.apagar", "ses.hibernar", "age.agregar", "tar.hecha", "not.nomolestar"):
    es(f"catálogo {x}", x in cat)

# Sesión: con --simular, apagar solo dice qué haría
r = aunori("sesion", "apagar", "--simular")
es("apagar simulado", r.get("ok") and (r.get("datos") or {}).get("simulado") is True)

# Pantalla: un modo desconocido se rechaza con un mensaje claro
r = aunori("pantalla", "modo", "lado-a-lado", "--simular")
es("modo desconocido", not r.get("ok") and "modo" in r.get("mensaje", "").lower())

print(f"Motor F8: {bien} de {total} bien.")
raise SystemExit(0 if bien == total else 1)
