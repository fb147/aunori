# SPDX-License-Identifier: GPL-3.0-or-later
"""F18: «entrar» (02 §5.1) decide qué sesión se abre. Aquí Hyprland, niri, hyprctl y systemctl son de mentira, en carpetas
temporales: se simula cada falla y se mira qué hizo. No toca ninguna sesión."""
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
ENTRAR = Path(os.environ.get("AUNORI_ENTRAR", REPO / "sistema/niri/entrar"))
PASO = 0.04

FALSOS = {
    # Cada vez hace lo que diga la línea que toca de «hypr»: bien · no-abre · a-medias (deja su candado) · se-cae · mudo
    "start-hyprland": r'''
n=$(( $(cat "$G/n" 2>/dev/null || echo 0) + 1 )); echo $n >"$G/n"
que="$(sed -n "${n}p" "$G/hypr")"; echo "hypr:${que:=bien}" >>"$G/hecho"
[ "$que" = no-abre ] && exit 0
trap 'kill -TERM $p 2>/dev/null; wait $p; exit 0' TERM
"$B/Hyprland" "$que" & p=$!; wait $p
[ "$que" = se-cae ] || exit 0
"$B/Hyprland" seguro & p=$!; wait $p''',
    "Hyprland": r'''
d="$XDG_RUNTIME_DIR/hypr/f$$"; mkdir -p "$d"; echo $$ >"$G/pid-hypr"
trap 'rm -f "$d/hyprland.lock"; exit 0' TERM
echo "WAYLAND_DISPLAY=wayland-1" >>"$G/entorno"; echo "GBM_BACKEND=x" >>"$G/entorno"
echo $(( $(cat "$G/i" 2>/dev/null || echo 0) + 1 )) >"$G/i"
[ "$1" = mudo ] || echo $$ >"$d/hyprland.lock"
i=0; while :; do sleep 0.02; i=$((i+1)); [ "$1" = a-medias ] && [ $i = 8 ] && exit 1; [ "$1" = se-cae ] && [ $i = 8 ] && exit 1; done''',
    "hyprctl": r'''
p="${2#f}"; shift 2
case "$1" in
    clients) cat "$G/ventanas" 2>/dev/null ;;
    notify) echo "aviso:$5" >>"$G/hecho" ;;
    eval) w="${2#*0x}"; w="${w%%\'*}"; echo "cierra:$w" >>"$G/hecho"; grep -v "^Window $w -> .*cierra" "$G/ventanas" >"$G/v2"; mv "$G/v2" "$G/ventanas" ;;
    dispatch) echo "sale" >>"$G/hecho"; kill -TERM "$p" ;;
esac''',
    # La interfaz: una línea por cada vez que arranca: bien · rendida · nunca · sin-ella
    "systemctl": r'''
shift
n="$(cat "$G/i" 2>/dev/null || echo 0)"
que="$(sed -n "${n}p" "$G/interfaz" 2>/dev/null)"
case "$1" in
    show) case "${que:-bien}" in
              bien) printf 'LoadState=loaded\nActiveState=active\nInvocationID=%s\n' "$n" ;;
              rendida) printf 'LoadState=loaded\nActiveState=failed\nInvocationID=%s\n' "$n" ;;
              nunca) printf 'LoadState=loaded\nActiveState=inactive\nInvocationID=\n' ;;
              sin-ella) printf 'LoadState=not-found\nActiveState=inactive\nInvocationID=\n' ;; esac ;;
    start) echo "levanta:$2" >>"$G/hecho"; echo $((n + 1)) >"$G/i" ;;
    show-environment) cat "$G/entorno" ;;
    unset-environment) shift; echo "quita:$*" >>"$G/hecho"; for v in "$@"; do grep -v "^$v=" "$G/entorno" >"$G/e2"; mv "$G/e2" "$G/entorno"; done ;;
    *) echo "systemctl:$*" >>"$G/hecho" ;;
esac''',
    "niri": r'''
if [ "$1" = msg ]; then [ -e "$G/sin-pantallas" ] || echo 'Output "X" (eDP)'; exit 0; fi
if [ "$1" = validate ]; then cp "$3" "$G/config"; [ ! -e "$G/config-mala" ]; exit; fi
echo "niri:$AUNORI_ENTRADA:$XDG_CURRENT_DESKTOP" >>"$G/hecho"; echo "$3" >"$G/con"; echo $$ >"$G/pid-niri"
s="$XDG_RUNTIME_DIR/niri.wayland-1.$$.sock"; : >"$s"; trap 'rm -f "$s"; exit 0' TERM
while :; do sleep 0.02; done''',
}


VIVOS = []


def cerrar():        # pase lo que pase, no queda ningún proceso de mentira
    for p in VIVOS:
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        p.wait()


class Caso:
    def __init__(self, hypr="", interfaz="", ventanas="", estado="", args=(), sin=(), idioma="es", sin_pantallas=False, teclado="", config_mala=False, disco_lleno=False):
        self.t = Path(tempfile.mkdtemp(prefix="aunori-f18-"))
        self.g, self.b = self.t / "guion", self.t / "bin"
        for d in (self.g, self.b, self.t / "run", self.t / "drm/card0-eDP", self.t / "config/aunori"):
            d.mkdir(parents=True)
        (self.t / "drm/card0-eDP/status").write_text("connected\n")
        (self.t / "config/aunori/ajustes.json").write_text('{"idioma": {"codigo": "%s"}}' % idioma)
        for n, x in FALSOS.items():
            if n not in sin:
                (self.b / n).write_text(f"#!/bin/bash\nG={self.g} B={self.b}\n{x.strip()}\n")
                (self.b / n).chmod(0o755)
        (self.g / "hypr").write_text(hypr.replace(" ", "\n") + "\n")
        (self.g / "interfaz").write_text(interfaz.replace(" ", "\n") + "\n")
        (self.g / "ventanas").write_text(ventanas)
        (self.g / "entorno").write_text("PATH=/x\nLANG=es_MX.UTF-8\n")
        (self.g / "hecho").write_text("")
        if sin_pantallas:
            (self.g / "sin-pantallas").touch()
        if config_mala:
            (self.g / "config-mala").touch()
        if teclado:
            (self.t / ".cache/aunori/hypr").mkdir(parents=True)
            (self.t / ".cache/aunori/hypr/datos.lua").write_text(teclado)
        self.e = self.t / "state/aunori/entrada"
        self.e.mkdir(parents=True)
        if estado:
            (self.e / "estado").write_text(estado)
        if disco_lleno:                 # nada se puede escribir ahí
            self.e.chmod(0o500)
        ruta = f"{self.b}:/usr/bin:/bin"
        if "niri" in sin or "start-hyprland" in sin:         # que no encuentre los de verdad
            limpio = self.t / "limpio"
            limpio.mkdir()
            for x in ("bash", "sed", "head", "tail", "cat", "stat", "rm", "mv", "mkdir", "chmod", "sleep", "pgrep", "grep", "wc", "id", "sync"):
                (limpio / x).symlink_to(f"/usr/bin/{x}")
            ruta = f"{self.b}:{limpio}"
        entorno = {"HOME": str(self.t), "PATH": ruta, "LANG": "en_US.UTF-8", "XDG_RUNTIME_DIR": str(self.t / "run"),
                   "XDG_STATE_HOME": str(self.t / "state"), "XDG_CONFIG_HOME": str(self.t / "config"),
                   "AUNORI_PASO": str(PASO), "AUNORI_DRM": str(self.t / "drm")}
        with (self.t / "salida").open("w") as salida:
            self.p = subprocess.Popen(["/bin/bash", str(ENTRAR), *args], env=entorno, stdout=salida, stderr=subprocess.STDOUT, start_new_session=True)
        VIVOS.append(self.p)

    def hecho(self):
        return (self.g / "hecho").read_text().split("\n")

    def registro(self):
        try:
            return (self.e / "registro.log").read_text()
        except OSError:
            return ""

    def estado(self):
        return dict(x.split("=", 1) for x in (self.e / "estado").read_text().split())

    def hasta(self, que, donde="hecho", seg=6.0, veces=1):
        fin = time.time() + seg
        while time.time() < fin:
            t = "\n".join(self.hecho()) if donde == "hecho" else self.registro()
            if t.count(que) >= veces:
                return self
            if self.p.poll() is not None:
                break
            time.sleep(0.02)
        raise AssertionError(f"no llegó «{que}»: hecho={self.hecho()} registro={self.registro()!r} sale={self.p.poll()}")

    def sale(self, quien="hypr"):          # la persona cierra la sesión
        time.sleep(PASO * 3)
        os.kill(int((self.g / f"pid-{quien}").read_text()), signal.SIGTERM)
        return self

    def pide(self, que):
        (self.t / "run/aunori-entrada/siguiente").write_text(que)
        return self

    def fin(self, codigo=0, seg=6.0):
        try:
            self.p.wait(seg)
        except subprocess.TimeoutExpired:
            raise AssertionError(f"no terminó: {self.hecho()} {self.registro()!r}") from None
        dice = (self.t / "salida").read_text()
        assert self.p.returncode == codigo, (self.p.returncode, dice, self.hecho(), self.registro())
        assert not (self.t / "run/aunori-entrada").exists(), "dejó su carpeta de la sesión"
        return self


HUELLA = str(int(Path("/var/lib/pacman/local").stat().st_mtime)) if Path("/var/lib/pacman/local").exists() else "0"
ROTAS = "fallas=2\nmotivo=interfaz\ncuando=x\nhuella=%s\n"


def abre_bien():
    c = Caso().hasta("abrió bien", "registro").sale().fin()
    assert c.estado()["fallas"] == "0" and not any(x.startswith("niri") for x in c.hecho()), c.hecho()


def salir_pronto_no_cuenta():
    c = Caso(estado="fallas=1\nmotivo=interfaz\ncuando=x\nhuella=0\n").hasta("hypr:bien")
    time.sleep(PASO * 4)
    c.sale().fin()
    assert c.estado()["fallas"] == "1" and c.estado()["motivo"] == "interfaz", c.estado()


def hyprland_no_abre_dos_veces():
    c = Caso("no-abre no-abre").hasta("niri:falla:niri")
    assert c.estado()["fallas"] == "2" and c.estado()["motivo"] == "hyprland-no-abre", c.estado()
    c.sale("niri").fin()
    assert c.hecho().count("hypr:no-abre") == 2


def sin_hyprland_instalado():
    Caso(sin=("start-hyprland",)).hasta("niri:falla").sale("niri").fin()


def hyprland_falla_a_medias():
    c = Caso("a-medias a-medias").hasta("niri:falla")
    assert c.estado()["motivo"] == "hyprland-no-abre", c.estado()
    c.sale("niri").fin()


def hyprland_falla_una_vez():
    c = Caso("no-abre bien").hasta("abrió bien", "registro").sale().fin()
    assert c.estado()["fallas"] == "0" and "niri" not in "".join(c.hecho()), c.hecho()


def hyprland_se_cae_al_abrir():
    c = Caso("se-cae se-cae").hasta("niri:falla")
    assert c.estado()["motivo"] == "hyprland-se-cae", c.estado()
    c.sale("niri").fin()


def hyprland_mudo():
    c = Caso("mudo mudo").hasta("niri:falla", seg=12)
    assert c.estado()["motivo"] == "hyprland-mudo", c.estado()
    c.sale("niri").fin()


def interfaz_a_la_segunda():
    c = Caso(interfaz="rendida bien").hasta("abrió bien", "registro").sale().fin()
    h = "\n".join(c.hecho())
    assert h.count("hypr:") == 1 and "levanta:aunori-shell.service" in h and "se intenta otra vez" in h.lower() and "niri" not in h, h
    assert c.estado()["fallas"] == "0", c.estado()


def interfaz_dos_veces():
    c = Caso(interfaz="rendida rendida", ventanas="Window ab1 -> kitty cierra:\nWindow ab2 -> zen cierra:\n").hasta("niri:falla")
    h = c.hecho()
    assert "cierra:ab1" in h and "cierra:ab2" in h and h.index("sale") > h.index("cierra:ab2"), h
    assert sum(x.startswith("hypr:") for x in h) == 1, h           # no se vuelve a abrir Hyprland: solo la interfaz
    c.sale("niri").fin()
    assert c.estado()["fallas"] == "2", c.estado()


def interfaz_que_nunca_arranca():
    c = Caso(interfaz="nunca nunca").hasta("niri:falla", seg=12).sale("niri").fin()
    assert c.estado()["motivo"] == "interfaz"


def ventana_que_quiere_guardar():
    c = Caso(interfaz="rendida rendida", ventanas="Window ab1 -> editor terca:\n").hasta("quieren guardar", "registro")
    time.sleep(PASO * 6)
    h = "\n".join(c.hecho())
    assert "niri" not in h and "\nsale" not in h and "Super + Shift + Q" in h, h        # nada a la fuerza
    c.sale().hasta("niri:falla").sale("niri").fin()                                      # al cerrar la persona, entra el respaldo


def falla_una_vez_y_la_persona_sale():
    c = Caso(interfaz="rendida nunca").hasta("levanta:")
    c.sale().fin()
    assert c.estado()["fallas"] == "1" and "niri" not in "".join(c.hecho()), (c.estado(), c.hecho())


def se_congelo_dos_veces():
    c = Caso(estado=(ROTAS % HUELLA).replace("interfaz", "congelado")).hasta("niri:falla")
    assert not any(x.startswith("hypr") for x in c.hecho()), c.hecho()
    c.sale("niri").fin()
    assert c.estado()["fallas"] == "2"                                                  # nada cambió: la próxima, igual


def cambiaron_los_paquetes():
    c = Caso(estado=ROTAS % 5).hasta("abrió bien", "registro").sale().fin()
    assert c.estado()["fallas"] == "0" and "niri" not in "".join(c.hecho())


def congelarse_cuenta():
    c = Caso(interfaz="nunca").hasta("hypr:bien")
    time.sleep(PASO * 5)
    assert c.estado() | {"huella": "", "cuando": ""} == {"fallas": "1", "motivo": "congelado", "huella": "", "cuando": ""}, c.estado()


def apagar_no_cuenta():
    c = Caso(interfaz="nunca").hasta("hypr:bien")
    time.sleep(PASO * 5)
    c.p.send_signal(signal.SIGTERM)
    c.fin()
    assert c.estado()["fallas"] == "0", c.estado()
    assert not Path(f"/proc/{(c.g / 'pid-hypr').read_text().strip()}").exists(), "dejó a Hyprland abierto"


def ida_y_vuelta():
    c = Caso().hasta("abrió bien", "registro").pide("respaldo").sale().hasta("niri:eleccion")
    quita = next(x for x in c.hecho() if x.startswith("quita:"))
    assert "WAYLAND_DISPLAY" in quita and "GBM_BACKEND" in quita and "PATH" not in quita and "LANG" not in quita, quita
    c.pide("aunori").sale("niri").hasta("abrió bien", "registro", veces=2)
    c.sale().fin()                                                                       # y ahora sí, a la pantalla de entrada
    assert c.hecho().count("hypr:bien") == 2 and sum(x.startswith("niri") for x in c.hecho()) == 1, c.hecho()


def volver_a_intentar_despues_de_fallar():
    c = Caso("no-abre no-abre bien").hasta("niri:falla").pide("aunori").sale("niri").hasta("abrió bien", "registro").sale().fin()
    assert c.estado()["fallas"] == "0"


def respaldo_directo():
    c = Caso(args=("respaldo",)).hasta("niri:eleccion").sale("niri").fin()
    assert not any(x.startswith("hypr") for x in c.hecho())


def respaldo_sin_grafica_vuelve_a_aunori():
    c = Caso(sin_pantallas=True, idioma="en").hasta("abrió bien", "registro").pide("respaldo").sale().hasta("abrió bien", "registro", veces=2)
    assert any("needs graphics acceleration" in x for x in c.hecho()), c.hecho()
    c.sale().fin()


def nada_abre():
    c = Caso("no-abre no-abre", sin_pantallas=True).fin(1)
    assert c.estado()["fallas"] == "1", c.estado()       # la siguiente vez se vuelve a intentar con Aunori, no solo con el respaldo


def sin_niri():
    c = Caso("no-abre no-abre", sin=("niri",)).fin(1)
    assert "niri no está instalado" in c.registro()


def sin_la_interfaz_de_aunori():
    Caso(interfaz="sin-ella").hasta("hypr:bien").sale().fin()


TECLADO = 'return {\n apariencia = {\n  layout = "no",\n },\n teclado = {\n  layout = "%s",\n  variante = "",\n  modelo = "pc105",\n  opciones = ""\n },\n}\n'


def el_teclado_de_la_persona():
    c = Caso(args=("respaldo",), teclado=TECLADO % "es,us").hasta("niri:eleccion")
    k = (c.g / "config").read_text()
    assert 'layout "es,us"' in k and "grp:alt_shift_toggle" in k and 'include "/usr/share/aunori/respaldo/niri.kdl"' in k, k
    assert (c.g / "con").read_text().strip().endswith("aunori-entrada/niri.kdl")
    c.sale("niri").fin()


def teclado_raro_no_entra():
    c = Caso(args=("respaldo",), teclado=TECLADO % 'es" } spawn "x').hasta("niri:eleccion")
    assert "spawn" not in (c.g / "config").read_text() and "layout" not in (c.g / "config").read_text()
    c.sale("niri").fin()


def configuracion_rechazada():        # si lo de la persona no sirve, la de fábrica
    c = Caso(args=("respaldo",), teclado=TECLADO % "es", config_mala=True).hasta("niri:eleccion")
    assert (c.g / "con").read_text().strip() == "/usr/share/aunori/respaldo/niri.kdl"
    c.sale("niri").fin()


def con_el_disco_lleno():             # justo cuando más falta hace: no poder anotar no impide abrir
    c = Caso("no-abre no-abre", disco_lleno=True).hasta("niri:falla").sale("niri").fin()
    assert not list(c.e.iterdir()), "la prueba no simuló el disco lleno"


def quitaron_su_carpeta():            # el módulo se quitó y se volvió a poner con la sesión abierta
    c = Caso().hasta("abrió bien", "registro")
    for f in c.e.iterdir():
        f.unlink()
    c.e.rmdir()
    c.pide("respaldo").sale().hasta("niri:eleccion").hasta("abre la sesión de respaldo", "registro").sale("niri").fin()


CASOS = [f for f in list(globals().values()) if callable(f) and getattr(f, "__module__", "") == __name__ and f.__name__.islower() and f is not cerrar]


class Entrar(unittest.TestCase):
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
