# SPDX-License-Identifier: GPL-3.0-or-later
"""F10: lo que Inicio enseña (09 §2.4): el acomodo sin huecos y su rejilla, el pronóstico y sus grados, lo último que se
tocó y el formato del país en una instalación nueva. Todo en un HOME temporal, sin red."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace

REPO = Path(__file__).resolve().parents[2]
T = Path(tempfile.mkdtemp(prefix="aunori-f10-inicio-"))
os.environ.update({"HOME": str(T), "XDG_CONFIG_HOME": str(T / "config"), "XDG_CACHE_HOME": str(T / "cache"), "XDG_STATE_HOME": str(T / "state"),
                   "XDG_DATA_HOME": str(T / "data"), "XDG_RUNTIME_DIR": str(T / "run"), "AUNORI_SIN_SISTEMA": "1"})
(T / "run").mkdir()
sys.path.insert(0, str(REPO / "motor"))

from aunori import archivos, clima, preferencias  # noqa: E402

QML = '''import QtQuick
import "%s" as C
QtObject {
    property Timer fin: Timer { interval: 1; running: true; onTriggered: { console.log("SALE" + JSON.stringify(%s)); Qt.quit() } }
}
'''


def js(expresion: str, archivo: str = "encaje.js"):
    f = T / "prueba.qml"
    f.write_text(QML % (REPO / "shell/comun" / archivo, expresion), encoding="utf-8")
    exe = shutil.which("qml6") or "/usr/lib/qt6/bin/qml"
    r = subprocess.run([exe, str(f)], env={**os.environ, "QT_QPA_PLATFORM": "offscreen", "QT_FORCE_STDERR_LOGGING": "1"}, capture_output=True, text=True, timeout=20)
    linea = next((x for x in (r.stderr + r.stdout).splitlines() if "SALE" in x), "")
    if not linea:
        raise AssertionError((r.stderr + r.stdout)[-400:])
    return json.loads(linea.split("SALE", 1)[1])


class Horas(unittest.TestCase):
    def test_la_interfaz_y_el_motor_entienden_lo_mismo(self):
        from aunori import agenda
        dichos = ["8", "08", "8:30", "830", "1830", "8 pm", "8pm", "8 p.m.", "8:30 p. m.", "12 am", "12 pm", "12:15 a", "13 pm", "0 am", "18h", "18 hrs", "18h30",
                  "24", "25:00", "8:60", "8.30", " 9 ", "", "nada", "8 de la noche", "-1", "888", "0", "23:59"]

        def motor(t):
            try:
                return agenda._hora(t)
            except ValueError:
                return ""
        self.assertEqual(js("%s.map(C.leer)" % json.dumps(dichos), "horas.js"), [motor(t) for t in dichos])
        self.assertEqual([motor(t) for t in ("8 pm", "12 am", "1830", "13 pm")], ["20:00", "00:00", "18:30", ""])


class Claridad(unittest.TestCase):
    """El vidrio que flota toma cuerpo solo si detrás hay algo claro (03 §5.1)."""
    def test_la_muestra_manda_lo_claro(self):
        def ppm(*tonos):
            return list(b"P6\n%d 1\n255\n" % len(tonos)) + [t for x in tonos for t in (x, x, x)]
        casos = [ppm(*[20] * 10), ppm(*[20] * 5, *[250] * 5), ppm(10, 10, 10, 10), ppm(*[255] * 6), []]
        self.assertEqual([round(x, 2) for x in js("%s.map(C.leer)" % json.dumps(casos), "claridad.js")], [0.08, 0.98, 0.04, 1, 0])

    def test_sobre_blanco_se_lee_en_todas_las_paletas_y_sobre_lo_oscuro_nada_cambia(self):
        sys.path.insert(0, str(REPO / "tema"))
        from color import contraste
        pal = [p[k] for p in json.loads((REPO / "tema/paletas/fuente.json").read_text(encoding="utf-8"))["paisajes"].values()
               for k in p if isinstance(p[k], dict) and "vidrio_elevado" in p[k]]
        self.assertGreaterEqual(len(pal), 5)

        def rgb(h):
            return [int(h[i:i + 2], 16) for i in (1, 3, 5)]
        propios = [sum(a * b for a, b in zip((.2126, .7152, .0722), rgb(p["vidrio_elevado"]))) / 255 for p in pal]
        cuerpos = js("%s.map(p => [C.cuerpo(0.96, p), C.cuerpo(0.6, p), C.cuerpo(0.3, p)])" % json.dumps(propios), "claridad.js")
        for p, (blanco, gris, oscuro) in zip(pal, cuerpos):
            self.assertEqual(oscuro, 0)
            self.assertLess(gris, blanco)
            self.assertLessEqual(blanco, 0.92)                    # sigue siendo vidrio
            for claro, a in ((0.96, blanco), (0.6, gris)):
                # el relleno sobre lo de detrás, y encima el velo lechoso (0.05)
                mezcla = [((c * a + 255 * claro * 0.96 * (1 - a)) * 0.95 + 255 * 0.05) for c in rgb(p["vidrio_elevado"])]
                self.assertGreaterEqual(contraste(p["texto_secundario"], "#%02x%02x%02x" % tuple(round(c) for c in mezcla)), 3.0, p)


class Encaje(unittest.TestCase):
    def test_sin_huecos_ni_encimados(self):
        cajas = [(342, 88), (342, 192), (342, 300), (342, 180), (522, 340), (342, 90), (253, 120), (253, 60), (342, 500)]
        for ancho in (342, 700, 1058, 1416):
            r = js("C.encajar(%s, %d, 16)" % (json.dumps([{"w": w, "h": h} for w, h in cajas]), ancho))
            puestas = [(s["x"], s["y"], min(w, ancho), h) for s, (w, h) in zip(r["sitios"], cajas)]
            for i, a in enumerate(puestas):
                self.assertLessEqual(a[0] + a[2], ancho + 1, "ninguna se sale")
                for b in puestas[i + 1:]:
                    junto = a[0] < b[0] + b[2] + 15 and b[0] < a[0] + a[2] + 15 and a[1] < b[1] + b[3] + 15 and b[1] < a[1] + a[3] + 15
                    self.assertFalse(junto, f"{a} y {b} se enciman en {ancho}")
            self.assertEqual(r["alto"], max(y + h for _, y, _, h in puestas))
        # la cuarta sube bajo la más baja de la primera fila, no a una fila nueva
        r = js("C.encajar([{w:342,h:88},{w:342,h:192},{w:342,h:300},{w:342,h:180}], 1058, 16)")
        self.assertEqual(r["sitios"][3], {"x": 0, "y": 104})

    def test_la_rejilla_cuadra(self):
        for disponible, tam, columnas in ((1120, 8, 3), (1760, 8, 4), (1760, 2, 3), (3280, 30, 5), (900, 8, 2), (420, 8, 1)):
            r = js('C.rejilla(%d, 342, 16, %s)' % (disponible, json.dumps(["m"] * tam)))
            self.assertEqual(r["columnas"], columnas, f"{disponible} con {tam}")
            self.assertLessEqual(r["ancho"], disponible)
            self.assertLessEqual(r["g"], r["ancho"])
            self.assertLessEqual(r["m"] * columnas + 16 * (columnas - 1), r["ancho"] + 1)
        r = js('C.rejilla(1120, 342, 16, ["m", "m", "m"])')      # 3 medianas = 4 chicas = 2 grandes
        for cuantas, t in ((3, "m"), (4, "p"), (2, "g")):
            self.assertLessEqual(abs(r[t] * cuantas + 16 * (cuantas - 1) - r["ancho"]), 4, t)
        r = js('C.rejilla(900, 342, 16, ["m", "g", "p"])')       # un monitor en vertical: la grande llena la fila
        self.assertEqual((r["columnas"], r["g"], r["p"]), (2, r["ancho"], r["m"]))


class Clima(unittest.TestCase):
    def setUp(self):
        self.grados = lambda g: setattr(preferencias, "seccion", lambda _: {"grados": g})
        self.antes = preferencias.seccion

    def tearDown(self):
        preferencias.seccion = self.antes

    def test_pronostico(self):
        r = {"utc_offset_seconds": -21600,
             "hourly": {"time": ["2027-03-01T14:00", "2027-03-01T15:00", "2027-03-01T16:00"], "temperature_2m": [21.4, None, 19.0],
                        "weather_code": [0, 1, 95], "precipitation_probability": [0, 5, None], "is_day": [1, 1, 0]},
             "daily": {"time": ["2027-03-01", "2027-03-02"], "temperature_2m_max": [25.1, 24.0], "temperature_2m_min": [11.0], "weather_code": [61, 0],
                       "precipitation_probability_max": [80, 0]}}
        p = clima._pronostico(r)
        self.assertEqual([h["hora"] for h in p["horas"]], ["2027-03-01T14:00-06:00", "2027-03-01T16:00-06:00"], "con la zona de la ciudad, y sin la hora sin dato")
        self.assertEqual((p["horas"][1]["lluvia"], p["horas"][1]["dia"], p["horas"][1]["cielo"]), (0, False, "tormenta"))
        self.assertEqual([d["fecha"] for d in p["dias"]], ["2027-03-01"], "un día a medias no se enseña")
        self.assertEqual(clima._pronostico({}), {"horas": [], "dias": []})

    def test_grados(self):
        self.grados("c")
        self.assertEqual((clima.en_grados(21.4), clima.unidad(), clima._dicho({"temperatura": 0})), (21, "°C", "0 °C"))
        self.grados("f")
        self.assertEqual((clima.en_grados(21.4), clima.unidad(), clima._dicho({})), (71, "°F", "—"))


class Recientes(unittest.TestCase):
    def test_lo_ultimo(self):
        r, ahora = T / "Cosas", time.time()
        for i, n in enumerate(("Mate/tarea.pdf", "nota.md", "Mate/.oculto", "Mate/node_modules/a.js", "Mate/CONTEXTO Mate.md", "a medias.part", "Mate/vieja.txt")):
            f = r / n
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text("x")
            os.utime(f, (ahora - i * 100, ahora - i * 100))
        (r / "enlace").symlink_to("/usr")
        x = archivos.ultimos([r], 5)
        self.assertEqual([y["nombre"] for y in x], ["tarea.pdf", "nota.md", "vieja.txt"])
        self.assertEqual([y["donde"] for y in x], ["Mate", "", "Mate"])
        self.assertEqual(len(archivos.ultimos([r, r / "Mate"], 5)), 3, "la carpeta de un elemento dentro de la del entorno no se cuenta dos veces")
        self.assertEqual(archivos.ultimos([T / "no-existe"], 5), [])

    def test_una_carpeta_enorme_no_se_come_el_tiempo(self):
        r = T / "Enorme"
        for i in range(40):
            (r / f"d{i}").mkdir(parents=True)
            for k in range(200):
                (r / f"d{i}" / f"f{k}").touch()
        (r / "lo de arriba.txt").touch()
        t = time.monotonic()
        x = archivos.ultimos([r], 3)
        self.assertLess(time.monotonic() - t, 1.5)
        self.assertEqual(len(x), 3)


class Region(unittest.TestCase):
    def probar(self, sale, aj=None):
        dicho, antes = {}, (preferencias.ejecutar, preferencias._guardar, preferencias._aj)
        preferencias.ejecutar = lambda *a, **k: SimpleNamespace(stdout=sale)
        preferencias._guardar = lambda s, v: dicho.update({s: v})
        preferencias._aj = lambda: aj or {}
        try:
            preferencias.segun_region()
        finally:
            preferencias.ejecutar, preferencias._guardar, preferencias._aj = antes
        return dicho.get("fecha")

    def test_como_en_su_pais(self):
        eu = 'first_weekday=1\nmeasurement=2\nt_fmt="%r"\n'
        self.assertEqual(self.probar(eu), {"24h": False, "semana": "domingo", "grados": "f"})
        self.assertEqual(self.probar('first_weekday=1\nmeasurement=1\nt_fmt="%T"\n'), {"24h": True, "semana": "domingo", "grados": "c"})
        self.assertIsNone(self.probar('first_weekday=2\nmeasurement=1\nt_fmt="%T"\n'), "lo de fábrica no se escribe")
        self.assertIsNone(self.probar(eu, {"primer_uso": {"hecho": True}}), "a quien ya usa Aunori no se le cambia nada")
        self.assertIsNone(self.probar(eu, {"fecha": {"24h": True}}))


if __name__ == "__main__":
    try:
        unittest.main(verbosity=0)
    finally:
        shutil.rmtree(T, ignore_errors=True)
