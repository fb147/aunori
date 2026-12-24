#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""El brillo de cada pantalla (05 §4) con un ddcutil de mentira: el monitor que obedece, el que contesta y no obedece, el
que tarda en volver a contestar y el que no contesta. Nada llega a una pantalla de verdad."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
T = Path(tempfile.mkdtemp(prefix="aunori-brillo-"))
for k, d in (("HOME", "h"), ("XDG_RUNTIME_DIR", "r"), ("XDG_STATE_HOME", "s"), ("XDG_CONFIG_HOME", "c")):
    (T / d).mkdir()
    os.environ[k] = str(T / d)
os.environ["AUNORI_SIN_SISTEMA"] = "1"
sys.path.insert(0, str(RAIZ / "motor"))
BIN = T / "bin"
BIN.mkdir()
FALSO = T / "monitor.json"
(BIN / "ddcutil").write_text(f"""#!/usr/bin/env python3
import json, sys
p = "{FALSO}"; e = json.load(open(p)); a = sys.argv[1:]; e["log"].append(a)
sale, rc = "", 0
if "detect" in a:
    sale = "Display 1\\n   I2C bus:          /dev/i2c-7\\n   DRM connector:    card0-HDMI-A-9\\n\\nInvalid display\\n   I2C bus:  /dev/i2c-8\\n   DRM connector:    card0-eDP-9\\n"
elif "getvcp" in a:
    if e["callado"] > 0:
        e["callado"] -= 1; sale = "VCP 10 ERR"
    else:
        sale = f"VCP 10 C {{e['valor']}} {{e['tope']}}"
elif "setvcp" in a:
    if e["obedece"]:
        e["valor"] = int(a[-1]); e["callado"] = e["tarda"]
json.dump(e, open(p, "w")); print(sale); sys.exit(rc)
""")
(BIN / "brightnessctl").write_text(f"""#!/bin/sh
[ -f "{T}/luz" ] || exit 1
case "$*" in *set*) for x; do :; done; echo "${{x%\\%}}" > "{T}/luz";; esac
echo "panel,backlight,1,$(cat "{T}/luz")%,100"
""")
for x in BIN.iterdir():
    x.chmod(0o755)
os.environ["PATH"] = f"{BIN}:{os.environ['PATH']}"

from aunori import brillo, equipo  # noqa: E402

LAPTOP = {"name": "eDP-9", "width": 1920, "height": 1200, "x": 0, "y": 0, "scale": 1, "refreshRate": 60, "focused": True, "disabled": False}
OTRO = {"name": "HDMI-A-9", "make": "Acme", "model": "M27", "width": 1920, "height": 1080, "x": 1920, "y": 0, "scale": 1, "refreshRate": 60,
        "focused": False, "disabled": False}


class Brillo(unittest.TestCase):
    def setUp(self) -> None:
        brillo.DRM = T / f"drm-{self._testMethodName}"
        for n, e in (("card0-eDP-9", b"laptop"), ("card0-HDMI-A-9", self._testMethodName.encode())):
            (brillo.DRM / n).mkdir(parents=True)
            (brillo.DRM / n / "status").write_text("connected\n")
            (brillo.DRM / n / "edid").write_bytes(e)
        (T / "luz").write_text("50")
        self.pantallas = [dict(LAPTOP), dict(OTRO)]
        equipo._monitores = lambda: self.pantallas
        self.pon()

    def pon(self, **k) -> None:
        FALSO.write_text(json.dumps({"valor": 40, "tope": 100, "obedece": True, "callado": 0, "tarda": 0, "log": [], **k}))

    @property
    def m(self) -> dict:
        return json.loads(FALSO.read_text())

    def test_sin_el_escritorio_queda_la_laptop(self) -> None:
        self.pantallas = []                                   # Hyprland no contesta (una consola, el arranque)
        self.assertEqual((brillo.cual()["valor"], brillo.cual()["canal"]), (50, None))
        (T / "luz").unlink()                                  # y un equipo sin luz regulable lo sigue diciendo
        self.assertRaises(ValueError, brillo.cual)
        (T / "luz").write_text("50")
        self.pantallas = [dict(LAPTOP, disabled=True), dict(OTRO)]      # apagada: no es la que se ve
        self.pon(obedece=False)
        self.assertRaises(ValueError, brillo.cual)

    def test_obedece_y_queda_como_estaba(self) -> None:
        l = brillo.todas()
        self.assertEqual([(x["pantalla"], x["valor"], x["canal"]) for x in l], [("eDP-9", 50, None), ("HDMI-A-9", 40, 7)])
        self.assertEqual(self.m["valor"], 40)

    def test_no_obedece_no_se_ofrece(self) -> None:
        self.pon(obedece=False)
        t = []
        self.assertEqual([x["pantalla"] for x in brillo.todas(tercos=t)], ["eDP-9"])
        self.assertEqual([x["pantalla"] for x in t], ["HDMI-A-9"])
        with self.assertRaisesRegex(ValueError, "DDC/CI"):
            brillo.cual("HDMI-A-9")
        n = sum("setvcp" in a for a in self.m["log"])
        brillo.todas()                                     # no lo vuelve a mover en cada vuelta
        self.assertEqual(sum("setvcp" in a for a in self.m["log"]), n)
        self.pon()                                         # ya lo cambió en su menú: Ajustes vuelve a probar
        self.assertEqual(len(brillo.todas(probar=True)), 2)

    def test_tarda_en_contestar(self) -> None:
        self.pon(tarda=2)
        self.assertEqual(len(brillo.todas()), 2)
        brillo.poner("HDMI-A-9", 70)
        self.assertEqual(brillo.leer("HDMI-A-9"), 70)

    def test_otro_tope(self) -> None:
        self.pon(valor=20, tope=50)
        self.assertEqual(brillo.todas()[1]["valor"], 40)
        brillo.poner("HDMI-A-9", 100)
        self.assertEqual(self.m["valor"], 50)

    def test_no_contesta(self) -> None:
        self.pon(callado=99)
        self.assertEqual([x["pantalla"] for x in brillo.todas()], ["eDP-9"])

    def test_el_canal_de_displayport_no_despierta_otra_grafica(self) -> None:
        (brillo.DRM / "card0-HDMI-A-9" / "i2c-9").mkdir()
        self.assertEqual(brillo.todas()[1]["canal"], 9)
        self.assertFalse(any("detect" in a for a in self.m["log"]))

    def test_la_orden_va_a_la_del_foco(self) -> None:
        v = equipo._validar_brillo(["+10"])
        self.assertEqual((v["pantalla"], v["valor"]), ("", 60))
        self.pantallas[0]["focused"], self.pantallas[1]["focused"] = False, True
        v = equipo._validar_brillo(["+10"])
        self.assertEqual((v["pantalla"], v["valor"]), ("HDMI-A-9", 50))
        v = equipo._validar_brillo(["laptop", "30%"])
        self.assertEqual((v["pantalla"], v["valor"]), ("", 30))
        equipo._poner_brillo(35)                            # así se anotaba antes: deshacerlo sigue sirviendo
        self.assertEqual((T / "luz").read_text().strip(), "35")

    def test_de_escritorio_sin_nada(self) -> None:
        (T / "luz").unlink()
        self.pantallas = [dict(OTRO, focused=True)]
        self.pon(callado=99)
        self.assertEqual(brillo.todas(), [])
        with self.assertRaises(ValueError):
            equipo._validar_brillo(["50"])


class Horas(unittest.TestCase):
    def test_horarios(self) -> None:
        self.assertEqual(equipo._validar_horario(["9 pm-7 am"]), {"horario": "fijo", "desde": "21:00", "hasta": "07:00"})
        self.assertEqual(equipo._validar_nm_horario(["23:00-7"]), {"horario": "23:00-07:00"})
        for malo in ("25:99-26:00", "21:00-21:00", "21:00"):
            with self.assertRaises(ValueError, msg=malo):
                equipo._validar_horario([malo])
            with self.assertRaises(ValueError, msg=malo):
                equipo._validar_nm_horario([malo])
        for malo in ("25:99", "", "0min"):
            with self.assertRaisesRegex(ValueError, "23:30", msg=malo):
                equipo._hasta(malo)
        self.assertTrue(equipo._hasta("8 pm").endswith("T20:00"))


class Giro(unittest.TestCase):
    def test_vertical_se_acomoda(self) -> None:
        self.assertEqual([equipo._leer_giro(x, OTRO) for x in ("vertical", "horizontal", "180", "270 grados", "al revés", "girar")],
                         ["90", "0", "180", "270", "180", "90"])
        with self.assertRaises(ValueError):
            equipo._leer_giro("45", OTRO)
        g = equipo._como_quedara(OTRO, "1920x1080@60.00", 1, 90)
        self.assertEqual(equipo._logico(g), (1080, 1920))
        self.assertEqual(equipo._posicion("izquierda", LAPTOP, g), (-1080, 0))
        self.assertIn("transform = 1", equipo._regla("X", "1920x1080@60.00", "0x0", 1, 90))

    def test_detectar_no_olvida_lo_elegido(self) -> None:
        from aunori import datos, hypr
        elegido = {"nombre": "HDMI-A-9", "interna": False, "modo": "1920x1080@60.0", "escala": 1, "posicion": "-1080x0", "giro": 90, "lado": "izquierda", "principal": True}
        datos.guardar("pantallas", {"version": 1, "pantallas": [dict(elegido)]})
        viejo, hypr.ejecutar = hypr.ejecutar, lambda *a, **k: type("R", (), {"stdout": json.dumps([LAPTOP, OTRO]), "returncode": 0})()
        os.environ["HYPRLAND_INSTANCE_SIGNATURE"] = "x"
        try:
            hypr.pantallas_detectar()
        finally:
            hypr.ejecutar = viejo
        ps = {p["nombre"]: p for p in datos.cargar("pantallas")[0]["pantallas"]}
        self.assertEqual(ps["HDMI-A-9"], elegido)
        self.assertFalse(ps["eDP-9"]["principal"])

    def test_la_de_la_laptop_con_otro_conector(self) -> None:
        from aunori import hypr
        ed = lambda n, **k: {"nombre": n, "interna": True, "modo": "1920x1200@60.0", "posicion": "0x0", **k}
        otra = {"nombre": "HDMI-A-9", "interna": False, "escala": 1}
        una = hypr._una_por_pantalla
        # con otro nombre: es la misma, con todo lo suyo
        self.assertEqual(una([ed("eDP-7", escala=2, principal=True), otra], ["HDMI-A-9", "eDP-9"]),
                         {"eDP-9": ed("eDP-9", escala=2, principal=True), "HDMI-A-9": otra})
        # guardada dos veces: vale la que está en uso, y sigue siendo la principal
        self.assertEqual(una([ed("eDP-7", escala=1.6, principal=True), ed("eDP-9", escala=2, principal=False)], ["eDP-9"]),
                         {"eDP-9": ed("eDP-9", escala=2, principal=True)})
        # una laptop con dos pantallas: cada una con lo suyo; y sin la interna a la vista no se toca nada
        dos = [ed("eDP-7", escala=1), ed("eDP-9", escala=2)]
        self.assertEqual(una(dos, ["eDP-7", "eDP-9"]), {p["nombre"]: p for p in dos})
        self.assertEqual(una(dos, ["HDMI-A-9"]), {p["nombre"]: p for p in dos})


if __name__ == "__main__":
    unittest.main()
