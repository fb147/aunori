#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""03 §11: las apps de Qt y las de KDE reciben los mismos colores sin nada de Plasma, y lo que la persona eligió en
qt6ct se respeta. Todo en carpetas temporales."""
import configparser
import datetime as dt
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
RAIZ = Path(__file__).resolve().parents[2]
T = tempfile.TemporaryDirectory()
os.environ.update(HOME=T.name, XDG_CONFIG_HOME=f"{T.name}/c", XDG_CACHE_HOME=f"{T.name}/k", XDG_DATA_HOME=f"{T.name}/d")
os.environ.pop("AUNORI_SIN_SISTEMA", None)
sys.path.insert(0, str(RAIZ / "tema"))
import generar_apps as a  # noqa: E402

a._correr = lambda *_: False      # ni gsettings ni el cursor
a._recargar_kitty = lambda: 0
CONF = Path(T.name, "c/qt6ct/qt6ct.conf")
# QPalette, en su orden, y de qué grupo del esquema de KDE sale cada uno
ROLES = {0: ("Window", "ForegroundNormal"), 1: ("Button", "BackgroundNormal"), 6: ("View", "ForegroundNormal"), 8: ("Button", "ForegroundNormal"),
         9: ("View", "BackgroundNormal"), 10: ("Window", "BackgroundNormal"), 12: ("Selection", "BackgroundNormal"),
         13: ("Selection", "ForegroundNormal"), 14: ("View", "ForegroundLink"), 15: ("View", "ForegroundVisited"),
         16: ("View", "BackgroundAlternate"), 18: ("Tooltip", "BackgroundNormal"), 19: ("Tooltip", "ForegroundNormal")}


def leer(ruta):
    ini = configparser.RawConfigParser(strict=False)
    ini.optionxform = str
    ini.read(ruta, encoding="utf-8")
    return ini


def pon(paisaje="mar"):
    a.generar(paisaje, 0, dt.datetime(2026, 1, 1, 12), True)


class Apps(unittest.TestCase):
    def setUp(self):
        CONF.unlink(missing_ok=True)

    def test_mismos_colores_que_kde(self):
        for paisaje in a.g.fuente()["orden"]:
            pon(paisaje)
            kde = leer(Path(T.name, "d/color-schemes/Aunori.colors"))
            qt = leer(Path(T.name, "c/qt6ct/colors/Aunori.conf"))["ColorScheme"]
            for estado in ("active_colors", "inactive_colors", "disabled_colors"):
                self.assertEqual(len(qt[estado].split(", ")), 22, "QPalette tiene 22 colores: con otra cuenta qt6ct los ignora")
            vivos = qt["active_colors"].split(", ")
            for i, (grupo, clave) in ROLES.items():
                esperado = "#ff" + "".join(f"{int(x):02x}" for x in kde[f"Colors:{grupo}"][clave].split(","))
                self.assertEqual(vivos[i], esperado, f"{paisaje}: {grupo} {clave}")

    def test_de_fabrica(self):
        pon()
        ini = leer(CONF)
        self.assertEqual(ini["Appearance"]["color_scheme_path"], f"{T.name}/c/qt6ct/colors/Aunori.conf")
        self.assertEqual((ini["Appearance"]["custom_palette"], ini["Appearance"]["style"], ini["Appearance"]["standard_dialogs"]),
                         ("true", "Breeze", "xdgdesktopportal"))
        for k in ("general", "fixed"):      # con menos de 16 datos, Qt lee 400 en su escala vieja: negrita
            letra = ini["Fonts"][k].strip('"').split(",")
            self.assertEqual((len(letra), letra[4]), (16, "400"))

    def test_lo_de_la_persona_se_queda(self):
        CONF.parent.mkdir(parents=True, exist_ok=True)
        CONF.write_text('[Appearance]\nstyle=Fusion\nstandard_dialogs=default\n[Fonts]\ngeneral="Nunito,12"\n[SettingsWindow]\ngeometry=@ByteArray(\\x1\\xd9%)\n')
        pon()
        ini = leer(CONF)
        self.assertEqual((ini["Appearance"]["style"], ini["Appearance"]["standard_dialogs"], ini["Fonts"]["general"]), ("Fusion", "default", '"Nunito,12"'))
        self.assertEqual(ini["SettingsWindow"]["geometry"], "@ByteArray(\\x1\\xd9%)")
        self.assertEqual(ini["Appearance"]["custom_palette"], "true")

    def test_la_letra_de_plasma(self):
        k = Path(T.name, "c/kdeglobals")
        antes = k.read_text() if k.exists() else ""
        k.parent.mkdir(parents=True, exist_ok=True)
        k.write_text("[General]\nfont=Inter,11,-1,5,500,0,0,0,0,0,0,0,0,0,0,1\n")
        pon()
        self.assertEqual(leer(CONF)["Fonts"]["general"], '"Inter,11,-1,5,500,0,0,0,0,0,0,0,0,0,0,1"')
        k.write_text(antes)

    def test_sin_cambios_no_se_reescribe(self):
        pon()
        antes = CONF.stat().st_mtime_ns
        pon()
        pon("tierra")                       # otro paisaje: cambian los colores, no este archivo
        self.assertEqual(CONF.stat().st_mtime_ns, antes)

    def test_solo_en_la_sesion(self):
        self.assertEqual(leer(RAIZ / "hypr/xdg/kdeglobals")["UiSettings"]["ColorScheme"], "Aunori")
        pon()
        self.assertFalse(leer(Path(T.name, "c/kdeglobals")).has_section("UiSettings"), "otro escritorio se quedaría con los colores de Aunori")


if __name__ == "__main__":
    r = unittest.TextTestRunner(verbosity=0).run(unittest.defaultTestLoader.loadTestsFromTestCase(Apps))
    print(f"Colores de las apps: {r.testsRun - len(r.failures) - len(r.errors)} de {r.testsRun}.")
    sys.exit(0 if r.wasSuccessful() else 1)
