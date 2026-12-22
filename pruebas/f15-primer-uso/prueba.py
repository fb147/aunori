# SPDX-License-Identifier: GPL-3.0-or-later
"""F15: primer uso (09 §6). El respaldo tiene su propia prueba (prueba_respaldo.py).

1. La bienvenida: «ajustes bienvenida hecha "nombre"» guarda y se deshace.
2. Las piezas del shell existen: bienvenida, recorrido con sus 10 pasos y sus marcas, oferta.
"""
import os
import shutil
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
T = Path(tempfile.mkdtemp(prefix="aunori-f15-"))
for k in ("config", "state", "cache", "run", "data", "casa"):
    (T / k).mkdir()
os.environ.update({"XDG_CONFIG_HOME": str(T / "config"), "XDG_STATE_HOME": str(T / "state"), "XDG_CACHE_HOME": str(T / "cache"),
                   "XDG_RUNTIME_DIR": str(T / "run"), "XDG_DATA_HOME": str(T / "data"), "HOME": str(T / "casa"), "AUNORI_IDIOMA": "es"})
sys.path.insert(0, str(REPO / "motor"))
from aunori import acciones, preferencias  # noqa: E402

bien = total = 0


def es(nombre, cond):
    global bien, total
    total += 1
    bien += bool(cond)
    if not cond:
        print("  falla:", nombre)


def correr(id_, *args):
    area, orden = id_.split(".")
    return acciones.ejecutar(acciones.buscar(area, orden), list(args), origen="shell", simular=False)


# 1 · bienvenida
r = correr("ajustes.bienvenida", "hecha", "Ana")
pu = preferencias.seccion("primer_uso")
es("bienvenida hecha", r.ok and pu["hecho"] is True and pu["nombre"] == "Ana" and pu["recorrido"] is True)
reg = (r.datos or {}).get("registro")
es("bienvenida se deshace", reg and acciones.deshacer(reg, origen="shell").ok and preferencias.seccion("primer_uso")["hecho"] is False)
# «No volver a mostrar»: el recorrido deja de ofrecerse al entrar, sin tocar lo demás
r = correr("ajustes.recorrido", "no")
es("recorrido no vuelve a ofrecerse", r.ok and preferencias.seccion("primer_uso")["recorrido"] is False
   and preferencias.seccion("primer_uso")["hecho"] is False and not correr("ajustes.recorrido", "quizás").ok)

# 2 · shell
sh = REPO / "shell"
es("bienvenida y recorrido existen", all((sh / "superficies/bienvenida" / f).exists() for f in ("Bienvenida.qml", "Recorrido.qml", "Oferta.qml")))
rec = (sh / "superficies/bienvenida/Recorrido.qml").read_text()
claves = [l.split('c: "')[1].split('"')[0] for l in rec.splitlines() if '{ c: "' in l]
marcas = "".join(p.read_text() for p in sh.rglob("*.qml"))
es("10 pasos", len(claves) == 10)
es("cada paso tiene su marca", all(f'clave: "{c}"' in marcas for c in claves if c))

shutil.rmtree(T, ignore_errors=True)
print(f"F15: {bien} de {total}")
sys.exit(0 if bien == total else 1)
