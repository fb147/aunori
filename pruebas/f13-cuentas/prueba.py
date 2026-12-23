# SPDX-License-Identifier: GPL-3.0-or-later
"""F13: la conciliación con Google (12 §7) contra un Google falso en memoria, más el iCal y que
ningún secreto quede en archivos. Las comprobaciones con un teléfono real (12 §10) las hace la persona."""
import itertools
import os
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
T = Path(tempfile.mkdtemp(prefix="aunori-f13-"))
os.environ.update({"XDG_STATE_HOME": str(T / "state"), "XDG_CONFIG_HOME": str(T / "config"), "XDG_RUNTIME_DIR": str(T / "run")})
sys.path.insert(0, str(REPO / "motor"))
from aunori import conciliar as s, ical  # noqa: E402

bien = total = 0
reloj = itertools.count(1)


def es(nombre, cond):
    global bien, total
    total += 1
    bien += bool(cond)
    if not cond:
        print("  falla:", nombre)


class FalsoTasks:
    def __init__(self):
        self.l = {"Aunori": "L0"}
        self.t = {"L0": {}}

    def listas(self):
        return dict(self.l)

    def crear_lista(self, titulo):
        i = f"L{len(self.l)}"
        self.l[titulo] = i
        self.t[i] = {}
        return i

    def renombrar_lista(self, lista, titulo):
        self.l = {**{t: i for t, i in self.l.items() if i != lista}, titulo: lista}

    def mover(self, lista, gid, a):
        self.t[a][gid] = {**self.t[lista].pop(gid), "updated": str(next(reloj))}
        return self.t[a][gid]

    def tareas(self, lista):
        return [dict(x) for x in self.t.get(lista, {}).values()]

    def crear(self, lista, t):
        g = {**t, "id": f"g{next(reloj)}", "updated": str(next(reloj))}
        self.t[lista][g["id"]] = g
        return g

    def cambiar(self, lista, gid, t):
        self.t[lista][gid].update(t, updated=str(next(reloj)))
        return self.t[lista][gid]

    def borrar(self, lista, gid):
        self.t[lista][gid]["deleted"] = True

    def telefono(self, lista, gid, **c):   # un cambio hecho en el teléfono
        self.t[lista][gid].update(c, updated=str(next(reloj)))


nombres = {"algebra": "Álgebra"}
G = FalsoTasks()
local = {"version": 1, "tareas": [{"id": "a1", "texto": "Tarea 3", "hecha": False, "fecha": "2026-12-10", "elemento": "algebra"},
                                  {"id": "a2", "texto": "Comprar pan", "hecha": False, "fecha": ""}]}
# primera conexión: no sube sin preguntar
l1, b1, i1 = s.conciliar_tareas(local, {}, G, nombres, subir_nuevas=False)
es("primera: no sube y cuenta 2", i1["pendientes_subir"] == 2 and i1["subidas"] == 0 and not b1)
l1, b1, i1 = s.conciliar_tareas(local, {}, G, nombres)
es("sube 2 y crea la lista del elemento", i1["subidas"] == 2 and "Álgebra" in G.l)
gid = next(x["google"] for x in l1["tareas"] if x["id"] == "a1")
lid = G.l["Álgebra"]
es("la del elemento va a su lista", gid in G.t[lid])
# sin cambios: nada
l2, b2, i2 = s.conciliar_tareas(l1, b1, G, nombres)
es("vuelta tranquila", (i2["subidas"], i2["bajadas"], i2["borradas"]) == (0, 0, 0) and l2 == l1)
# marcar en el teléfono → baja
G.telefono(lid, gid, status="completed")
l3, b3, i3 = s.conciliar_tareas(l2, b2, G, nombres)
es("hecha en el teléfono, hecha aquí", next(x for x in l3["tareas"] if x["id"] == "a1")["hecha"] and i3["bajadas"] == 1)
# cambiar aquí → sube
for x in l3["tareas"]:
    if x["id"] == "a1":
        x["texto"] = "Tarea 3 (corregida)"
l4, b4, i4 = s.conciliar_tareas(l3, b3, G, nombres)
es("cambio local sube", G.t[lid][gid]["title"] == "Tarea 3 (corregida)" and i4["subidas"] == 1)
# conflicto: cambia en los dos → gana Google y se guarda la local
for x in l4["tareas"]:
    if x["id"] == "a1":
        x["texto"] = "versión de la PC"
G.telefono(lid, gid, title="versión del teléfono")
l5, b5, i5 = s.conciliar_tareas(l4, b4, G, nombres)
es("conflicto: gana Google", next(x for x in l5["tareas"] if x["id"] == "a1")["texto"] == "versión del teléfono" and i5["conflictos"] == 1)
es("la local se guarda", any("tarea-a1" in p.name for p in (T / "state/aunori/conflictos").glob("*.json")))
# nueva en el teléfono, en la lista del elemento
G.t[lid]["gx"] = {"id": "gx", "title": "Leer cap. 4", "status": "needsAction", "updated": str(next(reloj))}
l6, b6, i6 = s.conciliar_tareas(l5, b5, G, nombres)
nueva = next((x for x in l6["tareas"] if x.get("google") == "gx"), None)
es("nueva del teléfono llega con su elemento", nueva and nueva.get("elemento") == "algebra")
# borrar aquí → se borra allá; borrar allá → se borra aquí
l6["tareas"] = [x for x in l6["tareas"] if x["id"] != "a2"]
gid2 = next(g for g, b in b6.items() if g not in (gid, "gx"))
l7, b7, i7 = s.conciliar_tareas(l6, b6, G, nombres, borradas=[gid2])
es("borrada aquí, borrada en Google", G.t["L0"][gid2].get("deleted"))
G.borrar(lid, "gx")
l8, b8, i8 = s.conciliar_tareas(l7, b7, G, nombres)
es("borrada en Google, borrada aquí", not any(x.get("google") == "gx" for x in l8["tareas"]))


class FalsoCal:
    zona = "America/Mexico_City"

    def __init__(self):
        self.enviado = []
        self.e = {}
        self.cambios = []

    def eventos(self, cal, token):
        c, self.cambios = self.cambios, []
        return ([dict(self.e[i]) for i in c] if token else [dict(x) for x in self.e.values()]), "tok"

    def crear(self, cal, e):
        g = {**e, "id": f"e{next(reloj)}", "updated": str(next(reloj))}
        self.e[g["id"]] = g
        return g

    def cambiar(self, cal, gid, e):
        self.enviado.append(e)
        g = self.e[gid]                             # como PATCH: junta los campos de adentro, y null los quita
        for k, v in e.items():
            g[k] = {a: b for a, b in {**(g.get(k) or {}), **v}.items() if b is not None} if isinstance(v, dict) else v
        g["updated"] = str(next(reloj))
        return dict(g)

    def uno(self, cal, gid):
        return dict(self.e[gid]) if gid in self.e else None

    def borrar(self, cal, gid):
        self.e[gid]["status"] = "cancelled"

    def telefono(self, gid, **c):
        self.e[gid].update(c, updated=str(next(reloj)))
        self.cambios.append(gid)


C = FalsoCal()
ag = {"version": 1, "eventos": [{"id": "e1", "titulo": "Examen", "fecha": "2026-12-15", "hora": "09:00", "fin": "11:00", "elemento": "algebra"},
                               {"id": "e2", "titulo": "Cumpleaños", "fecha": "2026-12-20", "hora": "", "fin": ""}]}
a1, cb1, tok, j1 = s.conciliar_agenda(ag, {}, C, "primary", "")
es("eventos suben", j1["subidas"] == 2 and tok == "tok")
g1 = next(x["google"] for x in a1["eventos"] if x["id"] == "e1")
es("con hora y zona", C.e[g1]["start"]["dateTime"].startswith("2026-12-15T09:00") and C.e[g1]["start"]["timeZone"])
es("el elemento va en la marca", C.e[g1]["description"] == "[aunori:algebra]")
g2 = next(x["google"] for x in a1["eventos"] if x["id"] == "e2")
es("día completo", C.e[g2]["start"] == {"date": "2026-12-20"} and C.e[g2]["end"] == {"date": "2026-12-21"})
C.telefono(g1, summary="Examen final", start={"dateTime": "2026-12-15T10:00:00-06:00"}, end={"dateTime": "2026-12-15T12:00:00-06:00"})
a2, cb2, tok, j2 = s.conciliar_agenda(a1, cb1, C, "primary", tok)
x = next(x for x in a2["eventos"] if x["id"] == "e1")
es("cambio del teléfono baja (y conserva el elemento)", x["titulo"] == "Examen final" and x["hora"] == "10:00" and x.get("elemento") == "algebra")
C.borrar("primary", g2)
C.cambios.append(g2)
a3, cb3, tok, j3 = s.conciliar_agenda(a2, cb2, C, "primary", tok)
es("cancelado en Google, borrado aquí", not any(x["id"] == "e2" for x in a3["eventos"]))
ro = s.calendarios_ajenos(a3, "familia", [{"id": "z", "summary": "Comida", "start": {"date": "2026-12-24"}}], "ro:")
a4, cb4, tok, j4 = s.conciliar_agenda(ro, cb3, C, "primary", tok)
es("lo ajeno no se sube", j4["subidas"] == 0 and any(x["google"] == "ro:familia:z" for x in a4["eventos"]))

# Recordatorios (05 §9.4): los del teléfono bajan, los de aquí suben, y los de siempre del calendario no se tocan
C.telefono(g1, reminders={"useDefault": False, "overrides": [{"method": "popup", "minutes": 60}, {"method": "email", "minutes": 1440}, {"method": "popup", "minutes": 10}]})
a5, cb5, tok, j5 = s.conciliar_agenda(a4, cb4, C, "primary", tok)
x = next(x for x in a5["eventos"] if x["id"] == "e1")
es("recordatorios del teléfono bajan (solo los de aviso)", x.get("recordar") == [10, 60] and j5["bajadas"] == 1)
a6, cb6, tok, j6 = s.conciliar_agenda(a5, cb5, C, "primary", tok)
es("y no rebotan", j6["subidas"] == 0 and j6["bajadas"] == 0)
x["recordar"] = [5]
a7, cb7, tok, j7 = s.conciliar_agenda(a5, cb6, C, "primary", tok)
es("cambiados aquí suben", j7["subidas"] == 1 and C.e[g1]["reminders"] == {"useDefault": False, "overrides": [{"method": "popup", "minutes": 5}, {"method": "email", "minutes": 1440}]})
C.telefono(g1, reminders={"useDefault": True})
a8, cb8, tok, j8 = s.conciliar_agenda(a7, cb7, C, "primary", tok)
es("«los de siempre» en el teléfono: aquí sin «recordar»", "recordar" not in next(x for x in a8["eventos"] if x["id"] == "e1"))
sin = {"id": "q", "titulo": "Q", "fecha": "2026-12-01", "hora": "", "fin": ""}
es("la huella de los eventos de antes no cambia", s.huella_e(sin) == s.huella(sin, s.CAMPOS_E))
es("sin «recordar» no se mandan recordatorios", "reminders" not in s.a_google_e(sin, "UTC"))
# la primera vuelta completa trae los que ya estaban en Google, sin contarlos como cambios ni subir nada
C.e[g1]["reminders"] = {"useDefault": False, "overrides": [{"method": "popup", "minutes": 15}]}
a9, cb9, _, j9 = s.conciliar_agenda(a8, cb8, C, "primary", "")
es("vuelta completa: llegan los de antes", next(x for x in a9["eventos"] if x["id"] == "e1").get("recordar") == [15] and j9["subidas"] == 0)
es("ajenos con los suyos", s.calendarios_ajenos(a9, "f", [{"id": "k", "summary": "K", "start": {"dateTime": "2026-12-24T10:00:00Z"},
   "end": {"dateTime": "2026-12-24T11:00:00Z"}, "reminders": {"useDefault": False, "overrides": [{"method": "popup", "minutes": 30}]}}], "ro:")["eventos"][-1].get("recordar") == [30])

ics = "BEGIN:VCALENDAR\r\nBEGIN:VEVENT\r\nUID:x1\r\nSUMMARY:Clase\\, aula 3\r\nDTSTART:%sT150000Z\r\nDTEND:%sT160000Z\r\nEND:VEVENT\r\nBEGIN:VEVENT\r\nUID:x2\r\nSUMMARY:Feriado\r\nDTSTART;VALUE=DATE:%s\r\nEND:VEVENT\r\nEND:VCALENDAR" % (
    *(("20261216",) * 2), "20261225")
ev = ical.leer(ics)
es("iCal: dos eventos", len(ev) == 2 and ev[0]["summary"] == "Clase, aula 3" and ev[1]["start"] == {"date": "2026-12-25"})

# Ningún secreto en archivos: cuentas.json no tiene campos de llave
from aunori import cuentas  # noqa: E402
cuentas.guardar_cuentas(cuentas.estado_cuentas())
txt = (T / "config/aunori/cuentas.json").read_text()
es("cuentas.json sin llaves", not any(k in txt for k in ("token", "secreto", "refresh", "client_secret")))
cod = (REPO / "motor/aunori/cuentas.py").read_text() + (REPO / "motor/aunori/sincronizar.py").read_text() + (REPO / "motor/aunori/conciliar.py").read_text()
es("sin claves en el código", "apps.googleusercontent.com\"" not in cod.replace('endswith(".apps.googleusercontent.com")', ""))

print(f"F13: {bien} de {total} bien.")
raise SystemExit(0 if bien == total else 1)
