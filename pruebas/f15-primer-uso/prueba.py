# SPDX-License-Identifier: GPL-3.0-or-later
"""F15: primer uso y respaldo (09 §6, 08 §9).

1. La bienvenida: «ajustes bienvenida hecha "nombre"» guarda y se deshace.
2. Respaldo, validación: carpetas que no existen, destino dentro de lo respaldado o la casa,
   «cuando» inválido, activar sin carpetas o sin destino.
3. Con restic instalado (si no, se salta y lo dice): activar crea el repositorio, «ahora» respalda,
   «versiones» lo lista, «archivos» lo recorre y «recuperar» deja el archivo en ~/Recuperado sin
   tocar el original. La clave va en un archivo de prueba, nunca en el llavero real.
4. El atraso de 7 días avisa una sola vez al día.
5. Las piezas del shell existen: bienvenida, recorrido con sus 10 pasos y sus marcas, oferta.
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
from aunori import acciones, cuentas, preferencias, respaldo  # noqa: E402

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


# Llavero y temporizador de mentira
llaves = {}
cuentas._llave_leer = lambda k: llaves.get(k, "")
cuentas._llave_poner = lambda k, v: llaves.__setitem__(k, v)
unidades = []
respaldo._temporizador = lambda c: unidades.append(c["cuando"] if c["activo"] else "fuera")
avisos = []
respaldo._avisar = lambda t, c, urgente=False: avisos.append(t)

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

# 2 · validación
casa = T / "casa"
docs = casa / "Documentos"; docs.mkdir()
(docs / "tarea.txt").write_text("la tarea original\n")
disco = T / "disco"; disco.mkdir()
es("carpeta que no existe", not correr("respaldo.carpetas", str(casa / "nada")).ok)
es("carpetas válidas", correr("respaldo.carpetas", f"{docs},aunori").ok)
es("destino dentro de lo respaldado", not correr("respaldo.destino", str(docs)).ok)
es("destino = la casa", not correr("respaldo.destino", str(casa)).ok)
es("cuando inválido", not correr("respaldo.cuando", "a-veces").ok)
es("activar sin destino", not correr("respaldo.activar", "sí").ok)
es("destino válido", correr("respaldo.destino", str(disco)).ok)
es("cuando diario", correr("respaldo.cuando", "diario").ok)

# 3 · con restic
if shutil.which("restic"):
    respaldo.CLAVE_CMD = f"cat {T / 'clave'}"
    (T / "clave").write_text("clave-de-prueba\n")
    llaves["respaldo"] = "clave-de-prueba"
    r = correr("respaldo.activar", "sí")
    es("activar crea el repositorio: " + r.mensaje, r.ok and (disco / "aunori-respaldo" / "config").exists())
    es("temporizador diario", unidades and unidades[-1] == "diario")
    r = respaldo.ahora([])
    es("respaldo hecho: " + r.mensaje, r.ok)
    v = respaldo.versiones([])
    es("una versión", v.ok and len(v.datos["versiones"]) == 1)
    vid = v.datos["versiones"][0]["id"] if v.ok and v.datos["versiones"] else ""
    a = respaldo.archivos([vid, str(docs)])
    es("archivos de la versión", a.ok and any(x["nombre"] == "tarea.txt" for x in a.datos["entradas"]))
    (docs / "tarea.txt").write_text("cambiada\n")
    r = respaldo.recuperar([vid, str(docs / "tarea.txt")])
    rec = list((casa / "Recuperado").rglob("tarea.txt"))
    es("recuperar a ~/Recuperado", r.ok and rec and rec[0].read_text() == "la tarea original\n")
    es("el original no se toca", (docs / "tarea.txt").read_text() == "cambiada\n")
    es("apagar quita el temporizador", correr("respaldo.activar", "no").ok and unidades[-1] == "fuera")
    correr("respaldo.activar", "sí")
else:
    print("  (restic no está instalado: se saltan las pruebas del respaldo real)")
    es("activar sin restic lo dice", "restic" in correr("respaldo.activar", "sí").mensaje)

# 4 · atraso
if respaldo.conf()["activo"]:
    e = respaldo._leer_estado(); e["ultimo_ok"] = "2020-01-01T00:00:00+00:00"; e.pop("avisado", None)
    respaldo.escribir_json(respaldo._estado_ruta(), e)
    respaldo.revisar_atraso(); respaldo.revisar_atraso()
    es("atraso avisa una vez", avisos.count("Más de 7 días sin respaldo") == 1)

# 5 · shell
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
