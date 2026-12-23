# SPDX-License-Identifier: GPL-3.0-or-later
"""F10: atajos, widgets de Inicio, orden de la barra lateral, muelle, mosaicos y botones, en XDG temporales.

Cada cambio se aplica, se verifica y se deshace. Nada toca la sesión real.
"""
import json
import os
import subprocess
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
T = Path(tempfile.mkdtemp(prefix="aunori-f10-"))
ENV = {**os.environ, "HOME": str(T / "home"), "XDG_CONFIG_HOME": str(T / "config"), "XDG_CACHE_HOME": str(T / "cache"),
       "XDG_STATE_HOME": str(T / "state"), "XDG_DATA_HOME": str(T / "data"),
       "XDG_RUNTIME_DIR": str(T / "run"), "AUNORI_SIN_SISTEMA": "1"}
ENV.pop("HYPRLAND_INSTANCE_SIGNATURE", None)
(T / "run").mkdir()
(T / "home").mkdir()   # las carpetas de los entornos van a la raíz de HOME: nunca a la real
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


# Un entorno y dos elementos
es("entorno creado", aunori("entorno", "crear", "escuela", "Escuela")["ok"])
for n in ("Álgebra", "Física"):
    es(f"{n} agregado", aunori("elemento", "agregar", "escuela", n)["ok"])
ent = lambda: next(e for e in datos("entornos")["entornos"] if e["nombre"] == "Escuela")
base = list(ent()["inicio"])

# Widgets
es("agregar clima", aunori("entorno", "widget", "escuela", "agregar", "clima")["ok"] and "clima" in ent()["inicio"])
es("no se repite", not aunori("entorno", "widget", "escuela", "agregar", "clima")["ok"])
es("widget desconocido", not aunori("entorno", "widget", "escuela", "agregar", "reloj")["ok"])
es("tamaño grande", aunori("entorno", "widget", "escuela", "tamaño", "clima", "g")["ok"] and "clima:g" in ent()["inicio"])
es("mover antes", aunori("entorno", "widget", "escuela", "mover", "clima", "antes")["ok"] and ent()["inicio"][-2] == "clima:g")
es("quitar", aunori("entorno", "widget", "escuela", "quitar", "clima")["ok"] and not any(x.startswith("clima") for x in ent()["inicio"]))
for _ in range(4):
    aunori("accion", "deshacer")
es("Deshacer deja Inicio como estaba", ent()["inicio"] == base)

# Orden de la barra lateral (sin tocar «posicion»)
ids = [x["id"] for x in datos("elementos")["elementos"] if x["entorno"] == ent()["id"]]
es("ordenar al revés", aunori("elemento", "ordenar", "escuela", ",".join(reversed(ids)))["ok"])
els = {x["id"]: x for x in datos("elementos")["elementos"]}
es("orden nuevo, posiciones iguales", els[ids[-1]]["orden"] == 1 and els[ids[0]]["posicion"] == 1)
es("lista incompleta rechazada", not aunori("elemento", "ordenar", "escuela", ids[0])["ok"])

# Muelle
es("fijar app", aunori("entorno", "editar", "escuela", "muelle", "+kitty")["ok"] and "kitty" in ent()["muelle"])
es("quitar app", aunori("entorno", "editar", "escuela", "muelle", "-kitty")["ok"] and "kitty" not in ent()["muelle"])

# Atajos: con una lista exportada falsa (la de Hyprland no existe aquí)
(T / "cache/aunori").mkdir(parents=True, exist_ok=True)
(T / "cache/aunori/atajos.json").write_text(json.dumps({"atajos": [
    {"id": "terminal", "origen": "sistema", "nombre": "Terminal", "teclas": "Super + Return", "activo": True},
    {"id": "rol-notas", "origen": "propuesto", "nombre": "Rol Notas", "teclas": "Super + O", "activo": True}]}))
es("tecla libre", aunori("atajos", "choca", "super+ctrl+f12").get("datos", {}).get("libre") is True)
es("choque con sistema", aunori("atajos", "choca", "SUPER + Return").get("datos", {}).get("sistema") is True)
es("sin modificador, inválida", aunori("atajos", "choca", "m").get("datos", {}).get("valida") is False)
es("reservada", not aunori("atajos", "agregar", "web", "https://a.org", "SUPER + L", "x")["ok"])
es("lo que no es una página", not aunori("atajos", "agregar", "web", "dos palabras", "SUPER + CTRL + P", "x")["ok"])
es("un atajo que no es número no da un error crudo", "invalid literal" not in aunori("atajos", "quitar", "propio-x")["mensaje"])
es("choque sin reemplazar", not aunori("atajos", "agregar", "accion", "calendario", "SUPER + O", "Cal")["ok"])
r = aunori("atajos", "agregar", "accion", "calendario", "SUPER + O", "Calendario", "reemplazar")
at = json.loads((T / "config/aunori/personal/atajos.json").read_text())
es("reemplazar: propio guardado y rol sin tecla", r["ok"] and at["propios"][0]["tecla"] == "SUPER + O"
   and at["roles"]["notas"]["activo"] is False)
lua = (T / "config/aunori/personal/atajos.lua").read_text()
es("atajos.lua es una tabla sin código", lua.splitlines()[1].startswith("return {") and "function" not in lua)
es("restaurar", aunori("atajos", "restaurar")["ok"] and json.loads((T / "config/aunori/personal/atajos.json").read_text())["propios"] == [])

# Mosaicos y botones
es("mosaicos", aunori("apariencia", "mosaicos", "wifi,vpn")["ok"] and datos("ajustes")["apariencia"]["mosaicos"] == ["wifi", "vpn"])
es("mosaico desconocido", not aunori("apariencia", "mosaicos", "wifi,radio")["ok"])
es("mosaicos de fábrica", aunori("apariencia", "mosaicos", "fabrica")["ok"] and datos("ajustes")["apariencia"]["mosaicos"] == ["wifi", "bt", "nm", "luz"])
es("botón de apagado oculto", aunori("apariencia", "boton", "apagado", "no")["ok"]
   and datos("ajustes")["apariencia"]["botones"] == {"atajos": True, "apagado": False})

print(f"F10 motor: {bien} de {total} bien.")
raise SystemExit(0 if bien == total else 1)
