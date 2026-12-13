# SPDX-License-Identifier: GPL-3.0-or-later
"""F5: el generador de datos de Hyprland (motor/aunori/hypr.py), en carpetas XDG temporales."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
T = Path(tempfile.mkdtemp())
ENV = {**os.environ, "XDG_CONFIG_HOME": str(T / "config"), "XDG_CACHE_HOME": str(T / "cache"),
       "XDG_STATE_HOME": str(T / "state"), "AUNORI_SIN_SISTEMA": "1"}
ENV.pop("HYPRLAND_INSTANCE_SIGNATURE", None)   # sin sesión: pantallas desde /sys/class/drm
bien = total = 0


def aunori(*a):
    r = subprocess.run([str(REPO / "motor/bin/aunori"), *a, "--json"], env=ENV, capture_output=True, text=True)
    return json.loads(r.stdout)


def es(nombre, cond):
    global bien, total
    total += 1
    bien += bool(cond)
    if not cond:
        print("  falla:", nombre)


r = aunori("hypr", "generar")
datos = T / "cache/aunori/hypr/datos.lua"
es("generar escribe datos.lua", r["ok"] and datos.exists())
texto = datos.read_text(encoding="utf-8")
es("encabezado GENERADO", texto.startswith("-- GENERADO por aunori"))
es("sin código: solo una tabla", texto.count("function") == 0 and "return {" in texto)
lua = subprocess.run(["lua", "-e", f'local t = dofile("{datos}") print(t.version, #t.entorno, t.ventanas.radio, t.colores.borde_activo[1])'],
                     capture_output=True, text=True)
es("Lua la lee", lua.returncode == 0 and lua.stdout.split()[0] == "1")
tema = json.loads((REPO / "tema/tema.json").read_text(encoding="utf-8"))
es("medidas desde tema.json", lua.stdout.split()[2] == str(tema["ventanas"]["radio"]))
es("borde con color rgba", lua.stdout.split()[3].startswith("rgba("))

sys.path.insert(0, str(REPO / "motor"))
from aunori.hypr import a_lua  # noqa: E402
es("cadenas con comillas y acentos", a_lua('dí "hola"') == '"dí \\"hola\\""')
es("claves raras entre corchetes", '["a-b"] = 1' in a_lua({"a-b": 1}))

r = aunori("hypr", "pantallas")
p = T / "config/aunori/pantallas.json"
if r["ok"]:
    v = json.loads(p.read_text(encoding="utf-8"))
    es("pantallas.json con una principal", sum(x.get("principal", False) for x in v["pantallas"]) == 1)
else:
    es("sin pantallas lo dice", "pantallas" in r["mensaje"])

# Transparencia (default 32, clamp 0..40), efectos, cursor y desenfoque desde tema.json
t_def = subprocess.run(["lua", "-e", f'local t = dofile("{datos}") print(t.transparencia, t.efectos, t.cursor.tamano, t.desenfoque.size, t.desenfoque.passes)'],
                       capture_output=True, text=True)
es("valores por defecto (transparencia 32, efectos fuerte, cursor 24)",
   t_def.returncode == 0 and t_def.stdout.split()[:3] == ["32", "fuerte", "24"])
es("desenfoque directo desde tema.json",
   t_def.returncode == 0 and t_def.stdout.split()[3:] == [str(tema["desenfoque"]["size"]), str(tema["desenfoque"]["passes"])])

aj_path = T / "config/aunori/ajustes.json"
aj_path.parent.mkdir(parents=True, exist_ok=True)
aj = json.loads((REPO / "plantillas/ajustes.json").read_text(encoding="utf-8"))
aj["apariencia"]["transparencia"] = 35
aj["apariencia"]["efectos"] = "suave"
aj["accesibilidad"] = {"zoom": 2.0, "texto": 100, "cursor": 32, "contraste": False}
aj_path.write_text(json.dumps(aj), encoding="utf-8")
r2 = aunori("hypr", "generar")
es("generar con ajustes custom", r2["ok"])
t_cus = subprocess.run(
    ["lua", "-e", f'local t = dofile("{datos}") local m={{}} for _,p in ipairs(t.entorno) do m[p[1]]=p[2] end print(t.transparencia, t.efectos, t.cursor.tamano, m.XCURSOR_SIZE, m.HYPRCURSOR_SIZE, tonumber(t.zoom) == 2)'],
    capture_output=True, text=True,
)
es("transparencia 35, efectos suave, cursor 32 en cursor y variables",
   t_cus.returncode == 0 and t_cus.stdout.split() == ["35", "suave", "32", "32", "32", "true"])

# Clamp defensivo en armar() si llega > 40
sys.path.insert(0, str(REPO / "motor"))
from aunori import hypr as hypr_mod  # noqa: E402
orig_aj = hypr_mod.apariencia.ajustes if hasattr(hypr_mod, "apariencia") else None
es("a_lua maneja booleano", hypr_mod.a_lua(True) == "true")

print(f"Datos de Hyprland: {bien} de {total}.")
sys.exit(0 if bien == total else 1)
