# SPDX-License-Identifier: GPL-3.0-or-later
"""Base del motor: rutas, resultado, escritura atómica, órdenes del sistema y aunori-raiz."""

from __future__ import annotations

import datetime as dt
import json
import os
import re
import shutil
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

# Quién pide (07 §1); queda en el registro.
ORIGENES = ("shell", "atajo", "sesion", "cli", "asistente")   # asistente: 13


# ── Rutas (02 §4.2) ────────────────────────────────────────────────────────────────────

def ruta_repo() -> Path:
    return Path(__file__).resolve().parents[2]


def xdg_dir(var: str, respaldo: str) -> Path:
    v = os.environ.get(var)
    return Path(v) if v and os.path.isabs(v) else Path.home() / respaldo


def carpeta_xdg(cual: str) -> Path | None:
    """Una de ellas por su papel, sin importar el idioma: «download», «documents», «pictures»…"""
    import re
    try:
        texto = (xdg_dir("XDG_CONFIG_HOME", ".config") / "user-dirs.dirs").read_text(encoding="utf-8")
    except OSError:
        return None
    m = re.search(rf'(?m)^\s*XDG_{cual.upper()}_DIR="([^"]+)"', texto)
    return Path(m[1].replace("$HOME", str(Path.home()))) if m else None


def carpetas_xdg() -> list[Path]:
    """Las carpetas de la persona (Descargas, Documentos…), de user-dirs.dirs, en su idioma. Sin la carpeta personal."""
    import re
    casa = Path.home()
    out: list[Path] = []
    try:
        texto = (xdg_dir("XDG_CONFIG_HOME", ".config") / "user-dirs.dirs").read_text(encoding="utf-8")
    except OSError:
        return out
    for linea in texto.splitlines():
        m = re.match(r'\s*XDG_[A-Z]+_DIR="([^"]*)"', linea)
        if m:
            p = Path(m.group(1).replace("$HOME", str(casa))).expanduser()
            if p != casa and p not in out:
                out.append(p)
    return out


def config_dir() -> Path:
    return xdg_dir("XDG_CONFIG_HOME", ".config") / "aunori"


def state_dir() -> Path:
    return xdg_dir("XDG_STATE_HOME", ".local/state") / "aunori"


def cache_dir() -> Path:
    return xdg_dir("XDG_CACHE_HOME", ".cache") / "aunori"


def runtime_dir() -> Path:
    import tempfile
    v = os.environ.get("XDG_RUNTIME_DIR")
    base = Path(v) if v else Path(tempfile.gettempdir()) / f"aunori-{os.getuid()}"
    return base / "aunori"


def ahora_iso() -> str:
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


# ── Resultado de una orden (07 §1) ─────────────────────────────────────────────────────

@dataclass
class Resultado:
    ok: bool
    mensaje: str
    datos: dict[str, Any] = field(default_factory=dict)

    def como_dict(self) -> dict[str, Any]:
        return {"ok": self.ok, "mensaje": self.mensaje, "datos": self.datos}


# ── XML: lo mismo que xml.sax.saxutils, que tarda 19 ms en cargar ───────────────────────

def escape_xml(t: str) -> str:
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def quoteattr_xml(t: str) -> str:
    t = escape_xml(t).replace("\n", "&#10;").replace("\r", "&#13;").replace("\t", "&#9;")
    return '"' + t.replace('"', "&quot;") + '"'


# ── Escritura atómica (02 §4.3): temporal y renombrar ──────────────────────────────────

def escribir_atomico(ruta: Path, texto: str, modo: int = 0o644) -> None:
    import tempfile
    ruta.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix="." + ruta.name + ".", dir=ruta.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(texto)
            f.flush()
            os.fsync(f.fileno())
        os.chmod(tmp, modo)
        os.replace(tmp, ruta)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def escribir_json(ruta: Path, datos: Any) -> None:
    escribir_atomico(ruta, json.dumps(datos, ensure_ascii=False, indent=1) + "\n")


# ── Órdenes del sistema ────────────────────────────────────────────────────────────────

def ejecutar(cmd: list[str], timeout: float = 10.0, check: bool = False) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, check=check)


def aparte(orden: list[str]) -> list[str]:
    """La orden, para que lo que eche a andar no sea parte de quien la pide: en su propio «scope» de systemd (app.slice).
    Dentro del servicio de la interfaz, del asistente o de un encargo, systemd lo cerraría con él al reiniciarse, caerse o
    terminar: un documento sin guardar, pacman a media actualización, los botones de un aviso, lo que está copiado.
    «--expand-environment=no»: sin eso, un archivo llamado «${algo}.pdf» llega con otro nombre."""
    if os.environ.get("AUNORI_SIN_SISTEMA") == "1" or not shutil.which("systemd-run") \
            or not Path(os.environ.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}", "systemd/private").exists():
        return orden
    return ["systemd-run", "--user", "--scope", "--collect", "--quiet", "--expand-environment=no", "--slice=app.slice", "--", *orden]


def tema_qt() -> str:
    """El tema de Qt para las apps (03 §11): el de la sesión, o el que ella anotó para la interfaz, que lo lleva vacío.
    Sin ninguno, la sesión viene de antes de qt6ct y sigue con el de KDE hasta que se vuelva a entrar."""
    return os.environ.get("QT_QPA_PLATFORMTHEME") or os.environ.get("AUNORI_QT") or "kde"


def entorno_qt() -> dict[str, str]:
    """Lo que una app de Qt necesita para verse como las demás: el tema y quien pinta sus íconos (hypr/lua/09-arranque.lua)."""
    plugins = os.environ.get("QT_PLUGIN_PATH") or os.environ.get("AUNORI_QT_PLUGINS")
    return {"QT_QPA_PLATFORMTHEME": tema_qt(), **({"QT_PLUGIN_PATH": plugins} if plugins else {})}


def lanzar(orden: list[str], *, cwd: str | None = None, env: dict[str, str] | None = None,
           salida: Any = subprocess.DEVNULL) -> subprocess.Popen[bytes]:
    """Echa a andar una app «aparte» y no la espera. El proceso que devuelve es la propia app: systemd-run la apunta y se
    vuelve ella. Solo espera (~15 ms) a que haya salido de aquí: si quien llama es un encargo que termina en ese momento,
    systemd se la llevaba por delante."""
    entorno = dict(os.environ if env is None else env)
    entorno.update({k: entorno.get(k) or v for k, v in entorno_qt().items()})      # la interfaz los lleva vacíos
    entorno.pop("QS_ICON_THEME", None)
    fuera = aparte(orden)
    p = subprocess.Popen(fuera, cwd=cwd, env=entorno, stdin=subprocess.DEVNULL, stdout=salida, stderr=salida, start_new_session=True)
    tope = time.monotonic() + 1.0
    try:
        aqui = Path("/proc/self/cgroup").read_text(encoding="utf-8")
        while fuera is not orden and p.poll() is None and time.monotonic() < tope \
                and Path(f"/proc/{p.pid}/cgroup").read_text(encoding="utf-8") == aqui:
            time.sleep(0.003)
    except OSError:
        pass
    return p


def abrir(cosa: str) -> None:
    """Un archivo, una carpeta o una dirección, con la app que la persona tenga para eso. Sin intérprete de por medio:
    un nombre con $(…) o comillas es solo un nombre."""
    lanzar(["gio", "open", cosa])


def hyprland(pedido: str, espera: float = 1.0) -> str:
    """Lo que contesta Hyprland por su socket («/eval …», «j/clients»): 0.1 ms, contra 4 de lanzar hyprctl. «» si no está."""
    import socket
    firma = os.environ.get("HYPRLAND_INSTANCE_SIGNATURE")
    if not firma or os.environ.get("AUNORI_SIN_SISTEMA") == "1":
        return ""
    base = Path(os.environ.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}") / "hypr" / firma
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as c:
            c.settimeout(espera)
            c.connect(str(base / ".socket.sock"))
            c.sendall(pedido.encode())
            partes = []
            while t := c.recv(65536):
                partes.append(t)
        return b"".join(partes).decode("utf-8", "replace")
    except OSError:
        return ""


def perfiles_energia() -> tuple[str, list[str]]:
    """(el perfil puesto, los que hay) según power-profiles-daemon; ("", []) si no responde. Se le pregunta por el bus
    (2 ms): su orden, powerprofilesctl, es un programa de Python que tarda 70, y esto se consulta cada pocos segundos."""
    try:
        r = ejecutar(["busctl", "--json=short", "get-property", "org.freedesktop.UPower.PowerProfiles", "/org/freedesktop/UPower/PowerProfiles",
                      "org.freedesktop.UPower.PowerProfiles", "ActiveProfile", "Profiles"], timeout=3)
        actual, hay = (json.loads(x)["data"] for x in r.stdout.splitlines())
        return str(actual), [p["Profile"]["data"] for p in hay]
    except (OSError, ValueError, KeyError, TypeError, subprocess.TimeoutExpired):
        pass                                     # uno más viejo, con otro nombre en el bus
    try:
        filas = re.findall(r"^([* ]) ([a-z-]+):", ejecutar(["powerprofilesctl", "list"], timeout=3).stdout or "", re.M)
    except (OSError, subprocess.TimeoutExpired):
        return "", []
    return next((n for m, n in filas if m == "*"), ""), [n for _, n in filas]


def interfaz(*args: str | int) -> None:
    """Un mensaje para la interfaz, sin esperar respuesta (02 §2, canal 3): destino, función y lo que lleve. Lo entrega
    Hyprland al momento y en orden (AUNORI.base.shell); si no contesta, por «qs ipc call». En las pruebas no sale nada."""
    if os.environ.get("AUNORI_SIN_SISTEMA") == "1":
        return
    lua = ",".join(json.dumps(re.sub(r"[\x00-\x08\x0b-\x1f\x7f]", " ", a), ensure_ascii=False) if isinstance(a, str) else str(int(a)) for a in args)
    if hyprland(f"/eval AUNORI.base.shell({lua})") == "ok":
        return
    if shutil.which("qs"):
        subprocess.Popen(["qs", "-c", "aunori", "ipc", "call", *map(str, args)], stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, start_new_session=True)


def avisar(titulo: str, cuerpo: str = "", *, urgencia: str = "normal", icono: str = "dialog-information",
           tipo: str = "") -> None:
    """Un aviso del propio escritorio, sin esperar respuesta. En las pruebas (AUNORI_SIN_SISTEMA) no sale."""
    if os.environ.get("AUNORI_SIN_SISTEMA") == "1" or not shutil.which("notify-send"):
        return
    cmd = ["notify-send", "-a", "Aunori", "-u", urgencia, "-i", icono]
    if tipo:
        cmd += ["-h", f"string:x-aunori-tipo:{tipo}"]
    try:
        subprocess.Popen([*cmd, titulo, cuerpo], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    except OSError:
        pass


def hay_nvidia() -> bool:
    try:
        for d in Path("/sys/bus/pci/devices").iterdir():
            if (d / "vendor").read_text().strip() == "0x10de" and (d / "class").read_text().startswith("0x03"):
                return True
    except OSError:
        pass
    return False


def con_corriente(base: Path = Path("/sys/class/power_supply")) -> bool:
    """¿Hay corriente? Un cargador enchufado (también por USB-C) o un equipo sin batería propia. La pila de
    un ratón o un mando también dice «online», y no cuenta."""
    def leer(f: Path) -> str:
        try:
            return f.read_text().strip()
        except OSError:
            return ""
    propia = False
    for d in base.glob("*"):
        tipo = leer(d / "type")
        if tipo in ("Mains", "USB", "Wireless") and leer(d / "online") == "1":
            return True
        propia = propia or (tipo == "Battery" and leer(d / "scope") != "Device")
    return not propia


# ── aunori-raiz (08 §2): lista cerrada, validada aquí y otra vez allá ──────────────────

AUNORI_RAIZ = Path("/usr/lib/aunori/aunori-raiz")
RE_DESC_INSTANTANEA = re.compile(r"[A-Za-z0-9ÁÉÍÓÚáéíóúÑñÜü -]{1,60}")

# acción → validador de sus argumentos
ACCIONES_RAIZ_PERMITIDAS: dict[str, Any] = {
    "arranque": lambda a: a in (["juegos"], ["trabajo"]),
    "cpu-turbo": lambda a: a in (["on"], ["off"]),
    "cpu-frecuencia-max": lambda a: len(a) == 1 and a[0].isdigit(),
    "gpu-relojes": lambda a: a == ["libre"] or (len(a) == 2 and all(x.isdigit() for x in a)),
    "powerd": lambda a: a in (["on"], ["off"]),
    "perfil-escribir": lambda a: len(a) == 1 and a[0] in ("ahorro", "normal", "alto"),
    "wifi-revisar": lambda a: a == [],
    "instantanea-crear": lambda a: len(a) == 1 and bool(RE_DESC_INSTANTANEA.fullmatch(a[0])),
    "instantanea-listar": lambda a: a == [],
    "logind-tapa": lambda a: len(a) == 1 and a[0] in ("suspender-hibernar", "suspender", "hibernar", "nada"),
    "logind-boton": lambda a: len(a) == 1 and a[0] in ("hibernar", "suspender", "apagar", "nada"),
    "reposo-config": lambda a: len(a) == 2 and a[0] in ("shutdown", "platform") and a[1] in ("5", "10", "15", "30", "60"),
    "entrada-fondo": lambda a: len(a) == 1 and bool(re.fullmatch(r"#[0-9a-f]{6}(,#[0-9a-f]{6}){7}", a[0])),
    "entrada-idioma": lambda a: len(a) == 1 and a[0] in ("es", "en", "pt", "it", "ru"),
    "al-encender": lambda a: a in (["aunori"], ["respaldo"]),
    "teclado-arranque": lambda a: 1 <= len(a) <= 2 and bool(re.fullmatch(r"[a-z]{2,10}(,[a-z]{2,10}){0,3}", a[0]))
                                  and (len(a) == 1 or bool(re.fullmatch(r"[a-z0-9_-]{0,20}", a[1]))),
    "cortafuegos-activar": lambda a: a == [],
    "arranque-tema": lambda a: a == [],                    # la configuración va por la entrada estándar
}


def validar_accion_raiz(accion: str, args: list[str]) -> tuple[bool, str]:
    from . import idioma
    v = ACCIONES_RAIZ_PERMITIDAS.get(accion)
    if v is None:
        return False, idioma.t("«{accion}» no está en la lista de aunori-raiz.", accion=accion)
    if any(x.startswith("-") for x in args) or not v(args):
        return False, idioma.t("Valores no válidos para «{accion}»: {args}.",
                               accion=accion, args=" ".join(args) or idioma.t("(ninguno)"))
    return True, ""


def llamar_raiz(accion: str, *args: str, entrada: bytes | None = None) -> Resultado:
    """Pide una acción a aunori-raiz con pkexec. Sin aunori-raiz instalado, falla (nunca simula)."""
    from . import idioma
    lista = list(args)
    valido, err = validar_accion_raiz(accion, lista)
    if not valido:
        return Resultado(False, err, {"accion": accion, "rechazada": True})
    if not AUNORI_RAIZ.exists():
        return Resultado(False, idioma.t("Falta el módulo «Permisos de sistema»: instálalo en Ajustes › Sistema."), {"accion": accion})
    try:
        if entrada is None:
            r = ejecutar(["pkexec", "--disable-internal-agent", str(AUNORI_RAIZ), accion, *lista], timeout=60)
        else:   # datos por la entrada estándar (p. ej. la imagen de entrada-fondo)
            b = subprocess.run(["pkexec", "--disable-internal-agent", str(AUNORI_RAIZ), accion, *lista],
                               input=entrada, capture_output=True, timeout=60)
            r = subprocess.CompletedProcess(b.args, b.returncode, b.stdout.decode(errors="replace"), b.stderr.decode(errors="replace"))
    except (OSError, subprocess.TimeoutExpired) as e:
        return Resultado(False, idioma.t("aunori-raiz no respondió ({error}).", error=e), {"accion": accion})
    salida = (r.stdout or "").strip()
    if r.returncode != 0:
        return Resultado(False, (r.stderr or salida or idioma.t("aunori-raiz falló.")).strip(), {"accion": accion})
    return Resultado(True, salida or idioma.t("Hecho."), {"accion": accion, "salida": salida})
