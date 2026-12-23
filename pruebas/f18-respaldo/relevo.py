# SPDX-License-Identifier: GPL-3.0-or-later
"""F18: a qué sesión se entra al encender (05 §16) y pasar al respaldo desde Aunori. aunori-raiz se carga como módulo y
escribe en una carpeta temporal; el motor lee esa misma carpeta. Corre sin root y no toca nada del equipo."""
import importlib.machinery
import importlib.util
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
_t = tempfile.TemporaryDirectory(prefix="aunori-f18-")
os.environ.update(AUNORI_IDIOMA="es", HOME=_t.name, XDG_CONFIG_HOME=f"{_t.name}/c", XDG_STATE_HOME=f"{_t.name}/s", XDG_CACHE_HOME=f"{_t.name}/k", XDG_RUNTIME_DIR=f"{_t.name}/r")
Path(_t.name, "r").mkdir()
sys.path.insert(0, str(REPO / "motor"))
from aunori import base, relevo  # noqa: E402

cargador = importlib.machinery.SourceFileLoader("aunori_raiz", str(REPO / "sistema/aunori-raiz"))
raiz = importlib.util.module_from_spec(importlib.util.spec_from_loader("aunori_raiz", cargador))
cargador.exec_module(raiz)
raiz._tema_cambiar = lambda **partes: False       # el tema del arranque del equipo no se toca

DIRECTA = "# de prueba\n[General]\nDisplayServer=wayland\n\n[Autologin]\nUser=ana\nSession={}\nRelogin=false\n\n[Theme]\nCurrent=aunori\n"


class Relevo(unittest.TestCase):
    def setUp(self):
        self.t = Path(tempfile.mkdtemp(prefix="aunori-f18-"))
        self.sddm, self.tema = self.t / "zz-aunori.conf", self.t / "entrada/theme.conf.user"
        for d in ("sesiones", "entrada", "bin"):
            (self.t / d).mkdir()
        for s in ("aunori", "aunori-respaldo", "hyprland"):
            (self.t / f"sesiones/{s}.desktop").touch()
        self.tema.write_text("[General]\nfondo=#101010\nidioma=en\n")
        # «entrar» de mentira: solo espera, como el de verdad cuando la sesión ya abrió
        self.entrar = self.t / "entrar"
        self.entrar.write_text("#!/bin/bash\nread -r _\n")
        self.entrar.chmod(0o755)
        (self.t / "bin/niri").write_text("#!/bin/bash\n")
        (self.t / "bin/niri").chmod(0o755)
        raiz.SDDM_AUNORI = relevo.SDDM = self.sddm
        raiz.ENTRADA, relevo.TEMA = self.tema.parent, self.tema
        raiz.SESIONES = self.t / "sesiones"
        raiz.ENTRAR = relevo.ENTRAR = self.entrar
        self.addCleanup(os.environ.update, PATH=os.environ["PATH"])
        os.environ["PATH"] = f"{self.t}/bin"          # sin el niri de verdad, si lo hay

    def test_con_entrada_directa(self):
        self.sddm.write_text(DIRECTA.format("aunori"))
        self.assertEqual(relevo.al_encender(), "aunori")
        for pide, sesion in (("respaldo", "aunori-respaldo"), ("respaldo", "aunori-respaldo"), ("aunori", "aunori")):
            raiz.al_encender([pide])
            self.assertEqual(self.sddm.read_text(), DIRECTA.format(sesion), "solo cambia esa línea")
            self.assertEqual(raiz._valores_ini(self.tema), {"fondo": "#101010", "idioma": "en", "sesion": sesion})
            self.assertEqual(relevo.al_encender(), pide)
        self.assertTrue(relevo.estado()["directa"])

    def test_desde_la_sesion_de_antes(self):      # instalado antes de que existiera «Aunori»
        self.sddm.write_text(DIRECTA.format("hyprland"))
        self.assertEqual(relevo.al_encender(), "aunori")
        raiz.al_encender(["respaldo"])
        self.assertIn("Session=aunori-respaldo\n", self.sddm.read_text())

    def test_otra_sesion_no_se_toca(self):        # la persona puso la suya a mano
        self.sddm.write_text(DIRECTA.format("plasma"))
        raiz.al_encender(["respaldo"])
        self.assertIn("Session=plasma\n", self.sddm.read_text())

    def test_sin_entrada_directa(self):
        sin = "[General]\nDisplayServer=wayland\n"
        self.sddm.write_text(sin)
        raiz.al_encender(["respaldo"])
        self.assertEqual(self.sddm.read_text(), sin, "no debe activar la entrada directa")
        self.assertEqual((relevo.al_encender(), relevo.estado()["directa"]), ("respaldo", False))
        raiz.entrada_idioma(["es"])
        self.assertEqual(relevo.al_encender(), "respaldo", "cambiar el idioma no debe olvidarla")

    def test_lo_que_rechaza_la_raiz(self):
        self.sddm.write_text(DIRECTA.format("aunori"))
        for args in ([], ["plasma"], ["aunori", "x"], ["../x"], ["aunori-respaldo"], ["aunori\nUser=root"]):
            with self.assertRaises(raiz.Rechazo):
                raiz.al_encender(args)
            self.assertFalse(base.validar_accion_raiz("al-encender", args)[0], f"el motor lo dejaría pasar: {args}")
        self.assertTrue(base.validar_accion_raiz("al-encender", ["respaldo"])[0])
        (self.t / "sesiones/aunori-respaldo.desktop").unlink()
        with self.assertRaises(raiz.Rechazo):
            raiz.al_encender(["respaldo"])
        self.assertEqual(self.sddm.read_text(), DIRECTA.format("aunori"))

    def test_lo_que_valida_el_motor(self):
        with self.assertRaisesRegex(ValueError, "este equipo usa otra"):
            relevo.validar(["respaldo"])
        self.sddm.write_text(DIRECTA.format("aunori"))
        self.assertEqual(relevo.validar(["respaldo"]), "respaldo")
        with self.assertRaisesRegex(ValueError, "Di a cuál"):
            relevo.validar(["hyprland"])
        (self.t / "bin/niri").unlink()
        with self.assertRaisesRegex(ValueError, "Falta la sesión de respaldo"):
            relevo.validar(["respaldo"])
        self.assertEqual(relevo.estado(), {"puesta": False, "a_mano": False, "al_encender": None, "directa": True})

    def test_pasar_ahora(self):
        carpeta = relevo._de_entrar()
        carpeta.mkdir(exist_ok=True)
        with self.assertRaisesRegex(ValueError, "se abrió sin su respaldo"):       # sin «entrar» detrás, nadie lo abriría
            relevo.pedir()
        with subprocess.Popen(["/bin/bash", str(self.entrar)], stdin=subprocess.PIPE) as p:
            (carpeta / "pid").write_text(f"{p.pid}\n")
            fin = time.time() + 3
            while not relevo.a_mano() and time.time() < fin:
                time.sleep(0.01)
            relevo.pedir()
            self.assertEqual((carpeta / "siguiente").read_text(), "respaldo\n")
            p.stdin.close()
        self.assertFalse(relevo.a_mano(), "ya no hay quien lo abra")
        (carpeta / "pid").write_text(f"{os.getpid()}\n")
        self.assertFalse(relevo.a_mano(), "ese número ahora es de otro programa")


if __name__ == "__main__":
    unittest.main()
