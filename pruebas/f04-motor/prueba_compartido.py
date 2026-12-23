# SPDX-License-Identifier: GPL-3.0-or-later
"""Archivos que varios escriben a la vez (motor/aunori/compartido.py): nadie borra lo que otro acaba de guardar.
Todo en un HOME temporal, sin red."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
T = Path(tempfile.mkdtemp(prefix="aunori-f4-compartido-"))
os.environ.update({"HOME": str(T), "XDG_CONFIG_HOME": str(T / "config"), "XDG_CACHE_HOME": str(T / "cache"), "XDG_STATE_HOME": str(T / "state"),
                   "XDG_DATA_HOME": str(T / "data"), "XDG_RUNTIME_DIR": str(T / "run"), "AUNORI_SIN_SISTEMA": "1"})
os.environ.pop("HYPRLAND_INSTANCE_SIGNATURE", None)
(T / "run").mkdir()
sys.path.insert(0, str(REPO / "motor"))

from aunori import compartido, conciliar, cuentas, datos, sincronizar  # noqa: E402

AUNORI = str(REPO / "motor/bin/aunori")


def a_la_vez(*ordenes):
    ps = [subprocess.Popen([AUNORI, *o, "--json"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for o in ordenes]
    return [json.loads(p.communicate(timeout=30)[0]) for p in ps]


def con_tareas(*textos):
    datos.cargar("tareas")
    datos.guardar("tareas", {"version": 1, "tareas": [{"id": t * 4, "texto": t, "hecha": False, "fecha": ""} for t in textos]})


class Juntar(unittest.TestCase):
    def test_cada_quien_lo_suyo(self):
        j = compartido.juntar
        self.assertEqual(j({"a": 1, "b": 1}, {"a": 2, "b": 1}, {"a": 1, "b": 3, "c": 4}), {"a": 2, "b": 3, "c": 4})
        self.assertEqual(j({"a": 1}, {"a": 2}, {"a": 3}), {"a": 2}, "lo mismo de dos maneras: gana lo mío")
        self.assertEqual(j({"a": 1, "b": 1}, {"b": 1}, {"a": 1, "b": 2}), {"b": 2}, "lo que quité sigue quitado")
        self.assertEqual(j({"x": {"a": 1, "b": 1}}, {"x": {"a": 2, "b": 1}}, {"x": {"a": 1, "b": 2}}), {"x": {"a": 2, "b": 2}})

    def test_listas(self):
        j, x = compartido.juntar, lambda i, **k: {"id": i, **k}
        base = [x("a", t=1), x("b", t=1), x("c", t=1)]
        self.assertEqual(j(base, base + [x("d")], base + [x("e")]), [*base, x("d"), x("e")])
        self.assertEqual(j(base, base[1:], [x("a", t=1), x("b", t=2), x("c", t=1)]), [x("b", t=2), x("c", t=1)])
        self.assertEqual(j(base, [x("c", t=1), x("b", t=1), x("a", t=1)], [x("a", t=9), *base[1:]]), [x("c", t=1), x("b", t=1), x("a", t=9)], "mi orden, su cambio")
        self.assertEqual(j(base, [x("a", t=9), *base[1:]], [x("c", t=1), x("b", t=1), x("a", t=1)]), [x("c", t=1), x("b", t=1), x("a", t=9)], "su orden, mi cambio")
        self.assertEqual(j(["a", "b"], ["a", "b", "c"], ["b"]), ["b", "c"])
        self.assertEqual(j([1, 1], [1, 1, 2], [1]), [1, 1, 2], "con repetidos queda lo mío")


class Deshacer(unittest.TestCase):
    """El registro guarda solo lo que cambió, y Deshacer toca solo eso."""
    def test_diferencia(self):
        x = lambda i, **k: {"id": i, **k}  # noqa: E731
        antes = {"v": 1, "l": [x("a"), x("b", n=1), x("c"), x("d")]}
        for ahora in ({"v": 1, "l": [x("a"), x("b", n=2), x("c"), x("d")]}, {"v": 1, "l": [x("a"), x("b", n=1), x("d")]}, {"v": 1, "l": []},
                      {"v": 2, "l": [x("a"), x("b", n=1), x("z"), x("c"), x("d")]}, {"v": 1, "l": [x("d"), x("c"), x("b", n=1), x("a")]}, {"l": antes["l"]}):
            a, b = compartido.diferencia(antes, ahora)
            self.assertEqual(compartido.juntar(b, a, ahora), antes, ahora)
            self.assertFalse(compartido.chocan(b, a, ahora))
        a, b = compartido.diferencia(antes, {"v": 1, "l": [x("a"), x("b", n=1), x("d")]})
        self.assertEqual((a, b), ({"l": [x("b", n=1), x("c")]}, {"l": [x("b", n=1)]}), "lo que se fue y su vecino")
        self.assertEqual(compartido.juntar(b, a, {"v": 1, "l": [x("n"), x("b", n=5), x("d"), x("e")]})["l"], [x("n"), x("b", n=5), x("c"), x("d"), x("e")])

    def test_una_de_en_medio(self):
        con_tareas("a", "b", "c")
        r = [a_la_vez(o)[0] for o in (("tareas", "borrar", "aaaa"), ("tareas", "editar", "bbbb", "texto", "otra"), ("tareas", "agregar", "nueva"))]
        self.assertLess(len(json.dumps(r[0]["datos"])), 700)
        self.assertTrue(a_la_vez(("accion", "deshacer", r[0]["datos"]["registro"]))[0]["ok"])
        self.assertEqual(sorted(x["texto"] for x in datos.cargar("tareas")[0]["tareas"]), ["a", "c", "nueva", "otra"])
        a_la_vez(("tareas", "editar", "bbbb", "texto", "y otra"))
        r = a_la_vez(("accion", "deshacer", r[1]["datos"]["registro"]))[0]
        self.assertFalse(r["ok"], "eso mismo ya cambió después")


class ALaVez(unittest.TestCase):
    def test_ordenes_a_la_vez(self):
        con_tareas()
        r = a_la_vez(*[("tareas", "agregar", f"tarea {i}") for i in range(12)],
                     *[("apariencia", "boton", b, "no") for b in ("rendimiento", "atajos", "portapapeles", "apagado")],
                     ("fecha", "formato", "grados", "f"), ("fecha", "formato", "semana", "domingo"))
        self.assertEqual([x["mensaje"] for x in r if not x["ok"]], [])
        self.assertEqual(len(datos.cargar("tareas")[0]["tareas"]), 12)
        aj = datos.cargar("ajustes")[0]
        self.assertFalse(any(aj["apariencia"]["botones"][b] for b in ("rendimiento", "atajos", "portapapeles", "apagado")))
        self.assertEqual((aj["fecha"]["grados"], aj["fecha"]["semana"]), ("f", "domingo"))

    def test_lo_que_tarda_no_pisa(self):
        """Un servicio lee, tarda, y guarda; entre tanto la persona cambió otra cosa."""
        lento, _ = datos.cargar("ajustes")
        a_la_vez(("fecha", "formato", "24h", "no"))
        lento["apariencia"]["transparencia"] = 11
        datos.guardar("ajustes", lento)
        self.assertEqual(datos.cargar("ajustes")[0]["apariencia"]["transparencia"], 11)
        self.assertIs(datos.cargar("ajustes")[0]["fecha"]["24h"], False)

    def test_un_turno_que_no_termina_no_para_a_nadie(self):
        listo = threading.Event()

        def acapara():
            with compartido.cerrado("turno.lock", 1):
                listo.set()
                time.sleep(4)
        threading.Thread(target=acapara, daemon=True).start()
        listo.wait(2)
        t = time.monotonic()
        r = a_la_vez(("tareas", "agregar", "con prisa"))[0]
        self.assertTrue(r["ok"], r["mensaje"])
        self.assertLess(time.monotonic() - t, 3.6)

    def test_deshacer_despues_de_otra(self):
        r = a_la_vez(("apariencia", "transparencia", "20"))[0]
        self.assertTrue(r["ok"], r["mensaje"])
        a_la_vez(("tareas", "agregar", "otra cosa"))
        r = a_la_vez(("accion", "deshacer", r["datos"]["registro"]))[0]
        self.assertTrue(r["ok"], r["mensaje"])


class Google(unittest.TestCase):
    def setUp(self):
        f = T / "config/aunori/cuentas.json"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps({"version": 1, "google": {"conectada": True, "servicios": {"tasks": True, "drive": True}}, "ical": []}))
        self.antes = (conciliar.conciliar_tareas, sincronizar.GoogleTareas, sincronizar._avisar)
        sincronizar.GoogleTareas = lambda: None
        sincronizar._avisar = lambda *a, **k: None

    def tearDown(self):
        conciliar.conciliar_tareas, sincronizar.GoogleTareas, sincronizar._avisar = self.antes

    def vuelta(self, entre_tanto):
        def concilia(local, base, remoto, nombres, subir_nuevas, borradas):
            nuevo = json.loads(json.dumps(local))
            for x in nuevo["tareas"]:
                x["google"] = "g-" + x["id"]
            nuevo["tareas"].append({"id": "deltelefono", "texto": "desde el teléfono", "hecha": False, "fecha": "", "google": "g9"})
            entre_tanto()
            return nuevo, {"hay": "base"}, {"conflictos": 0, "pendientes_subir": 0, "devueltas": 0}
        conciliar.conciliar_tareas = concilia
        return sincronizar.vuelta(solo=("tasks",))

    def test_lo_que_cambia_a_media_vuelta(self):
        con_tareas("a", "b")

        def yo():
            for r in a_la_vez(("tareas", "hecha", "aaaa")) + a_la_vez(("tareas", "borrar", "bbbb")) + a_la_vez(("tareas", "agregar", "tres")) + a_la_vez(("cuentas", "servicio", "drive", "no")):
                self.assertTrue(r["ok"], r["mensaje"])
        r = self.vuelta(yo)
        self.assertTrue(r.ok, r.mensaje)
        t = {x["texto"]: x for x in datos.cargar("tareas")[0]["tareas"]}
        self.assertEqual(set(t), {"a", "tres", "desde el teléfono"})
        self.assertTrue(t["a"]["hecha"])
        self.assertEqual(t["a"]["google"], "g-aaaa", "y se queda con lo que dijo Google")
        self.assertFalse(cuentas.estado_cuentas()["google"]["servicios"]["drive"], "el servicio apagado sigue apagado")
        self.assertTrue(cuentas.estado_cuentas()["google"]["ultima"])
        self.assertTrue(sincronizar._cambio_en_vuelta, "y lo mío se sube en la siguiente, sin esperar 15 minutos")

    def test_desconectar_a_media_vuelta(self):
        con_tareas("a")
        sincronizar._ruta_estado().unlink(missing_ok=True)

        def yo():
            d = cuentas.estado_cuentas()
            d["google"]["conectada"] = False
            cuentas.guardar_cuentas(d)
        self.vuelta(yo)
        self.assertFalse(cuentas.estado_cuentas()["google"]["conectada"])
        self.assertEqual(len(datos.cargar("tareas")[0]["tareas"]), 1, "no baja nada más")
        self.assertFalse(sincronizar._ruta_estado().exists(), "ni guarda la base: al volver a conectar, lo que falte aquí no se borra allá")


if __name__ == "__main__":
    try:
        unittest.main(verbosity=0)
    finally:
        shutil.rmtree(T, ignore_errors=True)
