# SPDX-License-Identifier: GPL-3.0-or-later
"""F13: lo que el Inicio enseña de Aunori web y los apuntes que se le mandan (12 §11.3), contra una web falsa. Todo inventado."""
import datetime as dt
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
T = Path(tempfile.mkdtemp(prefix="aunori-rumbo-"))
os.environ.update({"HOME": str(T / "casa"), "XDG_STATE_HOME": str(T / "state"), "XDG_CONFIG_HOME": str(T / "config"), "XDG_RUNTIME_DIR": str(T / "run"),
                   "XDG_DATA_HOME": str(T / "data"), "XDG_CACHE_HOME": str(T / "cache"), "AUNORI_SIN_SISTEMA": "1", "LANG": "es_MX.UTF-8", "LANGUAGE": "es", "TZ": "America/Mexico_City"})
raiz = T / "casa/Trabajo/Huerto"
for c in (raiz / ".aunori", T / "run", T / "config/aunori", T / "state/aunori"):
    c.mkdir(parents=True)
sys.path.insert(0, str(REPO / "motor"))
from aunori import carpetas, enlace, rumbo  # noqa: E402

bien = total = 0


def es(nombre, cond, mas=""):
    global bien, total
    total += 1
    bien += bool(cond)
    if not cond:
        print("  falla:", nombre, mas)


class FalsaWeb:
    def __init__(self):
        self.d, self.notas, self.falla, self.veces = {}, [], 0, 0

    def pedir(self, metodo, ruta, datos=None, /, **q):
        if self.falla:
            raise enlace.SinRed("cortado") if self.falla < 0 else enlace.Rechazo(self.falla, "x", "no")
        if ruta == "/api/escritorio":
            return json.loads(json.dumps(self.d))
        assert (metodo, ruta) == ("POST", "/api/bitacora/notas"), ruta
        self.veces += 1
        self.notas += json.loads(json.dumps(datos))["notas"]
        return {"nuevas": len(datos["notas"])}


(T / "config/aunori/enlace.json").write_text(json.dumps({"version": 1, "direccion": "https://casa.ejemplo.ts.net", "carpetas": True}))
st = {"base": {"pro-1": {"q": "elemento", "i": "huerto", "t": "proyecto"}, "mat-1": {"q": "elemento", "i": "calculo", "t": "materia"}, "pro-9": {"q": "elemento", "i": "quitado", "t": "proyecto", "ido": True}}}
w = FalsaWeb()

# ── Lo que baja ──
cosa = {"id": "pen-uno", "clase": "tarea", "texto": "Tarea 2", "fecha": "2027-01-08", "de": "mat-1", "falta": "Conclusión", "lista": False}
w.d = {"cosas": [cosa, {**cosa, "id": "pen-dos", "de": "otra"}, {**cosa, "id": "../mal"}, {**cosa, "id": "pen-tres", "clase": "rara"}, {**cosa, "id": "pen-cuatro", "fecha": "mañana", "falta": 5, "lista": "sí"}, 7],
       "proyectos": {"pro-1": {"objetivo": "Diez  macetas", "hechas": 1, "total": 3, "sigue": "Cortar", "meta": {"id": "met-uno", "texto": "Ya hay riego", "fecha": "2027-02-01"}},
                     "pro-9": {"objetivo": "No"}, "ajeno": {"objetivo": "No"}}}
rumbo.traer(w, st)
r = json.loads(rumbo.ruta().read_text())
es("cada cosa con su elemento de aquí", [(x["id"], x["elemento"]) for x in r["cosas"]] == [("pen-uno", "calculo"), ("pen-dos", ""), ("pen-cuatro", "calculo")], r["cosas"])
es("lo raro se deja en blanco", (r["cosas"][2]["fecha"], r["cosas"][2]["falta"], r["cosas"][2]["lista"]) == ("", "", False))
es("el proyecto, por su elemento", r["proyectos"] == {"huerto": {"ficha": "pro-1", "objetivo": "Diez macetas", "hechas": 1, "total": 3, "sigue": "Cortar", "meta": {"id": "met-uno", "texto": "Ya hay riego", "fecha": "2027-02-01"}}}, r["proyectos"])
antes = rumbo.ruta().stat().st_mtime_ns
rumbo.traer(w, st)
es("si nada cambió no se escribe", rumbo.ruta().stat().st_mtime_ns == antes)
w.falla = 500
rumbo.traer(w, st)
es("si la web falla se queda lo último", rumbo.ruta().exists())
w.falla = -1
try:
    rumbo.traer(w, st)
    es("sin red se dice", False)
except enlace.SinRed:
    es("sin red se dice", rumbo.ruta().exists())
w.falla = 404
rumbo.traer(w, st)
es("una web de antes: no se enseña nada", not rumbo.ruta().exists())
w.falla, w.d = 0, {"cosas": "x", "proyectos": []}
rumbo.traer(w, st)
es("algo sin forma no rompe nada", json.loads(rumbo.ruta().read_text()) == {"version": 1, "cosas": [], "proyectos": {}})

# ── Los apuntes que suben ──
carpetas._cuales = lambda: [("pro-1", "Huerto", raiz, True), ("mat-1", "Cálculo", T / "no-hay", False)]
p = raiz / ".aunori/conversaciones.jsonl"
linea = lambda t, **mas: json.dumps({"fecha": "2027-01-05T20:51:43-0600", "ia": "claude", "resumen": t, "entorno": "trabajo", **mas}, ensure_ascii=False) + "\n"      # noqa: E731
p.write_text(linea("Quedó el riego.") + "esto no es json\n" + linea("") + linea("Segunda", ia="codex") + '{"fecha": "2027-01-06T10', encoding="utf-8")
rumbo.mandar_apuntes(w, st)
es("van solo los que se entienden, con lo justo", w.notas == [{"ficha": "pro-1", "cuando": "2027-01-05T20:51:43-0600", "ia": "claude", "texto": "Quedó el riego."},
                                                               {"ficha": "pro-1", "cuando": "2027-01-05T20:51:43-0600", "ia": "codex", "texto": "Segunda"}], w.notas)
rumbo.mandar_apuntes(w, st)
es("cada uno, una vez", w.veces == 1)
with p.open("a", encoding="utf-8") as a:
    a.write(':00:00-0600", "ia": "claude", "resumen": "Tercera"}\n')
w.falla = -1
try:
    rumbo.mandar_apuntes(w, st)
except enlace.SinRed:
    pass
w.falla = 0
rumbo.mandar_apuntes(w, st)
es("el que estaba a medias sale completo, aunque se cortara la red", [n["texto"] for n in w.notas] == ["Quedó el riego.", "Segunda", "Tercera"], w.notas)
p.write_text(linea("De nuevo"), encoding="utf-8")
rumbo.mandar_apuntes(w, st)
es("si el archivo se rehízo, se manda lo que hay", w.notas[-1]["texto"] == "De nuevo")
otro = T / "afuera.jsonl"
otro.write_text(linea("Ajeno"))
p.unlink()
p.symlink_to(otro)
st["apuntes"] = {}
n = len(w.notas)
rumbo.mandar_apuntes(w, st)
es("un enlace a otro lado no se sigue", len(w.notas) == n)
p.unlink()
p.write_text("".join(linea(f"Apunte {i}") for i in range(450)), encoding="utf-8")
w.veces = 0
rumbo.mandar_apuntes(w, st)
es("muchos, de doscientos en doscientos", (len(w.notas) - n, w.veces) == (450, 3), (len(w.notas) - n, w.veces))
(T / "config/aunori/enlace.json").write_text(json.dumps({"version": 1, "direccion": "https://casa.ejemplo.ts.net"}))
st["apuntes"], n = {}, len(w.notas)
rumbo.mandar_apuntes(w, st)
es("sin copiar carpetas, tampoco los apuntes", len(w.notas) == n)

# ── Abrir un lugar de la web ──
es("un lugar que sí existe", enlace._lugar(["#/pendiente/pen-uno"]) == "https://casa.ejemplo.ts.net/#/pendiente/pen-uno" and enlace._lugar([]) == "https://casa.ejemplo.ts.net")
for malo in ("https://otra.com", "#/ver/../x", "#/pendiente/", "#/pendiente/a b", "javascript:alert(1)"):
    try:
        enlace._lugar([malo])
        es("un lugar que no existe se rechaza", False, malo)
    except ValueError:
        es("un lugar que no existe se rechaza", True)

# ── Qué tanto urge (rumbo.js) ──
QML = '''import QtQuick
import "%s" as C
QtObject { property Timer fin: Timer { interval: 1; running: true; onTriggered: { console.log("SALE" + JSON.stringify(%s)); Qt.quit() } } }
'''


def js(expresion):
    f = T / "prueba.qml"
    f.write_text(QML % (REPO / "shell/comun/rumbo.js", expresion), encoding="utf-8")
    r = subprocess.run([shutil.which("qml6") or "/usr/lib/qt6/bin/qml", str(f)], env={**os.environ, "QT_QPA_PLATFORM": "offscreen", "QT_FORCE_STDERR_LOGGING": "1"}, capture_output=True, text=True, timeout=20)
    return json.loads(next(x for x in (r.stderr + r.stdout).splitlines() if "SALE" in x).split("SALE", 1)[1])


hoy = dt.date(2027, 1, 10)
D = lambda n: (hoy + dt.timedelta(days=n)).isoformat()                              # noqa: E731
xs = [{"clase": "tarea", "fecha": D(n)} for n in (-3, -2, 0, 1, 2, 3, 4)] + [{"clase": "examen", "fecha": D(n)} for n in (-1, 0, 1, 2, 4, 5)] + [{"clase": "tarea", "fecha": D(1), "lista": True}, {"clase": "tarea", "fecha": D(0), "lista": True}, {"clase": "cosa", "fecha": ""}]
es("la misma regla de la web", js(f"{json.dumps(xs)}.map(x => C.nivel(x, '{hoy}'))") == [0, 3, 3, 3, 2, 2, 0, 0, 3, 3, 2, 2, 0, 2, 3, 0])
ys = [{"id": "a", "clase": "tarea", "fecha": D(3)}, {"id": "b", "clase": "tarea", "fecha": D(1)}, {"id": "c", "clase": "examen", "fecha": D(0)}]
es("lo más urgente, sin lo que ya se hizo", js(f"[C.urge({json.dumps(ys)}, {{}}, '{hoy}').id, C.urge({json.dumps(ys)}, {{c: true}}, '{hoy}').id, C.urge([], {{}}, '{hoy}')]") == ["c", "b", None])

# ── Al desconectar no queda nada ──
rumbo.traer(w, st)
rumbo.olvidar()
es("al desconectar se va", not rumbo.ruta().exists())
shutil.rmtree(T, ignore_errors=True)
print(f"F13 rumbo: {bien} de {total} bien.")
sys.exit(bien != total)
