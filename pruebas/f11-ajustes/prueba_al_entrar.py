#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Las apps que se abren al iniciar sesión (10 §3): cuáles se ven, apagar una propia y una del sistema, y volver a
encenderla. Con carpetas de mentira; no arranca nada."""
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
T = Path(tempfile.mkdtemp(prefix="aunori-entrar-"))
for k, d in (("HOME", "h"), ("XDG_RUNTIME_DIR", "r"), ("XDG_STATE_HOME", "s"), ("XDG_CONFIG_HOME", "c"), ("XDG_CONFIG_DIRS", "etc")):
    (T / d).mkdir()
    os.environ[k] = str(T / d)
os.environ["AUNORI_SIN_SISTEMA"] = "1"
sys.path.insert(0, str(RAIZ / "motor"))
from aunori import al_entrar as A, reabrir  # noqa: E402

AUTO = "@" + "autostart.service"
SISTEMA, MIAS = T / "etc" / "autostart", T / "c" / "autostart"


def pon(d: Path, nombre: str, **k) -> Path:
    d.mkdir(parents=True, exist_ok=True)
    f = d / f"{nombre}.desktop"
    f.write_text("[Desktop Entry]\nType=Application\n" + "".join(f"{a}={b}\n" for a, b in {"Name": nombre.title(), "Exec": nombre, **k}.items())
                 + "\n[Desktop Action Otra]\nExec=otra\n", encoding="utf-8")
    return f


class AlEntrar(unittest.TestCase):
    def setUp(self) -> None:
        for d in (SISTEMA, MIAS):
            shutil.rmtree(d, ignore_errors=True)
        apps = T / "h/.local/share/applications"
        shutil.rmtree(apps, ignore_errors=True)
        pon(apps, "notas")

    def ids(self) -> list[str]:
        return [x["id"].removesuffix(".desktop") for x in A.lista()]

    def hacer(self, *a: str) -> dict:
        v = A._validar(list(a))
        antes = {**v, "abre": A._abre(v["app"])}
        A._poner(v)
        self.assertEqual(A._abre(v["app"]), v["abre"])
        return antes

    def test_cuales_se_ven(self) -> None:
        pon(SISTEMA, "avisa")
        pon(SISTEMA, "pieza", NoDisplay="true")
        pon(SISTEMA, "bandeja", NoDisplay="true", Exec="actualiza --tray")       # se ve en la barra: se puede quitar
        pon(SISTEMA, "solo-kde", OnlyShowIn="KDE;")
        pon(SISTEMA, "aqui-no", NotShowIn="GNOME;Hyprland;")
        pon(SISTEMA, "sin-programa", TryExec="programa-que-no-existe")
        pon(SISTEMA, "blueman")                                                  # Aunori ya tiene su agente
        pon(MIAS, "nube")
        pon(MIAS, "apagada", Hidden="true")
        self.assertEqual(self.ids(), ["avisa", "bandeja", "nube"])

    def test_la_del_sistema_se_apaga_solo_aqui(self) -> None:
        pon(SISTEMA, "avisa", NotShowIn="GNOME;")
        antes = self.hacer("avisa", "no")
        t = (MIAS / "avisa.desktop").read_text()
        self.assertIn("NotShowIn=GNOME;Hyprland;", t)
        self.assertNotIn("Hidden", t)
        self.assertEqual(t.count("NotShowIn"), 1)
        A._poner(antes)                                                          # Deshacer
        self.assertFalse((MIAS / "avisa.desktop").exists())
        self.assertEqual(self.ids(), ["avisa"])

    def test_la_propia_se_apaga_sin_perderla(self) -> None:
        f = pon(MIAS, "nube", Exec="nube --background")
        self.hacer("Nube", "no")
        self.assertIn("Exec=nube --background", f.read_text())
        self.hacer("nube", "sí")
        self.assertNotIn("Hidden", f.read_text())

    def test_agregar_y_quitar(self) -> None:
        self.hacer("notas", "sí")
        self.assertEqual(self.ids(), ["notas"])
        self.hacer("notas", "no")
        self.assertFalse((MIAS / "notas.desktop").exists())
        self.assertRaises(ValueError, A._validar, ["no-existe-esa-app", "sí"])

    def test_lo_anotado_antes_se_deshace(self) -> None:
        pon(SISTEMA, "avisa")
        pon(MIAS, "nube")
        A._poner(["notas.desktop"])                                              # antes se guardaba la lista entera
        self.assertEqual(self.ids(), ["avisa", "notas"])

    def test_nombre_de_su_unidad(self) -> None:
        self.assertEqual(A._unidad("arch-update.desktop"), "app-arch\\x2dupdate" + AUTO)
        pon(SISTEMA, "blueman")
        A._apartar()
        self.assertIn("ConditionEnvironment=!XDG_CURRENT_DESKTOP=", (T / f"r/systemd/user/app-blueman{AUTO}.d/aunori.conf").read_text())


class Retomar(unittest.TestCase):
    def test_la_que_ya_abrio_sola_solo_se_mueve(self) -> None:
        v = lambda clase, **k: {"app": clase, "clase": clase, "cmd": clase.lower(), "k": 0, "e": 0, "tipo": "libre", "p": 0, "n": 2, **k}  # noqa: E731
        snap = {"ventanas": [v("Notas"), v("Notas"), v("kitty")], "pantallas": [], "grupos": [], "foco": {"tipo": "libre", "n": 2}}
        abierta = lambda clase, d: {"class": clase, "address": d, "mapped": True, "workspace": {"id": 1999991}}  # noqa: E731
        lua, n = reabrir.construir_lua_retomar(snap, ({"X": 0}, 0), {"entornos": {"entornos": []}, "elementos": {"elementos": []}},
                                               [abierta("notas", "0x1"), abierta("kitty", "0x2")])
        self.assertEqual(n, 3)
        self.assertIn('window = "address:0x1", workspace = 1999992', lua)
        self.assertNotIn("0x2", lua)                                             # una terminal nueva no es la de antes
        self.assertEqual(lua.count("hl.exec_cmd"), 2)

    def test_flatpak_sin_sus_marcas(self) -> None:
        self.assertEqual(reabrir._RE_CAMPO_DESKTOP.sub("", "flatpak run --file-forwarding org.x.Y @@u %U @@"), "flatpak run --file-forwarding org.x.Y")
        self.assertEqual(reabrir._RE_CAMPO_DESKTOP.sub("", "app --uso=100%Fijo %F"), "app --uso=100%Fijo")


if __name__ == "__main__":
    unittest.main()
