# SPDX-License-Identifier: GPL-3.0-or-later
"""Recordatorios (05 §9.4): cuándo avisa cada cosa, que no repite, que tras suspender da uno solo,
que lleva su elemento para el color y que «Abrir» va al elemento. Todo en un HOME temporal, con un
notify-send y un aunori falsos: ningún aviso llega a la sesión ni toca la agenda real."""
import datetime as dt
import os
import stat
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
T = Path(tempfile.mkdtemp(prefix="aunori-rec-"))
B = T / "bin"
B.mkdir()
LOG = T / "llamadas.txt"
for nombre, cuerpo in (("notify-send", 'echo "notify-send $*" >> "$LOG"\ncase " $* " in *" -A "*) echo abrir ;; esac\n'),
                       ("aunori", 'echo "aunori $*" >> "$LOG"\n')):
    f = B / nombre
    f.write_text("#!/bin/sh\n" + cuerpo)
    f.chmod(f.stat().st_mode | stat.S_IEXEC)
os.environ.update({"AUNORI_IDIOMA": "es", "XDG_STATE_HOME": str(T / "state"), "XDG_CONFIG_HOME": str(T / "config"), "XDG_RUNTIME_DIR": str(T / "run"),
                   "PATH": f"{B}:{os.environ['PATH']}", "LOG": str(LOG)})
sys.path.insert(0, str(REPO / "motor"))
from aunori import acciones, datos, recordatorios as r  # noqa: E402

bien = total = 0


def es(nombre, cond):
    global bien, total
    total += 1
    bien += bool(cond)
    if not cond:
        print("  falla:", nombre)


EL = {"mat": {"id": "mat", "nombre": "Matemáticas", "sigla": "MAT", "entorno": "escuela", "color": "Índigo",
              "horario": [{"dia": 1, "inicio": "08:00", "fin": "09:30"}]}}
CFG = dict(r.BASE)
LUNES = dt.datetime(2026, 12, 14, 7, 0)          # lunes
AG = {"version": 1, "eventos": [
    {"id": "e1", "titulo": "Examen", "fecha": "2026-12-14", "hora": "10:00", "fin": "11:00", "elemento": "mat"},
    {"id": "e2", "titulo": "Junta", "fecha": "2026-12-14", "hora": "12:00", "fin": "", "recordar": [5, 60]},
    {"id": "e3", "titulo": "Silencio", "fecha": "2026-12-14", "hora": "13:00", "fin": "", "recordar": []},
    {"id": "e4", "titulo": "Del teléfono", "fecha": "2026-12-14", "hora": "14:00", "fin": "", "google": "g4"},
    {"id": "e5", "titulo": "Navidad", "fecha": "2026-12-14", "hora": "", "fin": "", "google": "ro:festivos:z"},
    {"id": "e6", "titulo": "Viaje", "fecha": "2026-12-14", "hora": "", "fin": ""},
    {"id": "e7", "titulo": "Cumple", "fecha": "2026-12-15", "hora": "", "fin": "", "recordar": [900]},
]}
TA = {"version": 1, "tareas": [{"id": "t1", "texto": "Ensayo", "hecha": False, "fecha": "2026-12-14", "elemento": "mat"},
                               {"id": "t2", "texto": "Hecha", "hecha": True, "fecha": "2026-12-14"}]}
rs = r.calcular(LUNES, AG, TA, EL, CFG, {"_destino": "primary", "primary": [20]}, horas=40)
por = {x["clave"]: x for x in rs}


def a(clave):
    return por.get(clave, {}).get("cuando")


es("evento: a los minutos de Ajustes", a("ev:e1:2026-12-14:10:00:30") == dt.datetime(2026, 12, 14, 9, 30))
es("con su elemento y su texto", por["ev:e1:2026-12-14:10:00:30"]["elemento"] == "mat"
   and por["ev:e1:2026-12-14:10:00:30"]["texto"] == "En 30 min · 10:00 · Matemáticas")
es("los suyos (de Google): dos avisos", a("ev:e2:2026-12-14:12:00:5") and a("ev:e2:2026-12-14:12:00:60") == dt.datetime(2026, 12, 14, 11))
es("«recordar» vacío: ninguno", not any(k.startswith("ev:e3") for k in por))
es("del teléfono sin los suyos: los de siempre del calendario", a("ev:e4:2026-12-14:14:00:20") == dt.datetime(2026, 12, 14, 13, 40))
es("festivo de un calendario ajeno: ninguno", not any(k.startswith("dia:e5") for k in por))
es("de todo el día, propio: esa mañana", a("dia:e6:2026-12-14") == dt.datetime(2026, 12, 14, 8))
es("de todo el día con los suyos: la víspera a las 9:00", a("dia:e7:2026-12-15:900") == dt.datetime(2026, 12, 14, 9)
   and por["dia:e7:2026-12-15:900"]["texto"] == "Mañana")
es("entrega: ese día a la hora de Ajustes", a("ent:t1:2026-12-14") == dt.datetime(2026, 12, 14, 8)
   and por["ent:t1:2026-12-14"]["texto"] == "Se entrega hoy · Matemáticas")
es("lo hecho no avisa", "ent:t2:2026-12-14" not in por)
es("clase: 10 min antes", a("cl:mat:2026-12-14:08:00") == dt.datetime(2026, 12, 14, 7, 50)
   and por["cl:mat:2026-12-14:08:00"]["texto"] == "Clase en 10 min · 08:00–09:30")
x = por["ev:e1:2026-12-14:10:00:30"]
es("toca: aún no", not r.toca(x, dt.datetime(2026, 12, 14, 9, 29), {}))
es("toca: ya", r.toca(x, dt.datetime(2026, 12, 14, 9, 30), {}))
es("toca: ya empezó, no", not r.toca(x, dt.datetime(2026, 12, 14, 10, 0), {}))
es("toca: ya avisado, no", not r.toca(x, dt.datetime(2026, 12, 14, 9, 31), {x["clave"]: "…"}))

# paso(): la vuelta de aunori-sesion, con los archivos de un HOME temporal
datos.guardar("agenda", AG)
datos.guardar("tareas", TA)
r._elementos = lambda: {"mat": {**EL["mat"], "entorno_nombre": "Escuela"}}


def llamadas():
    return LOG.read_text().splitlines() if LOG.exists() else []


def esperar(n):
    fin = time.monotonic() + 5
    while len(llamadas()) < n and time.monotonic() < fin:
        time.sleep(0.05)
    return llamadas()


env = r.paso(dt.datetime(2026, 12, 14, 7, 50))
es("vuelta: la clase", env == ["cl:mat:2026-12-14:08:00"])
ll = esperar(2)
es("el aviso lleva su elemento", any("x-aunori-elemento:mat" in x and "x-aunori-tipo:recordatorio" in x for x in ll))
es("«Abrir» va al elemento", "aunori grupo ir mat" in ll)
es("otra vuelta el mismo minuto: nada", r.paso(dt.datetime(2026, 12, 14, 7, 50)) == [])
LOG.unlink()
# tras suspender de 10:30 a 11:58: la junta tenía dos vencidos (11:00 y 11:55) → un aviso, el más cercano
env = r.paso(dt.datetime(2026, 12, 14, 11, 58))
time.sleep(0.4)
junta = [x for x in llamadas() if "Junta" in x]
es("tras suspender: los dos quedan anotados", "ev:e2:2026-12-14:12:00:5" in env and "ev:e2:2026-12-14:12:00:60" in env)
es("y se avisa uno solo, el más cercano", len(junta) == 1 and "En 5 min" in junta[0])
es("sin elemento: sin «Abrir» ni elemento", "-A" not in junta[0] and "x-aunori-elemento" not in junta[0])
es("lo que ya empezó no se avisa tarde", not any("Examen" in x for x in llamadas()))

# Ajustes
ok = acciones.ejecutar(acciones.CATALOGO["rec.eventos"], ["15"], origen="cli")
es("eventos 15", ok.ok and r.config()["eventos"] == 15)
mal = acciones.ejecutar(acciones.CATALOGO["rec.clases"], ["500"], origen="cli")
es("clases fuera de rango: se explica", not mal.ok and "120" in mal.mensaje)
es("entregas 7:30", acciones.ejecutar(acciones.CATALOGO["rec.entregas"], ["7:30"], origen="cli").ok and r.config()["entregas"] == "07:30")
es("apagados", acciones.ejecutar(acciones.CATALOGO["rec.activos"], ["no"], origen="cli").ok and r.paso(dt.datetime(2026, 12, 14, 13, 39)) == [])
es("ajustes.json válido", not datos.validar(datos.cargar("ajustes")[0], datos.esquema("ajustes")))

print(f"Recordatorios: {bien} de {total} bien.")
sys.exit(0 if bien == total else 1)
