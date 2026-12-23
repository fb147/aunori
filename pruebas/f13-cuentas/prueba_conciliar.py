# SPDX-License-Identifier: GPL-3.0-or-later
"""F13: lo que no puede pasar nunca con las cosas de alguien en Google (motor/aunori/conciliar.py): que se borren porque
aquí falta un archivo, que se pierdan sus notas al marcar algo, que un corte las duplique o que un viaje de cinco días
quede en uno. Contra un Google falso en memoria, en un HOME temporal."""
import datetime as dt
import itertools
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
T = Path(tempfile.mkdtemp(prefix="aunori-f13-conciliar-"))
os.environ.update({"AUNORI_IDIOMA": "es", "HOME": str(T), "XDG_CONFIG_HOME": str(T / "config"), "XDG_STATE_HOME": str(T / "state"), "XDG_DATA_HOME": str(T / "data"),
                   "XDG_RUNTIME_DIR": str(T / "run"), "AUNORI_SIN_SISTEMA": "1", "TZ": "America/Mexico_City"})
os.environ.pop("HYPRLAND_INSTANCE_SIGNATURE", None)
sys.path.insert(0, str(REPO / "motor"))
from aunori import compartido, conciliar as c, ical, orden  # noqa: E402

reloj = itertools.count(1)
HOY = dt.date.today()


def en(dias: int) -> str:
    return (HOY + dt.timedelta(days=dias)).isoformat()


class Falla:
    """Se corta después de N llamadas que cambian algo."""
    quedan = None

    def paso(self):
        if self.quedan is not None:
            if self.quedan == 0:
                raise RuntimeError("se cortó")
            self.quedan -= 1


class Tasks(Falla):
    def __init__(self):
        self.l, self.t, self.enviado = {}, {}, []

    def listas(self):
        return dict(self.l)

    def crear_lista(self, titulo):
        self.l[titulo] = i = f"L{next(reloj)}"
        self.t[i] = {}
        return i

    def renombrar_lista(self, lista, titulo):
        self.l = {**{t: i for t, i in self.l.items() if i != lista}, titulo: lista}

    def tareas(self, lista):
        return [dict(x) for x in self.t[lista].values()]

    def crear(self, lista, cuerpo):
        self.paso()
        g = {**cuerpo, "id": f"g{next(reloj)}", "updated": str(next(reloj))}
        self.t[lista][g["id"]] = g
        return dict(g)

    def cambiar(self, lista, gid, cuerpo):
        self.paso()
        self.enviado.append(cuerpo)
        self.t[lista][gid].update(cuerpo, updated=str(next(reloj)))
        return dict(self.t[lista][gid])

    def mover(self, lista, gid, a):
        self.t[a][gid] = {**self.t[lista].pop(gid), "updated": str(next(reloj))}
        return dict(self.t[a][gid])

    def borrar(self, lista, gid):
        self.t[lista][gid]["deleted"] = True

    def vivas(self):
        return sorted(x["title"] for l in self.t.values() for x in l.values() if not x.get("deleted"))


class Cal(Falla):
    zona = "America/Mexico_City"

    def __init__(self):
        self.e, self.cambios, self.enviado, self.pedidos = {}, [], [], []

    def eventos(self, cal, token):
        self.pedidos.append(token)
        v, self.cambios = (self.cambios, []) if token else (list(self.e), [])
        return [dict(self.e[i]) for i in v], "tok"

    def uno(self, cal, gid):
        return dict(self.e[gid]) if gid in self.e else None

    def poner(self, **g):
        g = {"id": f"e{next(reloj)}", "updated": str(next(reloj)), **g}
        self.e[g["id"]] = g
        self.cambios.append(g["id"])
        return g["id"]

    def crear(self, cal, cuerpo):
        self.paso()
        return dict(self.e[self.poner(**cuerpo)])

    def cambiar(self, cal, gid, cuerpo):
        self.paso()
        self.enviado.append(cuerpo)
        g = self.e[gid]
        for k, v in cuerpo.items():
            g[k] = {a: b for a, b in {**(g.get(k) or {}), **v}.items() if b is not None} if isinstance(v, dict) else v
        g["updated"] = str(next(reloj))
        return dict(g)

    def borrar(self, cal, gid):
        self.e[gid]["status"] = "cancelled"

    def vivos(self):
        return sorted(x["summary"] for x in self.e.values() if x.get("status") != "cancelled")


def tarea(i, **k):
    return {"id": i * 4, "texto": i, "hecha": False, "fecha": "", **k}


def evento(i, dia=3, **k):
    return {"id": i * 4, "titulo": i, "fecha": en(dia), "hora": "10:00", "fin": "11:00", **k}


class Tareas(unittest.TestCase):
    def setUp(self):
        self.g = Tasks()
        self.nombres = {"alg": "Álgebra", "his": "Historia"}
        self.l, self.b, _ = self.va({"tareas": [tarea("a"), tarea("b", elemento="alg"), tarea("c", elemento="alg")]}, {})

    def va(self, local, base, **k):
        return c.conciliar_tareas(local, base, self.g, self.nombres, **k)

    def test_un_archivo_que_falta_no_borra_nada_alla(self):
        l, b, i = self.va({"tareas": []}, self.b)
        self.assertEqual(self.g.vivas(), ["a", "b", "c"])
        self.assertEqual(sorted(x["texto"] for x in l["tareas"]), ["a", "b", "c"])
        self.assertEqual((i["devueltas"], i["borradas"]), (3, 0))
        self.assertEqual({x["texto"]: x.get("elemento") for x in l["tareas"]}["b"], "alg")

    def test_lo_borrado_a_proposito_si(self):
        gid = next(x["google"] for x in self.l["tareas"] if x["texto"] == "b")
        self.va({"tareas": [x for x in self.l["tareas"] if x["texto"] != "b"]}, self.b, borradas=[gid])
        self.assertEqual(self.g.vivas(), ["a", "c"])

    def test_marcar_no_toca_las_notas_ni_un_titulo_largo(self):
        lid = self.g.l["Aunori"]
        gid = next(iter(self.g.t[lid]))
        self.g.t[lid][gid].update(notes="no perder esto", title="x" * 400, updated="9999")
        l, b, _ = self.va(self.l, self.b)
        l["tareas"][0]["hecha"] = True
        self.va(l, b)
        self.assertEqual(self.g.enviado, [{"status": "completed"}])
        self.assertEqual((self.g.t[lid][gid]["notes"], len(self.g.t[lid][gid]["title"])), ("no perder esto", 400))

    def test_si_se_corta_a_la_mitad_no_se_duplica(self):
        local = {"tareas": self.l["tareas"] + [tarea("d"), tarea("e"), tarea("f")]}
        self.g.quedan = 2
        with self.assertRaises(c.AMedias) as ex:
            self.va(local, self.b)
        self.g.quedan = None
        l, b, i = self.va(*ex.exception.hecho[:2])
        self.assertEqual(self.g.vivas(), ["a", "b", "c", "d", "e", "f"])
        self.assertEqual((len(l["tareas"]), i["subidas"], i["conflictos"]), (6, 1, 0))

    def test_cambia_de_elemento(self):
        self.l["tareas"][1]["elemento"] = "his"
        l, b, _ = self.va(self.l, self.b)
        self.assertEqual([x["title"] for x in self.g.t[self.g.l["Historia"]].values()], ["b"])
        self.assertEqual(self.va(l, b)[0], l, "y se queda ahí")

    def test_el_elemento_cambia_de_nombre(self):
        self.nombres["alg"] = "Álgebra II"
        l, b, _ = self.va(self.l, self.b)
        self.assertEqual(sorted(self.g.l), ["Aunori", "Álgebra II"], "su lista, con el nombre nuevo; no otra")
        lid = self.g.l["Álgebra II"]
        gid = next(iter(self.g.t[lid]))
        self.g.t[lid][gid].update(status="completed", updated="99999")
        l, b, _ = self.va(l, b)
        x = next(x for x in l["tareas"] if x["google"] == gid)
        self.assertEqual((x["hecha"], x["elemento"]), (True, "alg"))

    def test_volver_a_conectar(self):
        l, _, i = self.va(self.l, {})
        self.assertEqual((i["conflictos"], i["subidas"], len(l["tareas"])), (0, 0, 3), "la misma cuenta: iguales, nada que hacer")
        self.g = Tasks()
        l, _, i = self.va(self.l, {}, subir_nuevas=False)
        self.assertEqual(i["pendientes_subir"], 3, "otra cuenta: pregunta antes de subir")
        self.va(l, {})
        self.assertEqual(self.g.vivas(), ["a", "b", "c"])


class Agenda(unittest.TestCase):
    def setUp(self):
        self.g = Cal()
        self.l, self.b, self.t, _ = self.va({"eventos": [evento("a"), evento("b", elemento="alg"), evento("c", hora="", fin="")]}, {}, "")
        self.g.cambios = []

    def va(self, local, base, token, **k):
        return c.conciliar_agenda(local, base, self.g, "primary", token, **k)

    def de(self, l, t):
        return next(x for x in l["eventos"] if x["titulo"] == t)

    def test_un_archivo_que_falta_no_borra_nada_alla(self):
        l, b, _, i = self.va({"eventos": []}, self.b, self.t)
        self.assertEqual(self.g.vivos(), ["a", "b", "c"])
        self.assertEqual((sorted(x["titulo"] for x in l["eventos"]), i["devueltas"]), (["a", "b", "c"], 3))
        self.assertEqual(self.g.pedidos[-1], "", "pide todo otra vez")
        self.assertEqual(self.va(l, b, "tok")[0], l)

    def test_lo_borrado_a_proposito_si(self):
        gid = self.de(self.l, "a")["google"]
        l, b, _, _ = self.va({"eventos": self.l["eventos"][1:]}, self.b, self.t, borradas=[gid])
        self.assertEqual((self.g.vivos(), gid in b), (["b", "c"], False))

    def test_varios_dias(self):
        gid = self.g.poner(summary="Viaje", start={"date": en(5)}, end={"date": en(10)}, location="Oaxaca", description="El hotel\nes el azul")
        l, b, t, _ = self.va(self.l, self.b, self.t)
        self.assertEqual(self.de(l, "Viaje")["hasta"], en(9))
        self.de(l, "Viaje")["titulo"] = "Viaje a Oaxaca"
        l, b, t, _ = self.va(l, b, t)
        self.assertEqual(self.g.enviado, [{"summary": "Viaje a Oaxaca"}], "solo el título: sigue durando lo mismo")
        self.de(l, "Viaje a Oaxaca")["elemento"] = "alg"
        l, b, t, _ = self.va(l, b, t)
        self.assertEqual(self.g.e[gid]["description"], "El hotel\nes el azul\n[aunori:alg]")
        self.de(l, "Viaje a Oaxaca").pop("elemento")
        self.va(l, b, t)
        self.assertEqual(self.g.e[gid]["description"], "El hotel\nes el azul")

    def test_de_noche(self):
        x = evento("fiesta", 4, hora="22:00", fin="02:00")
        g = c.a_google_e(x, "UTC")
        self.assertEqual(g["end"]["dateTime"], en(5) + "T02:00:00")
        for ini, fin, quiere in (((4, "22:00"), (5, "02:00"), ("22:00", "02:00", "")), ((4, "09:00"), (6, "08:00"), ("09:00", "08:00", en(6))),
                                 ((4, "09:00"), (5, "09:00"), ("09:00", "09:00", en(5))), ((4, "09:00"), (4, "09:00"), ("09:00", "", ""))):
            y = c.de_google_e({"summary": "x", "start": {"dateTime": f"{en(ini[0])}T{ini[1]}:00-06:00"}, "end": {"dateTime": f"{en(fin[0])}T{fin[1]}:00-06:00"}})
            self.assertEqual((y["hora"], y["fin"], y["hasta"]), quiere)
            if y["fin"]:
                self.assertEqual(c.a_google_e(y, "UTC")["end"]["dateTime"], f"{en(fin[0])}T{fin[1]}:00")

    def test_de_todo_el_dia_a_con_hora(self):
        x = self.de(self.l, "c")
        x.update(hora="18:00", fin="19:00")
        self.va(self.l, self.b, self.t)
        self.assertEqual(self.g.e[x["google"]]["start"], {"dateTime": en(3) + "T18:00:00", "timeZone": "America/Mexico_City"})

    def test_ya_no_esta_alla(self):
        x = self.de(self.l, "a")
        del self.g.e[x["google"]]
        x["titulo"] = "a, cambiado"
        l, b, t, i = self.va(self.l, self.b, self.t)
        self.assertEqual((self.g.vivos(), i["subidas"]), (["a, cambiado", "b", "c"], 1), "no se atora: vuelve a subir")
        self.assertEqual(self.va(l, b, t)[0], l)

    def test_si_se_corta_a_la_mitad_no_se_duplica(self):
        self.g.quedan = 1
        with self.assertRaises(c.AMedias) as ex:
            self.va({"eventos": self.l["eventos"] + [evento("d"), evento("e")]}, self.b, self.t)
        self.g.quedan = None
        l, b, t, i = self.va(*ex.exception.hecho[:3])
        self.assertEqual((self.g.vivos(), len(l["eventos"]), i["subidas"], i["conflictos"]), (["a", "b", "c", "d", "e"], 5, 1, 0))

    def test_volver_a_conectar(self):
        l, _, _, i = self.va(self.l, {}, "")
        self.assertEqual((i["conflictos"], i["subidas"], l), (0, 0, self.l))
        self.g = Cal()
        _, _, _, i = self.va(self.l, {}, "", subir_nuevas=False)
        self.assertEqual(i["pendientes_subir"], 3)

    def test_solo_lectura(self):
        evs = [{"id": "z", "summary": "Comida", "start": {"date": en(1)}, "end": {"date": en(2)}}]
        l = c.calendarios_ajenos(c.calendarios_ajenos(self.l, "familia", evs, "ro:"), "escuela", evs, "ro:")
        self.assertEqual([x["google"] for x in c.solo_de(l, "ro:", ["familia"])["eventos"]][3:], ["ro:familia:z"])
        self.assertEqual(c.solo_de(l, "ro:", []), self.l)


class Ordenes(unittest.TestCase):
    """Lo que la persona borra se anota; Deshacer lo tacha."""
    def aunori(self, *a):
        r, _ = orden.correr(list(a))
        self.assertTrue(r.ok, r.mensaje)
        return r

    def test_borrar_y_deshacer(self):
        from aunori import datos
        datos.cargar("tareas")
        datos.guardar("tareas", {"version": 1, "tareas": [tarea("a", google="g1"), tarea("b")]})
        r = self.aunori("tareas", "borrar", "aaaa")
        self.aunori("tareas", "borrar", "bbbb")
        self.assertEqual(compartido.borradas("tareas"), ["g1"], "solo lo que está en Google")
        self.aunori("accion", "deshacer", r.datos["registro"])
        self.assertEqual(compartido.borradas("tareas"), [])

    def test_lo_ajeno_no_se_borra(self):
        from aunori import datos
        datos.cargar("agenda")
        datos.guardar("agenda", {"version": 1, "eventos": [evento("a", google="ro:familia:1")]})
        for a in (("borrar", "aaaa"), ("editar", "aaaa", "titulo", "x")):
            self.assertFalse(orden.correr(["agenda", *a])[0].ok)


class ICal(unittest.TestCase):
    def leer(self, *lineas):
        return ical.leer("BEGIN:VCALENDAR\r\nBEGIN:VEVENT\r\n" + "\r\n".join(lineas) + "\r\nEND:VEVENT\r\nEND:VCALENDAR", hoy=dt.date(2026, 12, 22))

    def test_se_repite(self):
        v = self.leer("UID:x", "SUMMARY:Clase", "DTSTART;TZID=America/Mexico_City:20260810T080000", "DTEND;TZID=America/Mexico_City:20260810T093000",
                      "RRULE:FREQ=WEEKLY;BYDAY=MO,WE;UNTIL=20261216T235959Z", "EXDATE;TZID=America/Mexico_City:20261214T080000",
                      "BEGIN:VALARM", "SUMMARY:otra cosa", "END:VALARM")
        self.assertEqual([x["start"]["dateTime"][8:10] for x in v], ["23", "25", "30", "02", "07", "09", "16"])
        self.assertEqual({x["summary"] for x in v}, {"Clase"})
        self.assertEqual(len({x["id"] for x in v}), 7)

    def test_a_medias_no_quita_nada(self):
        """Una descarga cortada o una página de «inicia sesión» no borran los eventos del calendario (12 §2.4)."""
        import http.server
        import threading
        from aunori import cuentas, datos, sincronizar
        dia = (dt.date.today() + dt.timedelta(days=3)).strftime("%Y%m%d")
        uno = "BEGIN:VEVENT\r\nUID:{0}\r\nSUMMARY:{0}\r\nDTSTART:" + dia + "T100000\r\nEND:VEVENT\r\n"
        bueno = "BEGIN:VCALENDAR\r\n" + uno.format("Uno") + uno.format("Dos") + "END:VCALENDAR\r\n"
        da = {"cuerpo": bueno, "largo": 0, "codigo": 200}

        class H(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                b = da["cuerpo"].encode()
                self.send_response(da["codigo"])
                self.send_header("Content-Length", str(da["largo"] or len(b)))
                self.end_headers()
                self.wfile.write(b)

            def log_message(self, *_):
                pass
        s = http.server.HTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=s.serve_forever, daemon=True).start()
        url = f"http://127.0.0.1:{s.server_port}/a.ics"
        cuentas._poner_ical([url])

        def hay():
            sincronizar.vuelta(solo=("ical",))
            return sorted(e["titulo"] for e in datos.cargar("agenda")[0]["eventos"] if str(e.get("google", "")).startswith("ical:"))
        errores = lambda: cuentas.estado_cuentas()["google"]["errores"].get("ical", "")      # noqa: E731
        try:
            self.assertEqual((hay(), errores()), (["Dos", "Uno"], ""))
            da.update(cuerpo=bueno[:bueno.index("UID:Dos")], largo=len(bueno))
            self.assertEqual(hay(), ["Dos", "Uno"], "se cortó")
            self.assertIn("incompleto", errores())
            da.update(cuerpo="<html>Inicia sesión</html>", largo=0)
            self.assertEqual(hay(), ["Dos", "Uno"], "no es un calendario")
            da.update(cuerpo="BEGIN:VCALENDAR\r\n" + uno.format("Uno") + "END:VCALENDAR\r\n")
            self.assertEqual((hay(), errores()), (["Uno"], ""), "uno borrado de verdad sí se va")
            s.shutdown()
            s.server_close()
            antes = cuentas.estado_cuentas()["google"]["fallos"].get("ical", 0)
            self.assertEqual(hay(), ["Uno"])
            self.assertEqual(cuentas.estado_cuentas()["google"]["fallos"].get("ical", 0), antes, "sin internet no es un fallo")
        finally:
            cuentas._poner_ical([])

    def test_reglas(self):
        for regla, dias in (("FREQ=MONTHLY;BYDAY=-1FR", ["27", "25", "29", "26"]), ("FREQ=MONTHLY;BYDAY=2TU;COUNT=13", ["08", "12"]),
                            ("FREQ=MONTHLY;BYMONTHDAY=15,-1;UNTIL=20270116", ["30", "15", "31", "15"]), ("FREQ=DAILY;INTERVAL=20;UNTIL=20270115", ["22", "12", "01"])):
            v = self.leer("UID:x", "SUMMARY:x", "DTSTART:20260106T100000", "RRULE:" + regla)
            self.assertEqual([x["start"]["dateTime"][8:10] for x in v][:len(dias)], dias, regla)
        self.assertEqual(len(self.leer("UID:x", "SUMMARY:Cumple", "DTSTART;VALUE=DATE:19900301", "RRULE:FREQ=YEARLY")), 1)
        self.assertEqual(len(self.leer("UID:x", "SUMMARY:Diario", "DTSTART:20000101T070000", "RRULE:FREQ=DAILY")), 396)
        self.assertEqual(len(self.leer("UID:x", "SUMMARY:Rara", "DTSTART:20261224T100000", "RRULE:FREQ=WEEKLY;BYDAY=XX")), 1)

    def test_varios_dias_y_duracion(self):
        v = self.leer("UID:x", "SUMMARY:Vacaciones\\, por fin", "DTSTART;VALUE=DATE:20261101", "DTEND;VALUE=DATE:20270105")[0]
        self.assertEqual((v["summary"], c.de_google_e(v)["hasta"]), ("Vacaciones, por fin", "2027-01-04"))
        v = c.de_google_e(self.leer("UID:x", "DTSTART:20261224T100000", "DURATION:PT1H30M")[0])
        self.assertEqual((v["hora"], v["fin"]), ("10:00", "11:30"))


if __name__ == "__main__":
    try:
        unittest.main(verbosity=0)
    finally:
        shutil.rmtree(T, ignore_errors=True)
