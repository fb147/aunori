# SPDX-License-Identifier: GPL-3.0-or-later
"""F18: «pantalla» (04 §6.2), lo que hay detrás de la pantalla de entrada. Los compositores, hyprctl, loginctl y systemctl
son de mentira, en carpetas temporales; aquí se hace de SDDM: se corre, se mira qué enchufe deja a la vista y se cierra."""
import fcntl
import os
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
PANTALLA = Path(os.environ.get("AUNORI_PANTALLA", REPO / "sistema/sddm/aunori/pantalla"))
PACIENCIA = 1

# Lo que hace cada uno lo dice su línea en «guion/<nombre>»: bien · error · mudo (abre, y no contesta) · cae
COMPOSITOR = r'''#!/usr/bin/python3 -I
import fcntl, os, signal, socket, sys, time
G, yo = "@G@", os.path.basename(sys.argv[0])
if yo == "niri" and sys.argv[1:2] == ["msg"]:
    if os.path.exists(G + "/sin-pantallas"): sys.exit(0)
    print('Output "X" (eDP)'); sys.exit(0)
que = open(f"{G}/{yo}").read().strip()
open(G + "/hecho", "a").write(f"{yo}:{que}\n")
if que == "error": sys.exit(127)
d = os.environ["XDG_RUNTIME_DIR"]
c = open(d + "/wayland-1.lock", "w"); fcntl.flock(c, fcntl.LOCK_EX)
s = socket.socket(socket.AF_UNIX); s.bind(d + "/wayland-1"); s.listen()
if yo == "niri": open(f"{d}/niri.wayland-1.{os.getpid()}.sock", "w").close()
if que != "mudo": open(d + "/contesta", "w").close()
open(G + "/pid", "w").write(str(os.getpid()))
signal.signal(signal.SIGTERM, lambda *a: sys.exit(0))
if que == "cae": time.sleep(0.6); os.kill(os.getpid(), signal.SIGSEGV)
while True: time.sleep(0.05)
'''
OTROS = {
    "hyprctl": '[ -e "$XDG_RUNTIME_DIR/contesta" ]',
    "loginctl": 'case "$*" in *list-sessions*) cat "$G/sesiones" 2>/dev/null ;; *show-session*) cat "$G/sesion-$2" ;; esac',
    "systemctl": 'echo "systemctl:$*" >>"$G/hecho"',
}
VIVOS = []


def cerrar():
    for p in VIVOS:
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        p.wait()


class Caso:
    def __init__(self, hyprland="bien", niri="bien", kwin="bien", caidas="", sesiones=(), sin_pantallas=False, monitor=True, antes=None):
        self.t = Path(tempfile.mkdtemp(prefix="aunori-f18-"))
        self.g, self.run = self.t / "guion", self.t / "run"
        for d in (self.g, self.t / "bin", self.run, self.t / "drm/card0-eDP"):
            d.mkdir(parents=True)
        (self.t / "drm/card0-eDP/status").write_text("connected\n" if monitor else "disconnected\n")
        for n, que in (("Hyprland", hyprland), ("niri", niri), ("kwin_wayland", kwin)):
            if que:
                (self.g / n).write_text(que)
                self._programa(n, COMPOSITOR.replace("@G@", str(self.g)))
        for n, x in OTROS.items():
            self._programa(n, f"#!/bin/bash\nG={self.g}\n{x}\n")
        (self.g / "hecho").write_text("")
        (self.g / "sesiones").write_text("".join(f"{i} 1000 x seat0\n" for i in range(len(sesiones))))
        for i, s in enumerate(sesiones):
            (self.g / f"sesion-{i}").write_text(s)
        if sin_pantallas:
            (self.g / "sin-pantallas").touch()
        if caidas:
            (self.t / ".aunori-caidas").write_text(caidas)
        limpio = self.t / "limpio"            # que no encuentre los compositores de verdad
        limpio.mkdir()
        for x in ("bash", "awk", "cat", "date", "dirname", "flock", "grep", "head", "mkdir", "mv", "readlink", "rm", "sleep", "tail", "tr", "true", "wc"):
            (limpio / x).symlink_to(f"/usr/bin/{x}")
        if antes:
            antes(self)
        self.abre()

    def _programa(self, n, texto):
        (self.t / "bin" / n).write_text(texto)
        (self.t / "bin" / n).chmod(0o755)

    def abre(self):
        e = {"HOME": str(self.t), "PATH": f"{self.t}/bin:{self.t}/limpio", "XDG_RUNTIME_DIR": str(self.run),
             "AUNORI_DRM": str(self.t / "drm"), "AUNORI_PACIENCIA": str(PACIENCIA)}
        with (self.t / "salida").open("a") as salida:
            self.p = subprocess.Popen([str(PANTALLA)], env=e, stdout=salida, stderr=subprocess.STDOUT, start_new_session=True)
        VIVOS.append(self.p)
        return self

    def hecho(self):
        return (self.g / "hecho").read_text().split()

    def dice(self):
        return (self.t / "salida").read_text()

    def enchufes(self):
        return sorted(x.name for x in self.run.glob("wayland-?"))

    def abierto(self, quien, enchufe="wayland-1", seg=6.0):
        """Lo que ve SDDM: el primer enchufe que aparece, que contesta y es de quien debe."""
        fin = time.time() + seg
        while time.time() < fin and enchufe not in self.enchufes():
            assert self.p.poll() is None, f"terminó sin abrir: {self.hecho()} {self.dice()!r}"
            time.sleep(0.01)
        assert enchufe in self.enchufes(), f"no abrió: {self.enchufes()} {self.hecho()} {self.dice()!r}"
        assert self.hecho()[-1].split(":")[0] == quien, self.hecho()
        with (self.run / f"{enchufe}.lock").open() as c:
            try:
                fcntl.flock(c, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                return self
        raise AssertionError("el candado no lo tiene nadie: otro compositor podría tomar ese nombre")

    def fin(self, seg=6.0):
        try:
            self.p.wait(seg)
        except subprocess.TimeoutExpired:
            raise AssertionError(f"no terminó: {self.hecho()} {self.dice()!r}") from None
        assert self.p.returncode == 0, (self.p.returncode, self.dice())
        quedan = [x.name for x in self.run.iterdir() if x.name not in getattr(self, "ajenos", ())]
        assert not quedan, f"dejó {quedan}"
        assert not self.vivos(), f"siguen corriendo: {self.vivos()}"
        return self

    def vivos(self):
        r = subprocess.run(["pgrep", "-af", f"{self.t}/bin/"], capture_output=True, text=True).stdout
        return [x for x in r.splitlines() if "pgrep" not in x]

    def cierra_sddm(self):
        self.p.send_signal(signal.SIGTERM)
        return self.fin()

    def reinicios(self):
        return sum(x.startswith("systemctl:") for x in "\n".join((self.g / "hecho").read_text().splitlines()).split("\n") if "restart sddm.service" in x)


def sano():
    c = Caso().abierto("Hyprland").cierra_sddm()
    assert c.hecho() == ["Hyprland:bien"] and not (c.t / ".aunori-caidas").exists(), c.hecho()


def hyprland_no_existe():
    Caso(hyprland="").abierto("niri").cierra_sddm()


def hyprland_sale_con_error():
    t = time.time()
    Caso(hyprland="error").abierto("niri", seg=PACIENCIA).cierra_sddm()
    assert time.time() - t < 3, "esperó de más"


def hyprland_no_contesta():
    c = Caso(hyprland="mudo")
    time.sleep(PACIENCIA * 0.6)
    assert not c.enchufes(), "le entregó a SDDM uno que no contesta"
    c.abierto("niri").cierra_sddm()


def niri_sin_aceleracion():
    c = Caso(hyprland="error", sin_pantallas=True).abierto("kwin_wayland", seg=8).cierra_sddm()
    assert c.hecho() == ["Hyprland:error", "niri:bien", "kwin_wayland:bien"], c.hecho()


def niri_sin_monitor_conectado():
    Caso(hyprland="error", sin_pantallas=True, monitor=False).abierto("niri").cierra_sddm()


def ninguno_abre():
    c = Caso(hyprland="error", niri="error", kwin="error")
    time.sleep(1.5)
    assert c.p.poll() is None and not c.enchufes(), "se fue sin esperar: SDDM se queda en negro"
    c.cierra_sddm()


def se_cae_abierto():
    c = Caso(hyprland="cae").abierto("Hyprland").fin()
    assert c.reinicios() == 1 and "hyprland" in (c.t / ".aunori-caidas").read_text(), (c.hecho(), c.dice())
    c.abre().abierto("niri").cierra_sddm()               # la siguiente vez empieza por otro


def se_cae_con_alguien_dentro():
    c = Caso(hyprland="cae", sesiones=("Class=user\nSeat=seat0\n",)).abierto("Hyprland").fin()
    assert c.reinicios() == 0, "reiniciar SDDM le cerraría la sesión"


def una_sesion_por_ssh_no_cuenta():
    c = Caso(hyprland="cae", sesiones=("Class=user\nSeat=\n", "Class=greeter\nSeat=seat0\n")).abierto("Hyprland").fin()
    assert c.reinicios() == 1, c.dice()


def se_cae_una_y_otra_vez():
    c = Caso(hyprland="cae", niri="", kwin="", caidas=f"{int(time.time()) - 30} niri\n" * 3).abierto("Hyprland").fin()
    assert c.reinicios() == 0, "insistiría para siempre"


def una_caida_vieja_ya_no_cuenta():
    Caso(caidas=f"{int(time.time()) - 900} hyprland\n").abierto("Hyprland").cierra_sddm()


def enchufe_viejo_sin_dueno():
    def antes(c):
        subprocess.run([sys.executable, "-I", "-c", "import socket,sys; socket.socket(socket.AF_UNIX).bind(sys.argv[1])", str(c.run / "wayland-3")], check=True)
        (c.run / "wayland-3.lock").touch()
    c = Caso(antes=antes).abierto("Hyprland")
    assert c.enchufes() == ["wayland-1"], "SDDM tomaría el viejo"
    c.cierra_sddm()


def enchufe_de_otro():
    def antes(c):
        subprocess.run([sys.executable, "-I", "-c", "import socket,sys; socket.socket(socket.AF_UNIX).bind(sys.argv[1])", str(c.run / "wayland-1")], check=True)
        c.ajeno = (c.run / "wayland-1.lock").open("w")
        fcntl.flock(c.ajeno, fcntl.LOCK_EX)
        c.ajenos = ("wayland-1", "wayland-1.lock")
    c = Caso(antes=antes).abierto("Hyprland", "wayland-2").cierra_sddm()
    c.ajeno.close()


def sddm_cierra_mientras_prueba():
    c = Caso(hyprland="mudo", niri="mudo", kwin="mudo")
    time.sleep(0.4)
    t = time.time()
    c.cierra_sddm()
    assert time.time() - t < 1.5, "tardó en irse"
    assert c.hecho() == ["Hyprland:mudo"], c.hecho()


CASOS = [f for f in list(globals().values()) if callable(f) and getattr(f, "__module__", "") == __name__ and f.__name__.islower() and f is not cerrar]


class Pantalla(unittest.TestCase):
    def test_todos_los_casos(self):
        def corre(f):
            try:
                f()
                return f.__name__, ""
            except Exception as e:  # noqa: BLE001 — un archivo que no llegó a existir también es una falla del caso
                return f.__name__, f"{type(e).__name__}: {e}"[:900]
        quiere = [f for f in CASOS if len(sys.argv) < 2 or f.__name__ in sys.argv[1:]]
        self.addCleanup(cerrar)
        with ThreadPoolExecutor(8) as ex:
            for nombre, mal in ex.map(corre, quiere):
                print(f"  {'MAL ' if mal else 'bien'} {nombre.replace('_', ' ')}", flush=True)
                with self.subTest(nombre):
                    self.assertEqual(mal, "")


if __name__ == "__main__":
    unittest.main(argv=sys.argv[:1])
