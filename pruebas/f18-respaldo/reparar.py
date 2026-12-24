# SPDX-License-Identifier: GPL-3.0-or-later
"""F18: «Reparar Aunori» (02 §5.1). Un Aunori de mentira en una carpeta temporal, con una avería distinta cada vez: se mira
qué dice, qué recomienda y qué corre. sudo, pacman y paru solo anotan; no se instala ni se cambia nada."""
import os
import re
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
D = REPO / "sistema/niri"
ANOTA = 'echo "$(basename "$0") $*" >>"$G/hecho"'
FALSOS = {
    "sudo": ANOTA, "paru": f'[ "$1" = --version ] || {ANOTA}', "paccache": ANOTA, "systemctl": ANOTA, "snapper": "true",
    "pacman": 'case "$1" in -T) cat >/dev/null; echo waybar-de-mentira ;; -Qqo) echo libreria-rota; echo libreria-sana ;; -Si) true ;;\n'
              '-Qkk) echo "warning: libreria-rota: /usr/lib/x.so (SHA256 checksum mismatch)"; echo "warning: libreria-sana: /etc/x (Size mismatch)"; echo "warning: libreria-sana: /usr/lib/y (failed to calculate SHA256 checksum)" ;; esac',
    "df": 'printf "Avail\\n%s\\n%s\\n" "$(cat "$G/libre" 2>/dev/null || echo 90000000)" 90000000',
    # el núcleo que corre siempre está instalado, aunque a este equipo le falte reiniciar
    "uname": 'cat "$G/nucleo" 2>/dev/null && exit; [ "$*" = -r ] && ls /usr/lib/modules | head -n 1 || /usr/bin/uname "$@"',
    "ldd": '[ ! -e "$G/sin-libs" ] || echo "    libaquamarine.so.9 => not found"; echo "    libx.so => /usr/lib/libx.so (0x0)"',
    "Hyprland": 'case "$*" in *verify*) [ -e "$G/lua-mal" ] && echo "error: hyprland.lua:3: attempt to call nil" || echo "config ok" ;; *) echo "Hyprland 0.57" ;; esac',
    "qs": '[ ! -e "$G/qs-mal" ] || { echo "qs: symbol lookup error: undefined symbol _Z" >&2; exit 127; }; echo "quickshell 0.3"',
}


def git(r, *a):
    return subprocess.run(["git", "-C", str(r), "-c", "user.name=x", "-c", "user.email=x@x", *a], check=True, capture_output=True, text=True).stdout.strip()


class Aunori:
    def __init__(self, sin=(), idioma="es", version_anterior=True):
        self.t = Path(tempfile.mkdtemp(prefix="aunori-f18-"))
        self.g, self.bin, self.r = self.t / "guion", self.t / "bin", self.t / "aunori"
        for d in (self.g, self.bin, self.r / "shell", self.r / "hypr", self.r / "motor", self.r / "paquetes", self.t / ".config/aunori",
                  self.t / ".config/quickshell", self.t / ".config/systemd/user", self.t / ".local/bin", self.t / "run"):
            d.mkdir(parents=True)
        for n, x in FALSOS.items():
            if n not in sin:
                self.programa(self.bin / n, x)
        (self.r / "shell/shell.qml").write_text("1\n")
        (self.r / "hypr/hyprland.lua").write_text("1\n")
        (self.r / "aunori-shell.service").write_text("1\n")
        (self.r / "paquetes/base.txt").write_text("# lista\nhyprland\nwaybar-de-mentira   # nota\n")
        self.programa(self.r / "motor/aunori", '[ ! -e "$G/motor-mal" ] || { echo "ImportError: no module gi" >&2; exit 1; }')
        for x in ("instalar", "actualizar"):
            self.programa(self.r / x, ANOTA)
        git(self.t, "init", "-q", str(self.r))
        git(self.r, "add", "-A"), git(self.r, "commit", "-qm", "1"), git(self.r, "tag", "v1")
        if version_anterior:
            (self.r / "shell/shell.qml").write_text("2\n")
            git(self.r, "commit", "-qam", "2"), git(self.r, "tag", "v2"), git(self.r, "update-ref", "ORIG_HEAD", "v1")
        for de, a in ((".config/hypr", "hypr"), (".config/quickshell/aunori", "shell"), (".local/bin/aunori", "motor/aunori"),
                      (".config/systemd/user/aunori-shell.service", "aunori-shell.service")):
            (self.t / de).symlink_to(self.r / a)
        (self.t / ".config/aunori/ajustes.json").write_text('{"idioma": {"codigo": "%s"}}' % idioma)
        e = self.t / ".local/state/aunori/entrada"
        e.mkdir(parents=True)
        (e / "estado").write_text("fallas=2\nmotivo=interfaz\ncuando=2026-12-23T10:20:30\nhuella=1\n")
        self.estado = e / "estado"
        limpio = self.t / "limpio"            # sin los programas de verdad
        limpio.mkdir()
        for x in ("awk", "basename", "bash", "cat", "cut", "dirname", "fold", "git", "grep", "head", "id", "mkdir", "python3", "readlink", "sed", "sort",
                  "tail", "timeout", "tput", "tr", "wc", "xargs", "less", "ls", "env", "sh"):
            if x not in FALSOS:
                (limpio / x).symlink_to(f"/usr/bin/{x}")

    def programa(self, ruta, x):
        ruta.write_text(f"#!/bin/bash\nG={self.g}\n{x}\n")
        ruta.chmod(0o755)

    def pon(self, nombre, valor=""):
        (self.g / nombre).write_text(valor)
        return self

    def corre(self, *teclas, args=()):
        """Una pantalla por cada línea; al acabarse, sale."""
        e = {"HOME": str(self.t), "PATH": f"{self.bin}:{self.t}/limpio", "TERM": "dumb", "COLUMNS": "120", "XDG_RUNTIME_DIR": str(self.t / "run"),
             "AUNORI_RESPALDO": str(D), "LANG": "C.UTF-8", "GIT_CONFIG_GLOBAL": "/dev/null",
             "GIT_AUTHOR_NAME": "x", "GIT_AUTHOR_EMAIL": "x", "GIT_COMMITTER_NAME": "x", "GIT_COMMITTER_EMAIL": "x"}
        p = subprocess.run(["bash", str(D / "reparar"), *args], input="".join(f"{x}\n" for x in teclas), env=e, capture_output=True, text=True, timeout=40)
        self.dice = re.sub(r"\x1b\[[0-9;]*m", "", p.stdout)
        assert p.returncode == 0 and not p.stderr.strip(), (p.returncode, p.stderr[:600])
        return self

    def recomienda(self):
        return re.search(r"^ *\d+  (.*?)  \((?:recomendado|recommended)\)$", self.dice, re.M).group(1)

    def numero(self, texto):
        return re.search(rf"^ *(\d+)  {re.escape(texto)}", self.dice, re.M).group(1)

    def elige(self, texto, *mas):
        return self.corre(self.corre().numero(texto), *mas)

    def hecho(self):
        try:
            return (self.g / "hecho").read_text().splitlines()
        except OSError:
            return []


def todo_bien():
    a = Aunori().corre()
    assert "Todo se ve bien." in a.dice and "falla" not in a.dice and a.recomienda() == "Volver a intentar con Aunori", a.dice
    assert not a.hecho(), "revisar no debe cambiar nada"


def dice_por_que_se_esta_aqui():
    a = Aunori().corre(args=("al-entrar",))
    assert "la interfaz de Aunori no abrió (2026-12-23 10:20)" in a.dice, a.dice


def en_ingles():
    a = Aunori(sin=("qs",), idioma="it").corre(args=("al-entrar",))
    assert "Quickshell is not installed" in a.dice and a.recomienda() == "Reinstall the programs Aunori uses", a.dice


def disco_lleno():
    a = Aunori(sin=("qs",)).pon("libre", "200000")       # aunque falle otra cosa, primero el espacio
    a.corre()
    assert "quedan 195 MB" in a.dice and a.recomienda().startswith("Liberar espacio"), a.dice
    a.elige("Liberar espacio")
    assert a.hecho() == ["sudo paccache -rk1", "sudo paccache -ruk0"], a.hecho()


def nucleo_recien_actualizado():
    a = Aunori().pon("nucleo", "9.9.9-ya-no-esta").corre()
    assert "falta reiniciar" in a.dice and a.recomienda() == "Reiniciar", a.dice


def falta_un_programa():
    a = Aunori(sin=("Hyprland",)).corre()
    assert "Hyprland no está instalado" in a.dice and a.recomienda() == "Volver a instalar los programas que usa Aunori", a.dice
    a.elige("Volver a instalar los programas")
    assert a.hecho() == ["sudo pacman -Syu hyprland libreria-rota quickshell waybar-de-mentira"], a.hecho()


def bibliotecas_a_medias():
    a = Aunori().pon("sin-libs").corre()
    assert "A Hyprland le faltan piezas: libaquamarine.so.9" in a.dice and a.recomienda() == "Actualizar el sistema", a.dice
    a.elige("Actualizar el sistema")
    assert a.hecho() == ["paru -Syu --skipreview"], a.hecho()


def programa_que_no_arranca():
    a = Aunori().pon("qs-mal").corre()
    assert "Quickshell no arranca: qs: symbol lookup error" in a.dice and a.recomienda().startswith("Volver a instalar"), a.dice


def archivos_borrados():
    a = Aunori()
    (a.r / "shell/shell.qml").unlink()
    a.corre()
    assert a.recomienda() == "Volver a aplicar Aunori", a.dice
    a.elige("Volver a aplicar Aunori", "s")
    assert (a.r / "shell/shell.qml").read_text() == "2\n" and a.hecho() == ["instalar --actualizar"], a.hecho()


def cambios_propios_no_se_pierden():
    a = Aunori()
    (a.r / "shell/shell.qml").write_text("mío\n")
    a.corre()
    assert "cambiados o borrados: 1" in a.dice and a.recomienda() == "Volver a intentar con Aunori", a.dice      # se avisa; no es la causa
    a.elige("Volver a aplicar Aunori", "n")
    assert (a.r / "shell/shell.qml").read_text() == "mío\n"
    a.elige("Regresar a la versión anterior", "s")
    assert (a.r / "shell/shell.qml").read_text() == "mío\n" and "no se regresó para no perderlos" in a.dice, a.dice
    a.elige("Volver a aplicar Aunori", "s")
    assert (a.r / "shell/shell.qml").read_text() == "2\n" and "mío" in git(a.r, "stash", "show", "-p"), "se perdió lo suyo"
    assert "Regresar a la versión anterior de Aunori (v1)" in a.corre().dice, "guardar aparte hizo olvidar cuál era la anterior"


def enlace_roto():
    a = Aunori()
    (a.t / ".local/bin/aunori").unlink()
    a.corre()
    assert "~/.local/bin/aunori" in a.dice and a.recomienda() == "Volver a aplicar Aunori", a.dice


def la_version_nueva_falla():
    a = Aunori().pon("motor-mal").corre()
    assert "ImportError: no module gi" in a.dice and a.recomienda() == "Regresar a la versión anterior de Aunori (v1)", a.dice
    a.elige("Regresar a la versión anterior", "n")
    assert git(a.r, "describe", "--tags") == "v2" and not a.hecho(), "regresó sin permiso"
    a.elige("Regresar a la versión anterior", "s")
    assert git(a.r, "describe", "--tags") == "v1" and a.hecho() == ["instalar --actualizar"], a.hecho()
    assert "Regresar a la versión anterior" not in a.corre().dice, "ya se regresó: no hay otra anterior que ofrecer"


def configuracion_mala_sin_version_anterior():
    a = Aunori(version_anterior=False).pon("lua-mal").corre()
    assert "hyprland.lua:3" in a.dice and a.recomienda() == "Actualizar el sistema" and "Regresar" not in a.dice, a.dice


def datos_danados():
    a = Aunori()
    (a.t / ".config/aunori/tareas.json").write_text("{")
    assert "~/.config/aunori/tareas.json" in a.corre().dice, a.dice


def volver_a_intentar():
    a = Aunori().elige("Volver a intentar con Aunori")
    assert "fallas=0" in a.estado.read_text() and "La próxima vez que entres se abrirá Aunori" in a.dice, a.dice


def textos_en_ingles():
    hay = set(re.findall(r'^\s+\["((?:[^"\\]|\\.)*)"\]="', (D / "comun.sh").read_text(), re.M))
    usa = set()
    for f in ("respaldo", "reparar", "comun.sh"):
        s = (D / f).read_text()
        usa |= set(re.findall(r'(?<![\w-])t "((?:[^"\\]|\\.)*)"', s))
    assert not usa - hay, f"sin inglés: {usa - hay}"
    assert not hay - usa, f"ya no se usan: {hay - usa}"


NO = {git}
CASOS = [f for f in list(globals().values()) if callable(f) and getattr(f, "__module__", "") == __name__ and f.__name__.islower() and f not in NO]


class Reparar(unittest.TestCase):
    def test_todos_los_casos(self):
        def corre(f):
            try:
                f()
                return f.__name__, ""
            except Exception as e:  # noqa: BLE001 — cualquier tropiezo es una falla del caso
                return f.__name__, f"{type(e).__name__}: {e}"[:1500]
        quiere = [f for f in CASOS if len(sys.argv) < 2 or f.__name__ in sys.argv[1:]]
        with ThreadPoolExecutor(8) as ex:
            for nombre, mal in ex.map(corre, quiere):
                print(f"  {'MAL ' if mal else 'bien'} {nombre.replace('_', ' ')}", flush=True)
                with self.subTest(nombre):
                    self.assertEqual(mal, "")


if __name__ == "__main__":
    unittest.main(argv=sys.argv[:1])
