#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Expulsar un disco entero (05 §16) y vaciar la papelera, con discos y carpetas de mentira: no toca ninguno de verdad."""
import copy
import os
import sys
import tempfile
import types
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
T = Path(tempfile.mkdtemp(prefix="aunori-discos-"))
for k, d in (("HOME", "h"), ("XDG_RUNTIME_DIR", "r"), ("XDG_STATE_HOME", "s"), ("XDG_CONFIG_HOME", "c")):
    (T / d).mkdir()
    os.environ[k] = str(T / d)
os.environ["AUNORI_SIN_SISTEMA"] = "1"
sys.path.insert(0, str(RAIZ / "motor"))
from aunori import preferencias as P, reabrir  # noqa: E402


def nodo(ruta: str, tipo: str = "part", en: str = "", etiqueta: str = "", hijos=(), **k) -> dict:
    return {"path": ruta, "name": ruta[5:], "type": tipo, "mountpoints": [en or None], "label": etiqueta or None, "children": list(hijos), **k}


USB = nodo("/dev/sdb", "disk", tran="usb", hotplug=True, hijos=[
    nodo("/dev/sdb1", en="/run/media/x/Fotos", etiqueta="Fotos"),
    nodo("/dev/sdb2", etiqueta="", hijos=[nodo("/dev/mapper/luks-1", "crypt", en="/run/media/x/Privado", etiqueta="Privado")])])
INTERNO = nodo("/dev/nvme0n1", "disk", hijos=[nodo("/dev/nvme0n1p2", en="/")])
PORTATIL = nodo("/dev/sdc", "disk", tran="usb", hijos=[nodo("/dev/sdc1", en="/boot"), nodo("/dev/sdc2", en="/run/media/x/Mas")])


class Expulsar(unittest.TestCase):
    def setUp(self) -> None:
        self.discos, self.hechas, self.ocupado = copy.deepcopy([INTERNO, USB, PORTATIL]), [], ""
        P._arbol = lambda: self.discos
        P.ejecutar = self.falso
        P._correr = lambda cmd, que, timeout=20: self.falso(cmd)
        P._quien_usa = lambda carpetas: ["Dolphin"]

    def falso(self, cmd, **_):
        self.hechas.append(" ".join(cmd[1:]))
        if self.ocupado and cmd[1] == "unmount" and cmd[-1] == self.ocupado:
            return types.SimpleNamespace(returncode=1, stdout="", stderr="Error unmounting: target is busy")
        if cmd[1] == "unmount":
            next(n for d in self.discos for n in P._dentro(d) if n["path"] == cmd[-1])["mountpoints"] = [None]
        return types.SimpleNamespace(returncode=0, stdout="", stderr="")

    def test_todo_el_disco(self) -> None:
        v = P._val_expulsar(["Fotos"])
        P._expulsar(v)
        self.assertEqual(self.hechas, ["unmount -b /dev/mapper/luks-1", "lock -b /dev/sdb2", "unmount -b /dev/sdb1", "power-off -b /dev/sdb"])
        self.assertTrue(P.accion and not any(x["ruta"].startswith("/dev/sdb") for x in P.discos()))

    def test_en_uso_dice_por_quien(self) -> None:
        self.ocupado = "/dev/sdb1"
        with self.assertRaisesRegex(RuntimeError, "Fotos.*Dolphin"):
            P._expulsar(P._val_expulsar(["Fotos"]))
        self.assertNotIn("power-off -b /dev/sdb", self.hechas)

    def test_el_del_sistema_no(self) -> None:
        self.assertEqual([x["ruta"] for x in P.discos() if x["quitable"]], ["/dev/sdb1", "/dev/mapper/luks-1"])
        for r in ("/dev/sdc2", "/dev/nvme0n1p2"):          # ni el de un sistema que arranca desde un USB
            self.assertRaises(ValueError, P._val_expulsar, [r])


class QuienUsa(unittest.TestCase):
    def test_por_su_carpeta(self) -> None:
        import subprocess
        d = T / "memoria"
        d.mkdir()
        reabrir._leer_clientes = lambda: []
        p = subprocess.Popen(["sleep", "20"], cwd=d)
        try:
            self.assertEqual(QUIEN([str(d)]), ["sleep"])
            self.assertEqual(QUIEN([str(T / "mem")]), [])
        finally:
            p.kill()
            p.wait()


class Papelera(unittest.TestCase):
    def test_con_carpetas_de_solo_lectura(self) -> None:
        p = T / "papelera"
        dentro = p / "files" / "repo" / "objects"
        dentro.mkdir(parents=True)
        (dentro / "a").write_text("x")
        cerrada = p / "files" / "cerrada"
        cerrada.mkdir()
        (cerrada / "b").write_text("x")
        fuera = T / "fuera"
        fuera.mkdir(exist_ok=True)
        (fuera / "mio").write_text("x")
        (p / "files" / "enlace").symlink_to(fuera)
        (p / "enlace").symlink_to(fuera)
        dentro.chmod(0o500)
        cerrada.chmod(0)
        P.LIMPIABLE = {"papelera": p}
        P._limpiar(["papelera"])
        self.assertEqual(list(p.iterdir()), [])
        self.assertEqual((fuera / "mio").read_text(), "x")


QUIEN = P._quien_usa
if __name__ == "__main__":
    unittest.main()
