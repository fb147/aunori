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
from aunori import idioma, memorias as M, preferencias as P, reabrir  # noqa: E402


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


class SinAbrir(unittest.TestCase):
    """Lo que se conecta y se ofrece abrir."""
    def setUp(self) -> None:
        self.hechas: list = []
        self.discos = [INTERNO, nodo("/dev/nvme1n1", "disk", fstype="ext4", size=10**12), nodo("/dev/sdb", "disk", tran="usb", size=32 * 10**9, hijos=[
            nodo("/dev/sdb1", etiqueta="Fotos", fstype="exfat", size=31 * 10**9), nodo("/dev/sdb2", fstype="vfat", parttypename="EFI System", size=10**8),
            nodo("/dev/sdb3", fstype="crypto_LUKS", size=10**9), nodo("/dev/sdb4", fstype="swap", size=10**9), nodo("/dev/sdb5", size=10**9)])]
        P._arbol = lambda: self.discos

    def test_solo_lo_que_se_puede_abrir(self) -> None:
        self.assertEqual([(x["ruta"], x["nombre"], x["cifrada"]) for x in M.sin_abrir()],
                         [("/dev/sdb1", "Fotos", False), ("/dev/sdb3", idioma.t("Disco cifrado de {tam}", tam="1 GB"), True)])
        self.discos[2]["children"][0]["mountpoints"] = ["/run/media/x/Fotos"]
        self.discos[2]["children"][2]["children"] = [nodo("/dev/mapper/luks-1", "crypt", etiqueta="Privado", fstype="ext4", size=10**9)]
        self.assertEqual([x["nombre"] for x in M.sin_abrir()], ["Privado"])              # abierto el cifrado, lo de dentro

    def test_abrir_monta_y_ensena(self) -> None:
        def falso(cmd, **_):
            self.hechas.append(cmd[1:])
            self.discos[2]["children"][0]["mountpoints"] = ["/run/media/x/Fotos"]
            return types.SimpleNamespace(returncode=0, stdout="", stderr="")
        M.ejecutar, M._abrir_cosa = falso, self.hechas.append
        v = M._validar(["fotos"])
        M._aplicar(v)
        self.assertEqual(self.hechas, [["mount", "-b", "/dev/sdb1"], "/run/media/x/Fotos"])
        self.hechas.clear()
        M._aplicar(M._validar(["fotos"]))                                                # ya estaba: solo se enseña
        self.assertEqual(self.hechas, ["/run/media/x/Fotos"])

    def test_tamanos(self) -> None:
        self.assertEqual([M._tam(n) for n in (31_914_983_424, 2 * 10**12, 1_500_000_000_000, 64 * 10**6)], ["32 GB", "2 TB", "1.5 TB", "64 MB"])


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
