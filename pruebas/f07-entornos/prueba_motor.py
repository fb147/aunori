# SPDX-License-Identifier: GPL-3.0-or-later
"""F7: áreas entorno, elemento y grupo del motor (06 §6.3, 07), en carpetas XDG temporales.

Crear, editar, pausar, archivar y borrar entornos y elementos, cada paso con Deshacer; los
límites (el único entorno activo, nombres repetidos) y que Hyprland reciba el mapa en datos.lua.
"""
import json
from urllib.parse import quote
import os
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
T = Path(tempfile.mkdtemp(prefix="aunori-f7-"))
ENV = {**os.environ, "AUNORI_IDIOMA": "es", "HOME": str(T / "home"), "XDG_CONFIG_HOME": str(T / "config"), "XDG_CACHE_HOME": str(T / "cache"),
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
        return {"ok": False, "mensaje": r.stderr.strip()}


def es(nombre, cond):
    global bien, total
    total += 1
    bien += bool(cond)
    if not cond:
        print("  falla:", nombre)


def datos(n):
    return json.loads((T / "config/aunori" / f"{n}.json").read_text())


def el(i):
    return next(x for x in datos("elementos")["elementos"] if x["id"] == i)


r = aunori("entorno", "listar")
es("de fábrica solo «Personal»", r["ok"] and "Personal" in r["mensaje"] and "Escuela" not in r["mensaje"])

es("crear Escuela", aunori("entorno", "crear", "escuela")["ok"])
e = next(x for x in datos("entornos")["entornos"] if x["id"] == "escuela")
es("Escuela es el entorno 2, con su plantilla", e["numero"] == 2 and e["muelle"] == ["archivos", "navegador", "terminal"] and e["icono"] == "libro")
ini = [x["nombre"] for x in datos("elementos")["elementos"]]
es("nace con Matemáticas, Lenguas e Historia", ini == ["Matemáticas", "Lenguas", "Historia"])
es("cada una en ~/Escuela/<materia> con Calificaciones y Exámenes",
   (T / "home/Escuela/Matemáticas/Calificaciones").is_dir() and (T / "home/Escuela/Historia/Exámenes").is_dir())
lug = (T / "data/user-places.xbel").read_text() if (T / "data/user-places.xbel").exists() else ""
es("~/Escuela aparece en Lugares de Dolphin una sola vez",
   lug.count("<ID>aunori-escuela</ID>") == 1 and quote(str(T / "home" / "Escuela")) + '"' in lug)
es("sembrar no duplica si ya tiene", aunori("entorno", "sembrar", "escuela")["ok"] and len(datos("elementos")["elementos"]) == 3)
es("nombre repetido se rechaza", not aunori("entorno", "crear", "trabajo", "Escuela")["ok"])
es("plantilla inexistente se rechaza", not aunori("entorno", "crear", "nada")["ok"])

carpeta = T / "docs" / "Álgebra"
r = aunori("elemento", "agregar", "escuela", "Álgebra", "", "", str(carpeta))
es("agregar Álgebra", r["ok"])
x = el("algebra")
es("sigla sin tilde y primer color libre", x["sigla"] == "ALG" and x["posicion"] == 4 and x["color"] == "Arcilla")
es("su carpeta con las subcarpetas de Escuela y su «CONTEXTO Álgebra.md» (13 §8)",
   (carpeta / "Apuntes").is_dir() and (carpeta / "Exámenes").is_dir() and (carpeta / "CONTEXTO Álgebra.md").exists())
aunori("elemento", "agregar", "escuela", "Física", "", "", str(T / "docs/Física"))
y = el("fisica")
es("el siguiente toma la posición 5 y otro color", y["posicion"] == 5 and y["color"] != x["color"])
es("calificar", aunori("elemento", "calificar", "matematicas", "Parcial 1", "8.5")["ok"]
   and aunori("elemento", "calificar", "matematicas", "Parcial 2", "9,5")["ok"]
   and [c["valor"] for c in el("matematicas")["calificaciones"]] == [8.5, 9.5])
es("calificación que no es número se explica", not aunori("elemento", "calificar", "matematicas", "X", "diez")["ok"])
cid = el("matematicas")["calificaciones"][0]["id"]
es("descalificar", aunori("elemento", "descalificar", "matematicas", cid)["ok"] and len(el("matematicas")["calificaciones"]) == 1)

es("horario", aunori("elemento", "horario", "algebra", "lun 08:00-09:30, mié 08:00-09:30")["ok"]
   and len(el("algebra")["horario"]) == 2)
es("horario mal escrito se explica", not aunori("elemento", "horario", "algebra", "lunes ocho")["ok"])
es("arranque", aunori("elemento", "arranque", "algebra", "dolphin {carpeta}; okular")["ok"]
   and el("algebra")["arranque"] == ["dolphin {carpeta}", "okular"])

H = T / "home"
es("editar el nombre del entorno", aunori("entorno", "editar", "escuela", "nombre", "Prepa")["ok"])
es("su carpeta y las de sus materias van con él",
   (H / "Prepa/Matemáticas/Exámenes").is_dir() and not (H / "Escuela").exists()
   and el("matematicas")["carpeta"] == str(H / "Prepa/Matemáticas"))
es("deshacer devuelve «Escuela»", aunori("accion", "deshacer")["ok"]
   and any(e["nombre"] == "Escuela" for e in datos("entornos")["entornos"]))
es("y su carpeta vuelve", (H / "Escuela/Matemáticas").is_dir() and not (H / "Prepa").exists()
   and el("matematicas")["carpeta"] == str(H / "Escuela/Matemáticas"))
(H / "Choca").mkdir()
es("renombrar hacia una carpeta que ya existe se rechaza, sin mezclar", not aunori("entorno", "editar", "escuela", "nombre", "Choca")["ok"]
   and (H / "Escuela/Matemáticas").is_dir() and not any((H / "Choca").iterdir()))
(H / "Choca").rmdir()
es("renombrar una materia renombra su carpeta y su biografía", aunori("elemento", "editar", "matematicas", "nombre", "Mate")["ok"]
   and (H / "Escuela/Mate").is_dir() and not (H / "Escuela/Matemáticas").exists()
   and (H / "Escuela/Mate/CONTEXTO Mate.md").is_file() and not (H / "Escuela/Mate/CONTEXTO Matemáticas.md").exists())
es("deshacer devuelve las dos", aunori("accion", "deshacer")["ok"] and (H / "Escuela/Matemáticas").is_dir()
   and not (H / "Escuela/Mate").exists() and (H / "Escuela/Matemáticas/CONTEXTO Matemáticas.md").is_file())
es("muelle +app y -app", aunori("entorno", "editar", "escuela", "muelle", "+spotify")["ok"]
   and "spotify" in datos("entornos")["entornos"][1]["muelle"])

es("pausar Escuela", aunori("entorno", "pausar", "escuela")["ok"] and datos("entornos")["entornos"][1]["estado"] == "pausado")
es("no se puede pausar el único activo", not aunori("entorno", "pausar", "personal")["ok"])
es("reactivar", aunori("entorno", "desarchivar", "escuela")["ok"])

es("quitar Física", aunori("elemento", "quitar", "fisica")["ok"] and len(datos("elementos")["elementos"]) == 4)
es("su carpeta sigue (no se marcó)", (T / "docs/Física").is_dir())
es("deshacer la devuelve", aunori("accion", "deshacer")["ok"] and len(datos("elementos")["elementos"]) == 5)

es("borrar Escuela", aunori("entorno", "borrar", "escuela")["ok"])
es("se van el entorno y sus elementos", len(datos("entornos")["entornos"]) == 1 and datos("elementos")["elementos"] == [])
es("las carpetas siguen", carpeta.is_dir())
es("deshacer devuelve todo", aunori("accion", "deshacer")["ok"]
   and len(datos("entornos")["entornos"]) == 2 and len(datos("elementos")["elementos"]) == 5)

# «¿Qué haremos hoy?» (05 §19): lo que abre un elemento al empezar el día en él
def empezar(x, plantilla):
    r = subprocess.run(["python3", "-I", "-c", "import sys, json; sys.path.insert(0, sys.argv[1]); from aunori.entornos import arranque_al_empezar as a; "
                        "print(json.dumps(a(json.loads(sys.argv[2]), sys.argv[3])))", str(REPO / "motor"), json.dumps(x), plantilla],
                       env=ENV, capture_output=True, text=True)
    return json.loads(r.stdout) if r.returncode == 0 else r.stderr


(T / "cache/aunori").mkdir(parents=True, exist_ok=True)
(T / "cache/aunori/atajos.json").write_text(json.dumps({"atajos": [
    {"id": "rol-archivos", "app": "dolphin", "activo": True}, {"id": "rol-navegador", "app": "zen-browser", "activo": True}]}))
es("al empezar: su carpeta (Dolphin en ventana nueva) y el navegador",
   empezar({"carpeta": "/x/Mate", "arranque": [], "apps": []}, "escuela") == ["dolphin --new-window {carpeta}", "zen-browser"])
es("al empezar: su arranque manda", empezar({"carpeta": "/x", "arranque": ["obsidian"], "apps": ["code"]}, "trabajo") == ["obsidian"])
es("al empezar: si no, sus apps", empezar({"carpeta": "/x", "arranque": [], "apps": ["code", "kitty"]}, "trabajo") == ["code", "kitty"])
es("al empezar en Juegos: nada (la tienda abre su lanzador)", empezar({"carpeta": "/x", "arranque": [], "apps": []}, "juegos") == [])
(T / "cache/aunori/atajos.json").write_text(json.dumps({"atajos": [
    {"id": "rol-archivos", "app": "nautilus", "activo": True}, {"id": "rol-navegador", "app": "", "activo": False}]}))
es("al empezar: otro administrador de archivos y sin navegador", empezar({"carpeta": "/x", "arranque": [], "apps": []}, "personal") == ["nautilus {carpeta}"])

lua = (T / "cache/aunori/hypr/datos.lua").read_text()
es("Hyprland recibe el mapa (siglas y entornos)", 'sigla = "ALG"' in lua and 'nombre = "Escuela"' in lua)
es("el catálogo lista las 23 acciones (07; ordenar y widget desde F10; sembrar y calificaciones; empezar)",
   sum(1 for a in aunori("accion", "catalogo")["datos"]["acciones"] if a["id"].split(".")[0] in ("entorno", "elemento", "grupo")) == 23)

# ── La biografía de antes: CONTEXTO.md → «CONTEXTO <nombre>.md» (13 §8.1) ──
def migrar():
    r = subprocess.run([sys.executable, "-IB", "-c", "import sys; sys.path.insert(0, sys.argv[1]); "
                        "from aunori import entornos; print(entornos.migrar_contextos())", str(REPO / "motor")],
                       env=ENV, capture_output=True, text=True)
    return int(r.stdout.strip() or -1)


fis = T / "docs/Física"
(fis / "CONTEXTO Física.md").rename(fis / "CONTEXTO.md")
(fis / "CONTEXTO.md").write_text("# Física\n\nNotas de antes.\n", encoding="utf-8")
es("un CONTEXTO.md de antes se migra al arrancar la sesión, con su contenido", migrar() >= 1
   and (fis / "CONTEXTO Física.md").read_text(encoding="utf-8").endswith("Notas de antes.\n") and not (fis / "CONTEXTO.md").exists())
es("migrar otra vez no hace nada", migrar() == 0 and (fis / "CONTEXTO Física.md").is_file())
(fis / "CONTEXTO.md").write_text("otra", encoding="utf-8")
es("si ya están los dos, no toca ninguno", migrar() == 0 and (fis / "CONTEXTO.md").read_text(encoding="utf-8") == "otra"
   and (fis / "CONTEXTO Física.md").is_file())
(fis / "CONTEXTO.md").unlink()
(fis / "CONTEXTOS viejos.md").write_text("no es la biografía", encoding="utf-8")
(fis / "CONTEXTO Física.md").rename(fis / "CONTEXTO Fisica vieja.md")
r = subprocess.run([sys.executable, "-IB", "-c", "import sys; from pathlib import Path; sys.path.insert(0, sys.argv[1]); "
                    "from aunori import entornos; print(entornos.ruta_contexto(Path(sys.argv[2]), 'Física').name)",
                    str(REPO / "motor"), str(fis)], env=ENV, capture_output=True, text=True)
es("un lugar renombrado fuera de Aunori recupera su biografía; un archivo parecido no se toca",
   migrar() == 0 and r.stdout.strip() == "CONTEXTO Física.md" and (fis / "CONTEXTO Física.md").is_file()
   and not (fis / "CONTEXTO Fisica vieja.md").exists() and (fis / "CONTEXTOS viejos.md").is_file())

# ── Un nombre repetido en dos entornos, y lo que se guarda al ligar un pendiente o un evento ──
numeros = {e["id"]: e["numero"] for e in datos("entornos")["entornos"]}
aunori("entorno", "crear", "trabajo", "Obra")
aunori("elemento", "agregar", "obra", "Física")
numeros = {e["id"]: e["numero"] for e in datos("entornos")["entornos"]}


def cual(quien, donde):
    r = subprocess.run([sys.executable, "-IB", "-c", "import sys; sys.path.insert(0, sys.argv[1]); from aunori import entornos as e; "
                        "e.lugar = lambda: {'entorno': int(sys.argv[3])}; print(e.elemento(e.foto(), sys.argv[2])['id'])",
                        str(REPO / "motor"), quien, str(numeros[donde])], env=ENV, capture_output=True, text=True)
    return r.stdout.strip()


es("con un nombre repetido, gana el del entorno donde estás; con su id, siempre ese",
   (cual("Física", "escuela"), cual("Física", "obra"), cual("fisica", "obra"), cual("fisica-2", "escuela")) == ("fisica", "fisica-2", "fisica", "fisica-2"))
aunori("tareas", "agregar", "leer", "-", "Física")
aunori("agenda", "agregar", "parcial", "mañana", "10:00", "11:00", "Física")
es("un pendiente y un evento quedan ligados por el id, no por el nombre",
   datos("tareas")["tareas"][-1].get("elemento") == "fisica" and datos("agenda")["eventos"][-1].get("elemento") == "fisica")
es("si el elemento no existe, lo dice y no guarda nada", not aunori("tareas", "agregar", "x", "-", "Nadie")["ok"] and len(datos("tareas")["tareas"]) == 1)

# ── La palabra propia para los elementos (06 §2): «Pacientes» en vez de «Proyectos» ──
def palabras(i):
    return next(x for x in datos("entornos")["entornos"] if x["id"] == i).get("palabras")


es("un entorno para la prueba", aunori("entorno", "crear", "trabajo", "Consulta")["ok"])
r = aunori("entorno", "editar", "consulta", "elementos", "pacientes")
es("«pacientes»: el singular lo propone Aunori", r["ok"] and palabras("consulta") == {"varios": "Pacientes", "uno": "paciente"})
es("con su singular dicho", aunori("entorno", "editar", "consulta", "elementos", "Casos clínicos", "caso clínico")["ok"]
   and palabras("consulta") == {"varios": "Casos clínicos", "uno": "caso clínico"})
es("Deshacer vuelve a la palabra anterior", aunori("accion", "deshacer")["ok"] and palabras("consulta")["uno"] == "paciente")
es("una sigla se queda como es", aunori("entorno", "editar", "consulta", "elementos", "RFC", "RFC")["ok"] and palabras("consulta")["uno"] == "RFC")
r = aunori("entorno", "editar", "consulta", "elementos", "x" * 25)
es("muy larga: no, y lo dice", not r["ok"] and "24" in r["mensaje"] and palabras("consulta")["uno"] == "RFC")
es("«normal»: vuelve la de la plantilla", aunori("entorno", "editar", "consulta", "elementos", "normal")["ok"] and palabras("consulta") is None)
aunori("entorno", "crear", "juegos", "Partidas")
es("en Juegos no: son tiendas", not aunori("entorno", "editar", "partidas", "elementos", "Consolas")["ok"])

# ── Deshacer no deja elementos sueltos, sin entorno donde verlos (07 §5) ──
def hay(nombre):
    return any(e["nombre"] == nombre for e in datos("entornos")["entornos"])


creado = aunori("entorno", "crear", "vacia", "Obras")["datos"]["registro"]
agregado = aunori("elemento", "agregar", "obras", "Casa", "", "", str(T / "docs/Casa"))["datos"]["registro"]
r = aunori("accion", "deshacer", creado)
es("deshacer un entorno que ya tiene elementos: lo dice y no toca nada", not r["ok"] and "primero" in r["mensaje"] and hay("Obras") and el("casa"))
es("en orden, sí", aunori("accion", "deshacer", agregado)["ok"] and aunori("accion", "deshacer", creado)["ok"] and not hay("Obras"))
quitado = aunori("elemento", "quitar", "fisica")["datos"]["registro"]
borrado = aunori("entorno", "borrar", "escuela")["datos"]["registro"]
es("un elemento no vuelve si su entorno ya no está", not aunori("accion", "deshacer", quitado)["ok"] and not hay("Escuela"))
es("y en orden vuelven los dos", aunori("accion", "deshacer", borrado)["ok"] and aunori("accion", "deshacer", quitado)["ok"] and hay("Escuela") and el("fisica"))

print(f"Motor de entornos: {bien} de {total}.")
raise SystemExit(0 if bien == total else 1)
