#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Todo lo editable de Aunori, por orden (13 §5.8): agenda, tareas, notas, misiones, sugerencias y correo; y
lo que la IA recibe de eso. En carpetas temporales, sin IA y sin abrir nada."""

import datetime as dt
import json
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from falsos_voz import A, ENV, H, REPO, T, ajustes, es, simulado, terminar  # noqa: E402

apps = T / "data/applications"
apps.mkdir(parents=True)
suyas = H / ".local/share/applications"          # los juegos se buscan en la carpeta personal
suyas.mkdir(parents=True)
(suyas / "juego.desktop").write_text("[Desktop Entry]\nType=Application\nName=Hades\nExec=steam steam://rungameid/1\nCategories=Game;\n")
(apps / "zen.desktop").write_text("[Desktop Entry]\nType=Application\nName=Zen Browser\nExec=cat %u\nMimeType=x-scheme-handler/http;x-scheme-handler/https;x-scheme-handler/mailto;\n")
for d in (apps, suyas):                         # xdg-mime mira en una y el menú en la otra
    (d / "carta.desktop").write_text("[Desktop Entry]\nType=Application\nName=Carta\nExec=cat %u\nMimeType=x-scheme-handler/mailto;\n")
(T / "config").mkdir(exist_ok=True)


def predeterminado(correo):
    (T / "config/mimeapps.list").write_text(f"[Default Applications]\nx-scheme-handler/http=zen.desktop\nx-scheme-handler/https=zen.desktop\nx-scheme-handler/mailto={correo}\n")


def aunori(*a):
    r = subprocess.run([str(REPO / "motor/bin/aunori"), *a, "--json"], capture_output=True, text=True, env=ENV, timeout=60)
    try:
        return json.loads(r.stdout)
    except ValueError:
        return {"ok": False, "mensaje": r.stdout + r.stderr, "datos": {}}


def deshacer(r):
    return aunori("accion", "deshacer", (r.get("datos") or {}).get("registro", ""))["ok"]


def datos(n):
    p = T / f"config/aunori/{n}.json"
    return json.loads(p.read_text()) if p.is_file() else {}


hoy = dt.date.today()
manana = (hoy + dt.timedelta(days=1)).isoformat()

# ── Agenda y tareas, por su nombre ───────────────────────────────────────────────────────
aunori("agenda", "agregar", "Junta con el equipo", "hoy", "10:00", "11:30")
aunori("agenda", "agregar", "Junta de vecinos", manana, "18:00")
ev = lambda n: next((e for e in datos("agenda")["eventos"] if e["titulo"].startswith(n)), {})  # noqa: E731
r = aunori("agenda", "editar", "la junta del equipo", "hora", "12:00")
es("un nombre que no coincide se dice", not r["ok"] and "No hay un evento" in r["mensaje"])
r = aunori("agenda", "editar", "junta equipo", "hora", "12:00")
es("cambiar la hora por su nombre, y dura lo mismo", r["ok"] and (ev("Junta con")["hora"], ev("Junta con")["fin"]) == ("12:00", "13:30"))
es("Deshacer la regresa", deshacer(r) and ev("Junta con")["hora"] == "10:00")
r = aunori("agenda", "editar", "junta", "fecha", "mañana")
es("si dos se parecen no adivina: las enlista", not r["ok"] and "equipo" in r["mensaje"] and "vecinos" in r["mensaje"])
r = aunori("agenda", "editar", ev("Junta de")["id"], "titulo", "Reunión", "de", "vecinos")
es("cambiar el título por su id", r["ok"] and ev("Reunión de vecinos"))
es("un evento no puede durar cero", not aunori("agenda", "editar", "junta equipo", "fin", ev("Junta con")["hora"])["ok"])
es("«-» la deja sin hora", aunori("agenda", "editar", "junta equipo", "hora", "-")["ok"] and not ev("Junta con")["hora"] and not ev("Junta con")["fin"])
r = aunori("agenda", "borrar", "reunión vecinos")
es("borrar por su nombre, con Deshacer", r["ok"] and not ev("Reunión") and deshacer(r) and ev("Reunión"))

aunori("tareas", "agregar", "Entregar el informe de álgebra", "hoy")
ta = lambda: datos("tareas")["tareas"][0]  # noqa: E731
r = aunori("tareas", "editar", "informe algebra", "fecha", manana)
es("cambiar la fecha de una tarea por su texto", r["ok"] and ta()["fecha"] == manana and deshacer(r) and ta()["fecha"] == hoy.isoformat())
es("cambiar su texto", aunori("tareas", "editar", "informe", "texto", "Entregar el ensayo")["ok"] and ta()["texto"] == "Entregar el ensayo")
es("marcarla hecha por su texto", aunori("tareas", "hecha", "ensayo")["ok"] and ta()["hecha"])
aunori("tareas", "agregar", "Ensayo de historia")
es("entre una hecha y una pendiente, la pendiente", "historia" in aunori("tareas", "editar", "ensayo", "fecha", "hoy")["mensaje"])

# ── Notas, misiones y sugerencias ────────────────────────────────────────────────────────
nota = T / "config/aunori/notas/personal.md"
aunori("notas", "agregar", "Personal", "Comprar pan")
r = aunori("notas", "agregar", "personal", "Llamar a la tía\\ny a Luis")
es("una nota va al final de la libreta", nota.read_text() == "Comprar pan\nLlamar a la tía\ny a Luis")
es("y Deshacer la quita", deshacer(r) and nota.read_text() == "Comprar pan")
r = aunori("notas", "cambiar", "personal", "")
es("vaciar la libreta, con Deshacer", r["ok"] and not nota.exists() and deshacer(r) and nota.read_text() == "Comprar pan")
es("un entorno que no existe se dice", not aunori("notas", "agregar", "marte", "x")["ok"])

juego = lambda: next(iter((datos("juegos/misiones") or {"": {"misiones": []}}).values()))  # noqa: E731
r = aunori("misiones", "agregar", "hades", "Vencer a Megera")
es("una misión nueva, con el juego dicho de cualquier forma", r["ok"] and juego()["misiones"] == [{"texto": "Vencer a Megera", "hecha": False}])
es("marcarla hecha por una parte", aunori("misiones", "hecha", "Hades", "megera")["ok"] and juego()["misiones"][0]["hecha"])
r = aunori("misiones", "borrar", "Hades", "megera")
es("borrarla, con Deshacer", r["ok"] and not juego()["misiones"] and deshacer(r) and juego()["misiones"])
es("un juego que no está se dice", "No encuentro el juego" in aunori("misiones", "agregar", "tetris", "x")["mensaje"])
aunori("misiones", "agregar", "Hades", "Juntar ambrosía")

ent = lambda i: next(e for e in datos("entornos")["entornos"] if e["id"] == i)  # noqa: E731
r = aunori("entorno", "editar", "personal", "descartar", "paisaje")
es("descartar y recuperar una sugerencia", r["ok"] and "paisaje" in ent("personal")["descartadas"]
   and aunori("entorno", "editar", "personal", "recuperar", "paisaje")["ok"] and "paisaje" not in ent("personal")["descartadas"]
   and not aunori("entorno", "editar", "personal", "recuperar", "paisaje")["ok"])

# ── Lo que la IA recibe ──────────────────────────────────────────────────────────────────
lugar = {"libre": False, "entorno": {"id": "personal", "nombre": "Personal"}, "elemento": None, "carpeta": ""}
aj = A.ajustes()
m = A.armar_mensaje("x", lugar, "sistema", aj, [], [])
ids = [ev("Junta con")["id"], ev("Reunión")["id"], datos("tareas")["tareas"][1]["id"]]
es("recibe los lugares, la agenda, las tareas, las notas, las misiones y las sugerencias, con sus ids",
   all(x in m for x in ids + ["personal «Personal»", "Comprar pan", "Hades · Juntar ambrosía", "- paisaje ·"]))
es("lo hecho no va", datos("tareas")["tareas"][0]["id"] not in m and "Megera" not in m)
es("va como información, no como órdenes", m.index("INFORMACIÓN") < m.index(ids[0]) < m.index("FIN DE LA INFORMACIÓN"))
apagado = A.armar_mensaje("x", lugar, "sistema", {**aj, "datos": {"aunori": False}}, [], [])
es("con datos.aunori apagado no va nada de eso", not any(x in apagado for x in ids + ["Comprar pan", "ambrosía"]))
modos = T / "config/aunori/personal/asistente/modos"
modos.mkdir(parents=True, exist_ok=True)
(modos / "agenda.md").write_text("<!-- acciones: agenda -->\nSolo la agenda.\n")
solo = A.armar_mensaje("x", lugar, "agenda", aj, [], [])
es("un modo con áreas limitadas solo recibe lo suyo", ids[0] in solo and ids[2] not in solo and "Comprar pan" not in solo and "ambrosía" not in solo)

# ── Hacerlo, pidiéndolo ──────────────────────────────────────────────────────────────────
base = {"buscar": None, "delegar": None}
simulado({"mueve": {"tipo": "accion", "decir": "La moví.", "acciones": [f"aunori agenda editar {ids[1]} hora 19:00"], **base},
          "correo": {"tipo": "accion", "decir": "Ahí está.", "acciones": ['aunori correo preparar "" "Renta de enero" "Hola:\n\nYa deposité."'], **base}})
r = A.atender("mueve la de vecinos a las 7", confirmar=lambda p: 1 / 0)
es("lo que se deshace lo hace sin preguntar", r["ok"] and ev("Reunión")["hora"] == "19:00")

# ── El correo ────────────────────────────────────────────────────────────────────────────
predeterminado("zen.desktop")
pide = []
r = A.atender("prepara un correo", confirmar=lambda p: pide.extend(p) or False)
es("un correo pregunta antes, lo enseña entero y se dice sin leerlo todo", len(pide) == 1 and "Ya deposité." in A.describir_pendiente(pide[0])
   and "Renta de enero" in A.pregunta(pide) and "deposité" not in A.pregunta(pide) and A.pregunta(pide).endswith("¿Lo hago?")
   and not A.irreversible(pide[0]) and r["confirmacion"] is False)
r = A.atender("prepara un correo", confirmar=lambda p: True)
es("con permiso, lo prepara", r["ok"] and r["pasos"][0]["hecho"]["ok"])
sys.path.insert(0, str(REPO / "motor"))
from aunori import correo as C  # noqa: E402


# armadas aquí: en el repositorio no hay direcciones escritas (portabilidad.sh)
ANA, LUIS = ("@".join((n, "ejemplo.com")) for n in ("ana", "luis"))


def url(*a, **aj_):
    ajustes(**aj_)
    v = C._validar(list(a))
    return v["url"], v["app"]["id"]


u, app = url(ANA, "Año nuevo", "Hola & adiós\\n¿Vienes?")
es("si el correo es de un navegador, Gmail con todo escrito", app == "zen.desktop" and u.startswith("https://mail.google.com/")
   and f"to={ANA}" in u and "su=A%C3%B1o%20nuevo" in u and "Hola%20%26%20adi%C3%B3s%0D%0A%C2%BFVienes%3F" in u)
u, app = url("", "x", "y", correo="outlook")
es("Outlook, si se eligió", "outlook.live.com" in u and "to=&" in u)
u, app = url("", "x", "y", correo="https://correo.ejemplo.com/nuevo?a={para}&s={asunto}&t={texto}")
es("o una dirección propia", u == "https://correo.ejemplo.com/nuevo?a=&s=x&t=y")
predeterminado("carta.desktop")
u, app = url(f"{ANA},{LUIS}", "x", "y")
es("con una app de correo, esa", app == "carta.desktop" and u == f"mailto:{ANA},{LUIS}?subject=x&body=y")
es("una dirección inventada a medias no pasa", not aunori("correo", "preparar", "el casero", "x", "y", "--simular")["ok"])
es("uno demasiado largo se dice", "muy largo" in aunori("correo", "preparar", "", "x", "y" * 9000, "--simular")["mensaje"])
es("los ajustes del correo se comprueban", aunori("asistente", "correo", "gmail")["ok"] and not aunori("asistente", "correo", "http://x.com")["ok"])
terminar("lo editable")
