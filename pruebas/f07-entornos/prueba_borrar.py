# SPDX-License-Identifier: GPL-3.0-or-later
"""F7: borrar con carpetas y deshacer (vuelve lo que había dentro), lo que nunca va a la papelera, los horarios, y las
fechas y horas como se dicen. Todo en un HOME temporal, con una papelera suya."""
import datetime as dt
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
T = Path(tempfile.mkdtemp(prefix="aunori-f7-borrar-"))
os.environ.update({"HOME": str(T), "XDG_CONFIG_HOME": str(T / "config"), "XDG_CACHE_HOME": str(T / "cache"), "XDG_STATE_HOME": str(T / "state"),
                   "XDG_DATA_HOME": str(T / "data"), "XDG_RUNTIME_DIR": str(T / "run"), "AUNORI_SIN_SISTEMA": "1"})
os.environ.pop("HYPRLAND_INSTANCE_SIGNATURE", None)
sys.path.insert(0, str(REPO / "motor"))
from aunori import agenda, entornos, orden  # noqa: E402


def a_papelera(p: Path) -> bool:
    """Solo cosas de esta prueba, y a su propia papelera: sin gio y sin tocar la de la persona."""
    assert T in p.parents, p
    return not p.exists() or entornos._papelera_propia(p)


entornos._a_papelera = a_papelera


class Base(unittest.TestCase):
    def setUp(self):
        for d in ("config", "data", "state", "Escuela", "Tesis"):
            shutil.rmtree(T / d, ignore_errors=True)
        self.si("entorno", "crear", "escuela", "Escuela")
        for x in ("Física", "Química"):
            self.si("elemento", "agregar", "escuela", x)
        self.nota = T / "Escuela/Física/apunte.txt"
        self.nota.write_text("la clase de hoy")

    def si(self, *a):
        r, _ = orden.correr(list(a))
        self.assertTrue(r.ok, r.mensaje)
        return r

    def no(self, *a):
        r, _ = orden.correr(list(a))
        self.assertFalse(r.ok, f"{a} no debía pasar")
        return r.mensaje

    def el(self, nombre):
        return entornos.elemento(entornos.foto(), nombre)


class Borrar(Base):
    def test_un_elemento_y_deshacer(self):
        r = self.si("elemento", "quitar", "física", "--carpeta")
        self.assertFalse(self.nota.exists())
        self.si("accion", "deshacer", r.datos["registro"])
        self.assertEqual(self.nota.read_text(), "la clase de hoy")
        self.assertFalse(list((T / "data/Trash/info").glob("Física*")), "y ya no está en la papelera")

    def test_un_entorno_y_deshacer(self):
        r = self.si("entorno", "borrar", "escuela", "--carpetas")
        self.assertFalse((T / "Escuela").exists(), "sin nada de la persona, la del entorno también se va")
        self.si("accion", "deshacer", r.datos["registro"])
        self.assertEqual(self.nota.read_text(), "la clase de hoy")
        (T / "Escuela/suelto.pdf").write_text("x")
        self.si("entorno", "borrar", "escuela", "--carpetas")
        self.assertTrue((T / "Escuela/suelto.pdf").exists(), "con algo suyo dentro, se queda")

    def test_uno_nuevo_con_el_mismo_nombre_nace_vacio(self):
        self.si("elemento", "quitar", "física", "--carpeta")
        self.si("elemento", "agregar", "escuela", "Física")
        self.assertFalse(self.nota.exists())

    def test_lo_que_nunca_va_a_la_papelera(self):
        """Solo la función que decide: aquí nada se borra."""
        f = entornos.foto()
        for c in ("~", "/", str(T.parent), str(T / "Escuela")):
            self.assertRaises(ValueError, entornos._borrables, f, [{"carpeta": c}])
        self.assertEqual(entornos._borrables({"elementos": {"elementos": []}}, [{"carpeta": "~/a"}, {"carpeta": "~/a/b"}, {}]), [str(T / "a")])

    def test_una_carpeta_suya(self):
        (T / "Tesis").mkdir()
        self.si("elemento", "editar", "física", "carpeta", "Tesis")
        self.assertEqual(self.el("física")["carpeta"], str(T / "Tesis"), "desde la carpeta personal, no desde donde corra")


class Elementos(Base):
    def test_repetidos(self):
        self.no("elemento", "editar", "física", "nombre", "quimica")
        self.no("elemento", "editar", "física", "sigla", self.el("química")["sigla"])

    def test_en_pausa(self):
        self.si("elemento", "horario", "física", ",".join(f"{d} 8:00-9:30" for d in "lun mar mie jue vie sab dom".split()))
        self.assertEqual(len(agenda.dia([]).datos["clases"]), 1)
        self.si("entorno", "pausar", "escuela")
        self.assertEqual(agenda.dia([]).datos["clases"], [])
        self.no("grupo", "ir", "física")

    def test_horario(self):
        self.si("elemento", "horario", "física", "Miércoles 10 - 11:30, lun 8:00-9:30, lun 08:00-09:30, fri 6 pm-7:30 pm")
        self.assertEqual([(h["dia"], h["inicio"], h["fin"]) for h in self.el("física")["horario"]],
                         [(1, "08:00", "09:30"), (3, "10:00", "11:30"), (5, "18:00", "19:30")])
        for malo in ("lun 10:00-09:00", "lun 27:00-28:00", "xyz 8:00-9:00", "lun 8:00", "ma 8:00-9:00"):
            self.no("elemento", "horario", "física", malo)
        self.si("elemento", "horario", "física")
        self.assertEqual(self.el("física")["horario"], [])

    def test_calificacion_con_fecha_mala(self):
        self.no("elemento", "calificar", "física", "Parcial", "9", "2026-99-99")


class Decir(unittest.TestCase):
    def test_horas(self):
        for t, h in (("8", "08:00"), ("8:30", "08:30"), ("830", "08:30"), ("1830", "18:30"), ("8 pm", "20:00"), ("8:30 p. m.", "20:30"), ("12 am", "00:00"),
                     ("12pm", "12:00"), ("18h", "18:00"), ("18.30", "18:30"), ("", ""), ("0:05", "00:05")):
            self.assertEqual(agenda._hora(t), h, t)
        for t in ("24:00", "8:60", "13 pm", "0 am", "ocho", "8:5", "-1"):
            self.assertRaises(ValueError, agenda._hora, t)

    def test_fechas(self):
        hoy = dt.date.today()

        def en(n):
            return (hoy + dt.timedelta(days=n)).isoformat()
        for t, n in (("hoy", 0), ("Mañana", 1), ("tomorrow", 1), ("pasado mañana", 2)):
            self.assertEqual(agenda._fecha(t), en(n), t)
        for t, dia in (("viernes", 5), ("el lunes", 1), ("mié", 3), ("Sunday", 7), ("próximo jueves", 4)):
            f = dt.date.fromisoformat(agenda._fecha(t))
            self.assertTrue(f.isoweekday() == dia and 1 <= (f - hoy).days <= 7, t)
        self.assertEqual(agenda._fecha(str(hoy.day)), en(0))
        self.assertEqual(agenda._fecha("2030-02-28"), "2030-02-28")
        for t in ("25 dic", "25 de diciembre", "25/12", "December 25"):
            self.assertEqual(agenda._fecha(t)[5:], "12-25", t)
        for t in ("31/02", "nunca", "", "2026-13-01", "45"):
            self.assertRaises(ValueError, agenda._fecha, t)

    def test_eventos(self):
        r, _ = orden.correr(["agenda", "agregar", "Fiesta", "mañana", "10 pm", "2 am"])
        self.assertTrue(r.ok, r.mensaje)
        ev = agenda._leer()["eventos"][-1]
        self.assertEqual((ev["hora"], ev["fin"]), ("22:00", "02:00"))
        r, _ = orden.correr(["agenda", "editar", ev["id"], "titulo=Fiesta de Ana", "hora=21:00", "fecha=25 dic"])
        self.assertTrue(r.ok, r.mensaje)
        ev = agenda._leer()["eventos"][-1]
        self.assertEqual((ev["titulo"], ev["hora"], ev["fin"], ev["fecha"][5:]), ("Fiesta de Ana", "21:00", "01:00", "12-25"))
        for malo in (["hora=9", "fin=9"], ["fin=9", "hora=-"], ["titulo="], ["color=rojo"]):
            self.assertFalse(orden.correr(["agenda", "editar", ev["id"], *malo])[0].ok, malo)


class Fechas(unittest.TestCase):
    def test_en_ingles_el_mes_va_antes(self):
        hoy = dt.date.today()
        for t in ("jan 11", "Jan 11", "january 11th", "11 jan", "11 January", "enero 11", "11 de enero"):
            d = dt.date.fromisoformat(agenda._fecha(t))
            self.assertEqual((d.month, d.day, d >= hoy), (1, 11, True), t)


class Vacaciones(Base):
    def test_sin_clases_hasta_el_regreso(self):
        from aunori import recordatorios
        hoy = dt.date.today()
        dia = lambda n: (hoy + dt.timedelta(days=n))  # noqa: E731
        self.si("elemento", "horario", "fisica", ",".join(f"{d} 08:00-09:00" for d in ("lun", "mar", "mie", "jue", "vie", "sab", "dom")))
        clases = lambda n: agenda.dia([dia(n).isoformat()]).datos["clases"]  # noqa: E731

        def avisos(n):
            ahora = dt.datetime.combine(dia(n), dt.time(6))
            return [x for x in recordatorios.calcular(ahora, {}, {}, recordatorios._elementos(), recordatorios.config(), {}, 4) if x["clave"].startswith("cl:")]
        self.assertTrue(clases(0) and clases(9) and avisos(0))
        self.si("entorno", "editar", "escuela", "epoca", "vacaciones " + dia(8).isoformat())
        self.assertFalse(clases(0) or clases(7) or avisos(0) or avisos(7), "nada mientras tanto")
        self.assertTrue(clases(8) and avisos(8), "vuelven solas ese día")
        self.si("entorno", "editar", "escuela", "epoca", "vacaciones")
        self.assertFalse(clases(0) or clases(300), "sin fecha, hasta que lo quite")
        self.si("entorno", "editar", "escuela", "epoca", "-")
        self.assertTrue(clases(0))
        self.no("entorno", "editar", "escuela", "epoca", "vacaciones hoy")
        self.no("entorno", "editar", "escuela", "epoca", "verano")


if __name__ == "__main__":
    try:
        unittest.main(verbosity=0)
    finally:
        shutil.rmtree(T, ignore_errors=True)
