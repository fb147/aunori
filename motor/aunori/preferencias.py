# SPDX-License-Identifier: GPL-3.0-or-later
"""Las acciones que faltaban para Ajustes (05 §16, 07 §1.1): entrada, fecha, accesibilidad, apps,
almacenamiento, privacidad, inactividad, sistema, y lo fino de red, Bluetooth y sonido.

Las preferencias propias viven en ajustes.json (secciones entrada, fecha, accesibilidad, energia,
apps); lo que es del sistema se lee y se cambia con su herramienta (timedatectl, nmcli,
bluetoothctl, wpctl, xdg-mime, udisksctl). «aunori ajustes estado» lo junta todo para la ventana.
"""

from __future__ import annotations

import os
import json
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any

from . import __version__, accesos, al_entrar, datos, idioma, wifi
from .acciones import accion
from .base import Resultado, cache_dir, config_dir, ejecutar

FABRICA: dict[str, dict[str, Any]] = {
    "entrada": {"tasa": 25, "retardo": 600, "natural": False, "toque": True, "escribiendo": True,
                "sensibilidad": 0.0, "numlock": True, "teclado": None,
                "zurdo": False, "natural_raton": False, "plana": False,    # ratón
                "touchpad_raton": False},                                  # se apaga con un ratón conectado (hypr/lua/02-entrada.lua)
    "fecha": {"24h": True, "semana": "lunes", "grados": "c"},
    "accesibilidad": {"zoom": 1.0, "texto": 100, "cursor": 24, "contraste": False},
    "energia": {"atenuar": 9, "bloquear": 10, "pantalla": 11, "suspender": 15, "suspender_enchufado": 0},
    "apps": {"silenciadas": []},
    "primer_uso": {"hecho": False, "nombre": "", "recorrido": True, "apoyo": True, "llegada": True, "reabrir": True},
    "idioma": {"codigo": ""},
}
CATEGORIAS = {   # apps predeterminadas: tipo → tipos MIME (10, 07 «apps.predeterminada»)
    "navegador": ["x-scheme-handler/http", "x-scheme-handler/https", "text/html"],
    "correo": ["x-scheme-handler/mailto"],
    "pdf": ["application/pdf"],
    "imagenes": ["image/png", "image/jpeg", "image/webp", "image/gif"],
    "video": ["video/mp4", "video/x-matroska", "video/webm"],
    "musica": ["audio/mpeg", "audio/flac", "audio/ogg"],
    "archivos": ["inode/directory"],
    "texto": ["text/plain"],
}


# ── Utilidades ───────────────────────────────────────────────────────────────────────────

def _aj() -> dict[str, Any]:
    return datos.cargar("ajustes")[0]


def seccion(nombre: str) -> dict[str, Any]:
    s = {**FABRICA[nombre], **(_aj().get(nombre) or {})}
    if nombre == "idioma" and not s.get("codigo"):
        s["codigo"] = idioma.detectar()
    return s


def _guardar(nombre: str, v: dict[str, Any]) -> None:
    a = _aj()
    a[nombre] = v
    datos.guardar("ajustes", a)


def _si(x: str) -> bool:
    v = x.strip().lower()
    if v in ("sí", "si", "on", "true", "1", "yes", "y", "sim", "sì", "да", "д"):
        return True
    if v in ("no", "off", "false", "0", "não", "nao", "нет", "н"):
        return False
    raise ValueError(idioma.t("Di sí o no."))


def _numero(x: str, lo: float, hi: float, que: str) -> float:
    try:
        n = float(x)
    except ValueError:
        raise ValueError(idioma.t("{que}: un número.", que=idioma.t(que))) from None
    if not lo <= n <= hi:
        raise ValueError(idioma.t("{que}: entre {lo} y {hi}.", que=idioma.t(que), lo=f"{lo:g}", hi=f"{hi:g}"))
    return n


def _correr(cmd: list[str], que: str, timeout: float = 20) -> str:
    if not shutil.which(cmd[0]):
        raise RuntimeError(idioma.t("No está instalado {cmd}: no se puede {que}.", cmd=cmd[0], que=idioma.t(que)))
    r = ejecutar(cmd, timeout=timeout)
    if r.returncode != 0:
        raise RuntimeError(idioma.t("No se pudo {que}: {error}",
                                    que=idioma.t(que), error=(r.stderr or r.stdout).strip()[:200]))
    return r.stdout


def _hypr_generar() -> None:
    from . import hypr
    try:
        hypr.generar()
    except Exception:  # noqa: BLE001 — sin Hyprland (pruebas): queda guardado
        pass


_ULTIMO: dict[str, list[str]] = {}

# Cada preferencia, como se llama en Ajustes: «desplazamiento natural sí», no «natural sí»
_NOMBRES = {
    "tasa": "Repeticiones por segundo", "retardo": "Espera antes de repetir (ms)", "natural": "Desplazamiento natural",
    "toque": "Tocar para hacer clic", "escribiendo": "Desactivar al escribir", "touchpad_raton": "Apagar con un ratón conectado",
    "sensibilidad": "Sensibilidad", "numlock": "Bloq Num al iniciar", "teclado": "Distribución", "zurdo": "Para zurdos",
    "natural_raton": "Rueda al revés", "plana": "Aceleración plana", "24h": "Reloj de 24 horas", "semana": "La semana empieza en", "grados": "Temperatura en",
    "zoom": "Lupa", "texto": "Tamaño del texto", "cursor": "Tamaño del cursor", "contraste": "Más contraste",
    "atenuar": "Atenuar la pantalla", "bloquear": "Bloquear", "pantalla": "Apagar la pantalla", "suspender": "Suspender", "suspender_enchufado": "Suspender enchufado", "silenciadas": "Apps silenciadas",
}


def _nombre_de(clave: str) -> str:
    """En minúscula tras los dos puntos, salvo que sea un nombre propio («Bloq Num», «Num Lock»)."""
    n = idioma.t(_NOMBRES.get(clave, clave))
    segunda = (n.split() + ["", ""])[1]
    return n if segunda[:1].isupper() or n[1:2].isupper() else n[:1].lower() + n[1:]


def _cambio_seccion(id_: str, area: str, orden: str, resumen: str, uso: str, nombre: str,
                    hacer, despues=None, describir=None, nota: str = "") -> None:
    """Una preferencia de ajustes.json: validar calcula la sección nueva; Deshacer la devuelve."""
    def aplicar(v: dict[str, Any]) -> None:
        antes = seccion(nombre)
        _guardar(nombre, v)
        if despues:
            try:
                despues(v)
            except Exception:
                _guardar(nombre, antes)
                raise
    def validar(args: list[str]) -> dict[str, Any]:
        antes = seccion(nombre)
        v = hacer(dict(antes), args)
        _ULTIMO[nombre] = [k for k in v if v[k] != antes.get(k)]
        return v

    def describir_(v: Any) -> str:   # solo lo que cambió: «natural sí»
        if not isinstance(v, dict):
            return str(v)
        claves = _ULTIMO.get(nombre) or []
        if not claves:
            return idioma.t("como estaba")
        def f(x: Any) -> str:
            if isinstance(x, bool):
                return idioma.t("sí" if x else "no")
            if x == 0 and nombre == "energia":
                return idioma.t("nunca")
            if isinstance(x, list):
                return ", ".join(x) or idioma.t("ninguna")
            if isinstance(x, dict):                    # el teclado: «us,latam»
                return " ".join(str(y) for y in x.values() if y)
            return {"lunes": idioma.t("Lunes"), "domingo": idioma.t("Domingo")}.get(x, str(x))
        return ", ".join(f"{_nombre_de(k)} {f(v[k])}" for k in claves if k in v)
    accion(id=id_, area=area, orden=orden, resumen=resumen, uso=uso,
           validar=validar, leer=lambda: seccion(nombre),
           aplicar=aplicar, verificar=lambda v: seccion(nombre) == v, describir=describir or describir_, nota=nota)


# ── Entrada: teclado, ratón y touchpad (aplicado por hypr/lua/02-entrada.lua) ────────────

def _repeticion(s, args):
    if len(args) != 2:
        raise ValueError(idioma.t("Uso: aunori entrada repeticion <tasa 10–60> <retardo 150–1000>."))
    s["tasa"] = int(_numero(args[0], 10, 60, "La tasa"))
    s["retardo"] = int(_numero(args[1], 150, 1000, "El retardo"))
    return s


def _touchpad(s, args):
    if len(args) != 2 or args[0] not in ("natural", "toque", "escribiendo", "raton"):
        raise ValueError(idioma.t("Uso: aunori entrada touchpad <natural|toque|escribiendo|raton> <sí|no>."))
    s["touchpad_raton" if args[0] == "raton" else args[0]] = _si(args[1])
    return s


_RATON = {"zurdo": "zurdo", "natural": "natural_raton", "plana": "plana"}


def _raton(s, args):
    """Sensibilidad (−1 a 1) o: zurdo (botones al revés), natural (rueda al revés)
    y plana (aceleración plana: el puntero recorre lo mismo que la mano, como prefieren en los juegos)."""
    if len(args) == 2 and args[0] in _RATON:
        s[_RATON[args[0]]] = _si(args[1])
        return s
    if len(args) != 1:
        raise ValueError(idioma.t("Uso: aunori entrada raton <sensibilidad −1 a 1>, o raton <zurdo|natural|plana> <sí|no>."))
    s["sensibilidad"] = round(_numero(args[0], -1, 1, "La sensibilidad"), 2)
    return s


def _numlock(s, args):
    s["numlock"] = _si(args[0] if args else "")
    return s


def _teclado(s, args):
    if not args or not re.fullmatch(r"[a-z]{2,10}(,[a-z]{2,10})*", args[0]):
        raise ValueError(idioma.t("Uso: aunori entrada teclado <distribución, p. ej. latam o us,es> [variante]."))
    s["teclado"] = {"layout": args[0], "variante": args[1] if len(args) > 1 else ""}
    return s


for _o, _f, _u, _n in (
        ("repeticion", _repeticion, "<tasa 10–60> <retardo 150–1000>", "cuántas veces por segundo se repite una tecla y a los cuántos ms empieza"),
        ("touchpad", _touchpad, "<natural|toque|escribiendo|raton> <sí|no>", "natural: desplazarse al revés; toque: tocar es clic; escribiendo: se apaga al escribir; raton: se apaga con un ratón conectado"),
        ("raton", _raton, "<sensibilidad −1 a 1> | <zurdo|natural|plana> <sí|no>", "0 es la normal; zurdo cambia los botones; plana: sin aceleración"),
        ("numlock", _numlock, "<sí|no>", "números del teclado encendidos al entrar"),
        ("teclado", _teclado, "<distribución> [variante]", "latam, es, us… o varias: us,latam")):
    _cambio_seccion(f"entrada.{_o}", "entrada", _o, "Teclado y ratón", _u, "entrada", _f, lambda v: _hypr_generar(), nota=_n)


# ── El teclado al desbloquear el disco ─────────────────────────────────────

def teclado_actual() -> tuple[str, str]:
    """La distribución de la sesión: la elegida en Ajustes o, si no, la detectada al instalar."""
    t = (seccion("entrada") or {}).get("teclado") or {}
    if not t.get("layout"):
        try:
            t = json.loads((config_dir() / "hardware.json").read_text()).get("teclado") or {}
        except (OSError, ValueError):
            t = {}
    return t.get("layout") or "us", t.get("variante") or ""


_CONSOLA_A_XKB = {
    "la-latin1": "latam", "es": "es", "us": "us", "uk": "gb", "br-abnt2": "br",
    "pt-latin1": "pt", "fr-latin1": "fr", "de-latin1": "de", "it": "it",
}


def teclado_disco() -> str:
    """La que usa hoy la contraseña del disco (/etc/vconsole.conf)."""
    try:
        t = Path("/etc/vconsole.conf").read_text()
    except OSError:
        return ""
    m = re.search(r"^XKBLAYOUT=(\S+)", t, re.M)
    if m:
        return m.group(1)
    m = re.search(r"^KEYMAP=(\S+)", t, re.M)
    return _CONSOLA_A_XKB.get(m.group(1), m.group(1)) if m else ""


def _arranque_aplicar(_v: Any) -> None:
    from .base import llamar_raiz
    layout, variante = teclado_actual()
    r = llamar_raiz("teclado-arranque", layout, *([variante] if variante else []))
    if not r.ok:
        raise RuntimeError(r.mensaje)


accion(id="entrada.arranque", area="entrada", orden="arranque", resumen="Teclado al desbloquear el disco",
       uso="", validar=lambda a: True, leer=teclado_disco, aplicar=_arranque_aplicar, deshacible=False,
       verificar=lambda v: teclado_disco().split(",")[0] == teclado_actual()[0].split(",")[0],
       describir=lambda v: idioma.t("la misma distribución que la sesión"))


# ── Fecha e idioma ───────────────────────────────────────────────────────────────────────

def _fecha_pref(s, args):
    if len(args) != 2 or args[0] not in ("24h", "semana", "grados"):
        raise ValueError(idioma.t("Uso: aunori fecha formato <24h sí|no · semana lunes|domingo · grados c|f>."))
    if args[0] == "24h":
        s["24h"] = _si(args[1])
    elif args[0] == "grados":
        if args[1].lower() not in ("c", "f"):
            raise ValueError(idioma.t("Los grados son c (Celsius) o f (Fahrenheit)."))
        s["grados"] = args[1].lower()
    elif args[1] in ("lunes", "domingo"):
        s["semana"] = args[1]
    else:
        raise ValueError(idioma.t("La semana empieza en lunes o domingo."))
    return s


def segun_region() -> str:
    """En una instalación nueva, el reloj, la semana y los grados como se usan en el país del sistema (glibc lo sabe)."""
    a = _aj()
    if "fecha" in a or (a.get("primer_uso") or {}).get("hecho") or a.get("ubicacion"):
        return ""
    try:
        t = ejecutar(["locale", "-k", "first_weekday", "measurement", "t_fmt"], timeout=3).stdout
    except (OSError, subprocess.TimeoutExpired):
        return ""
    k = dict(re.findall(r'^(\w+)="?([^"\n]*)"?$', t, re.M))
    v = {"24h": not re.search(r"%[rIp]", k.get("t_fmt", "")), "semana": "domingo" if k.get("first_weekday") == "1" else "lunes",
         "grados": "f" if k.get("measurement") == "2" else "c"}
    if v == FABRICA["fecha"]:
        return ""
    _guardar("fecha", v)
    return ", ".join(f"{x}={y}" for x, y in v.items())


def _actualizar_hyprlock() -> None:
    if os.environ.get("AUNORI_SIN_SISTEMA"):
        return
    try:
        from . import apariencia
        ap = apariencia.ajustes()["apariencia"]
        ga = apariencia._tema("generar_apps")
        gp = apariencia._tema("generar_paletas")
        dia = gp.paleta_dia(ap["paisaje"], ap["variante"], gp.fuente())
        ga._escribir(ga.CACHE.parent / "hyprlock.conf", ga.hyprlock(dia))
    except Exception:  # noqa: BLE001 — si aún no hay caché de tema, no falla
        pass


_cambio_seccion("fecha.formato", "fecha", "formato", "Formato de fecha", "24h <sí|no> | semana <lunes|domingo> | grados <c|f>", "fecha", _fecha_pref,
                lambda _v: _actualizar_hyprlock())


def _timedate() -> dict[str, str]:
    try:
        out = ejecutar(["timedatectl", "show"], timeout=5).stdout
    except (OSError, subprocess.TimeoutExpired):
        return {}
    return dict(l.split("=", 1) for l in out.splitlines() if "=" in l)


def _zonas() -> list[str]:
    try:
        return ejecutar(["timedatectl", "list-timezones"], timeout=5).stdout.split()
    except (OSError, subprocess.TimeoutExpired):
        return []


def _val_zona(args):
    if len(args) != 1 or args[0] not in _zonas():
        raise ValueError(idioma.t("Zona horaria desconocida: escribe una como America/Mexico_City."))
    return args[0]


accion(id="fecha.zona", area="fecha", orden="zona", resumen="Zona horaria", uso="<Región/Ciudad>",
       validar=_val_zona, leer=lambda: _timedate().get("Timezone", ""),
       aplicar=lambda v: _correr(["timedatectl", "set-timezone", v], "cambiar la zona", timeout=60),
       verificar=lambda v: _timedate().get("Timezone") == v, describir=str)
accion(id="fecha.ntp", area="fecha", orden="ntp", resumen="Hora automática", uso="<sí|no>",
       validar=lambda a: _si(a[0] if a else ""), leer=lambda: _timedate().get("NTP") == "yes",
       aplicar=lambda v: _correr(["timedatectl", "set-ntp", "true" if v else "false"], "cambiar la hora automática", timeout=60),
       verificar=lambda v: (_timedate().get("NTP") == "yes") == v, describir=lambda v: idioma.t("sí") if v else idioma.t("no"))


# ── Accesibilidad ────────────────────────────────────────────────────────────────────────

def _acc(s, args):
    if len(args) != 2 or args[0] not in ("zoom", "texto", "cursor", "contraste"):
        raise ValueError(idioma.t("Uso: aunori acc ajustar <zoom 1–4 · texto 90|100|115|130 · cursor 24|32|48 · contraste sí|no>."))
    k, x = args[0], args[1].lower().rstrip("%").strip()
    pasos = {"zoom": [1 + i / 4 for i in range(13)], "texto": [90, 100, 115, 130], "cursor": [24, 32, 48]}.get(k)
    if pasos and x in ("mas", "más", "+", "menos", "-", "−"):       # el siguiente que hay
        sube, ahora = x in ("mas", "más", "+"), float(s[k])
        otros = [p for p in pasos if (p > ahora if sube else p < ahora)]
        x = f"{(min(otros) if sube else max(otros)) if otros else ahora:g}"
    if k == "zoom":
        s["zoom"] = round(_numero(x, 1, 4, "El zoom"), 2)
    elif k == "texto":
        if x not in ("90", "100", "115", "130"):
            raise ValueError(idioma.t("Tamaño del texto: 90, 100, 115 o 130 %."))
        s["texto"] = int(x)
    elif k == "cursor":
        if x not in ("24", "32", "48"):
            raise ValueError(idioma.t("Cursor: 24, 32 o 48 px."))
        s["cursor"] = int(x)
    else:
        s["contraste"] = _si(x)
    return s


def _despues_acc(v: dict[str, Any]) -> None:
    _hypr_generar()
    if os.environ.get("AUNORI_SIN_SISTEMA"):
        return
    px = int(v.get("cursor", 24))
    if shutil.which("gsettings"):
        ejecutar(["gsettings", "set", "org.gnome.desktop.interface", "cursor-size", str(px)], timeout=5)
    try:
        cursor = (cache_dir() / "apps" / "cursor.txt").read_text(encoding="utf-8").strip()
    except OSError:
        cursor = ""
    if cursor and shutil.which("hyprctl"):
        ejecutar(["hyprctl", "setcursor", cursor, str(px)], timeout=3)


_cambio_seccion("acc.ajustar", "acc", "ajustar", "Accesibilidad", "zoom <1–4|mas|menos> | texto <90|100|115|130|mas|menos> | cursor <24|32|48> | contraste <sí|no>",
                "accesibilidad", _acc, _despues_acc)


# ── Inactividad (hypridle, módulo «reposo») ──────────────────────────────────────────────

def ruta_inactividad() -> Path:
    return cache_dir() / "hypridle.conf"


def escribir_inactividad(e: dict[str, Any]) -> Path:
    """La configuración de hypridle con los minutos de Ajustes › Energía; 0 = nunca."""
    from .base import ruta_repo
    susp = ruta_repo() / "modulos" / "reposo" / "suspender-con-bateria"
    antes = ruta_repo() / "modulos" / "reposo" / "antes-de-dormir"
    desp = ruta_repo() / "modulos" / "reposo" / "al-despertar"
    lock_cmd = str(ruta_repo() / "motor" / "bin" / "aunori-bloquear")
    before_sleep = str(antes) if antes.exists() else "loginctl lock-session"
    after_sleep = str(desp) if desp.exists() else "hyprctl dispatch 'hl.dsp.dpms({action = \"on\"})'"
    partes = ["# GENERADO por aunori (Ajustes › Energía): no editar.",
              "general {", f"    lock_cmd = {lock_cmd}", f"    before_sleep_cmd = {before_sleep}",
              f"    after_sleep_cmd = {after_sleep}", "    inhibit_sleep = 3", "}"]
    def oyente(minutos, al, vuelta=""):
        if minutos:
            partes.extend(["listener {", f"    timeout = {int(minutos * 60)}", f"    on-timeout = {al}"]
                          + ([f"    on-resume = {vuelta}"] if vuelta else []) + ["}"])
    oyente(e["atenuar"], "qs -c aunori ipc call isla penumbra true", "qs -c aunori ipc call isla penumbra false")
    oyente(e["bloquear"], "loginctl lock-session")
    oyente(e["pantalla"], "hyprctl dispatch 'hl.dsp.dpms({action = \"off\"})'", "hyprctl dispatch 'hl.dsp.dpms({action = \"on\"})'")
    oyente(e["suspender"], str(susp))
    oyente(e.get("suspender_enchufado", 0), str(susp.with_name("suspender-enchufado")))
    p = ruta_inactividad()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("\n".join(partes) + "\n", encoding="utf-8")
    return p


def _reiniciar_inactividad(e: dict[str, Any]) -> None:
    escribir_inactividad(e)
    if ejecutar(["systemctl", "--user", "is-active", "--quiet", "aunori-inactividad"], timeout=5).returncode == 0:
        ejecutar(["systemctl", "--user", "restart", "aunori-inactividad"], timeout=10)


def _inactividad(s, args):
    if len(args) != 2 or args[0] not in ("atenuar", "bloquear", "pantalla", "suspender", "suspender-enchufado"):
        raise ValueError(idioma.t("Uso: aunori energia inactividad <atenuar|bloquear|pantalla|suspender|suspender-enchufado> <minutos|nunca>."))
    s[args[0].replace("-", "_")] = 0 if args[1] == "nunca" else int(_numero(args[1], 1, 240, "Los minutos"))
    return s


_cambio_seccion("energia.inactividad", "energia", "inactividad", "Inactividad", "<atenuar|bloquear|pantalla|suspender|suspender-enchufado> <minutos|nunca>",
                "energia", _inactividad, _reiniciar_inactividad, nota="a los cuántos minutos sin usarla; pantalla: se apaga")


# ── Reposo del equipo por aunori-raiz (tapa, botón, hibernación) ─────────────────────────

_LOGIND_CONF = Path("/etc/systemd/logind.conf.d/90-aunori.conf")
_SLEEP_CONF = Path("/etc/systemd/sleep.conf.d/90-aunori.conf")
_TAPA_REV = {"sleep": "suspender-hibernar", "suspend": "suspender", "hibernate": "hibernar", "ignore": "nada"}
_BOTON_REV = {"hibernate": "hibernar", "suspend": "suspender", "poweroff": "apagar", "ignore": "nada"}
_MINUTOS_HIB = ("5", "10", "15", "30", "60")
_MODOS_HIB = ("shutdown", "platform")


def _ini(ruta: Path) -> dict[str, str]:
    vals: dict[str, str] = {}
    try:
        for linea in ruta.read_text(encoding="utf-8", errors="replace").splitlines():
            if "=" in linea and not linea.lstrip().startswith(("#", "[")):
                k, v = linea.split("=", 1)
                vals[k.strip()] = v.strip()
    except OSError:
        pass
    return vals


def _tiene_tapa() -> bool:
    lid = Path("/proc/acpi/button/lid")
    return lid.is_dir() and any(lid.iterdir())


def _reposo_config() -> dict[str, Any]:
    l = _ini(_LOGIND_CONF)
    s = _ini(_SLEEP_CONF)
    mins_raw = re.sub(r"\D", "", s.get("HibernateDelaySec", ""))
    return {
        "tapa": _TAPA_REV.get(l.get("HandleLidSwitch", ""), ""),
        "boton": _BOTON_REV.get(l.get("HandlePowerKey", ""), ""),
        "hibernar_modo": s.get("HibernateMode", "") if s.get("HibernateMode", "") in _MODOS_HIB else "",
        "hibernar_min": int(mins_raw) if mins_raw.isdigit() else 0,
        "configurado_logind": _LOGIND_CONF.exists(),
        "configurado_sleep": _SLEEP_CONF.exists(),
    }


def _reposo_diario() -> list[dict[str, Any]]:
    from . import reposo
    return reposo.diario()


def _val_tapa(args: list[str]) -> str:
    if len(args) != 1 or args[0] not in _TAPA_REV.values():
        raise ValueError(idioma.t("Uso: aunori energia tapa <suspender-hibernar|suspender|hibernar|nada>."))
    return args[0]


def _val_boton(args: list[str]) -> str:
    if len(args) != 1 or args[0] not in _BOTON_REV.values():
        raise ValueError(idioma.t("Uso: aunori energia boton <hibernar|suspender|apagar|nada>."))
    return args[0]


def _val_hibernar_tras(args: list[str]) -> dict[str, str]:
    c = _reposo_config()
    modo_actual = c["hibernar_modo"] or "platform"
    min_actual = str(c["hibernar_min"]) if str(c["hibernar_min"]) in _MINUTOS_HIB else "10"
    if len(args) == 1 and args[0] in _MINUTOS_HIB:
        return {"modo": modo_actual, "minutos": args[0]}
    if len(args) == 1 and args[0] in _MODOS_HIB:
        return {"modo": args[0], "minutos": min_actual}
    if len(args) == 2 and args[0] in _MODOS_HIB and args[1] in _MINUTOS_HIB:
        return {"modo": args[0], "minutos": args[1]}
    raise ValueError(idioma.t("Uso: aunori energia hibernar-tras <5|10|15|30|60> | <shutdown|platform> [minutos]."))


def _aplicar_raiz(accion_raiz: str, *args: str) -> None:
    from .base import llamar_raiz
    r = llamar_raiz(accion_raiz, *args)
    if not r.ok:
        raise RuntimeError(r.mensaje)


accion(id="ene.tapa", area="energia", orden="tapa", resumen="Tapa cerrada",
       uso="<suspender-hibernar|suspender|hibernar|nada>", validar=_val_tapa,
       leer=lambda: _reposo_config()["tapa"] or None,
       aplicar=lambda v: _aplicar_raiz("logind-tapa", v) if v else None,
       verificar=lambda v: v is None or _reposo_config()["tapa"] == v, describir=str)
accion(id="ene.boton", area="energia", orden="boton", resumen="Botón de encendido",
       uso="<hibernar|suspender|apagar|nada>", validar=_val_boton,
       leer=lambda: _reposo_config()["boton"] or None,
       aplicar=lambda v: _aplicar_raiz("logind-boton", v) if v else None,
       verificar=lambda v: v is None or _reposo_config()["boton"] == v, describir=str)
accion(id="ene.hibernar_tras", area="energia", orden="hibernar-tras", resumen="Suspender a hibernar",
       uso="<5|10|15|30|60|shutdown|platform>", validar=_val_hibernar_tras,
       leer=lambda: (lambda c: {"modo": c["hibernar_modo"], "minutos": str(c["hibernar_min"])}
                     if c["hibernar_modo"] and str(c["hibernar_min"]) in _MINUTOS_HIB else None)(_reposo_config()),
       aplicar=lambda v: _aplicar_raiz("reposo-config", v["modo"], v["minutos"]) if v else None,
       verificar=lambda v: v is None or (
           _reposo_config()["hibernar_modo"] == v["modo"] and str(_reposo_config()["hibernar_min"]) == v["minutos"]),
       describir=lambda v: idioma.t("{minutos} min ({modo})", minutos=v["minutos"], modo=v["modo"]) if isinstance(v, dict) else str(v))


# ── Apps ─────────────────────────────────────────────────────────────────────────────────

def _vistas_desktop() -> tuple[dict[str, dict[str, str]], dict[str, str]]:
    vistas = accesos.todos()
    visibles_id: dict[str, str] = {}
    for nombre, c in sorted(vistas.items()):
        if c.get("NoDisplay") != "true" and c.get("Hidden") != "true":
            visto = accesos.nombre(c, nombre)
            if visto not in visibles_id or nombre.startswith("org.kde."):
                visibles_id[visto] = nombre
    return vistas, visibles_id


def candidatas() -> dict[str, list[dict[str, str]]]:
    """Por tipo, las apps que dicen abrirlo (MimeType de su .desktop), sin las ocultas.
    Lo lee el motor: Quickshell no expone el MimeType de las apps."""
    vistas, visibles_id = _vistas_desktop()
    # Algunas apps declaran sus tipos en lanzadores ocultos (Okular: okularApplication_pdf.desktop);
    # cuentan si se llaman igual que una app visible y se mapean a su .desktop principal (org.kde.okular.desktop)
    r: dict[str, list[dict[str, str]]] = {t: [] for t in CATEGORIAS}
    for nombre, c in sorted(vistas.items(), key=lambda x: x[1].get("Name", x[0]).lower()):
        if c.get("Hidden") == "true" or not c.get("MimeType"):
            continue
        visto = accesos.nombre(c, nombre)
        if c.get("NoDisplay") == "true":
            if visto not in visibles_id:
                continue
            app_id = visibles_id[visto]
        else:
            app_id = nombre
        mimes = set(c["MimeType"].split(";"))
        for t, lista in CATEGORIAS.items():
            if t in ("navegador", "correo") and c.get("Terminal") == "true":
                continue   # un editor de terminal que abre HTML no es un navegador
            if mimes & set(lista) and all(x["nombre"] != visto for x in r[t]):
                r[t].append({"id": app_id, "nombre": visto})
    return r


# Lo que se propone cuando nadie eligió, en orden: sin esto manda la primera app que acepta el tipo, y las fotos se
# abrían en Okular, los PDF en GIMP y el texto en LibreOffice Writer. Los primeros son los de «basicas» (10 §7).
SENSATAS = {
    "pdf": ["org.kde.okular.desktop", "org.gnome.Papers.desktop", "org.gnome.Evince.desktop", "org.pwmt.zathura.desktop"],
    "imagenes": ["org.kde.gwenview.desktop", "org.gnome.Loupe.desktop", "org.gnome.eog.desktop", "imv.desktop"],
    "video": ["org.kde.haruna.desktop", "org.gnome.Showtime.desktop", "vlc.desktop", "mpv.desktop"],
    "musica": ["org.kde.haruna.desktop", "vlc.desktop", "mpv.desktop", "org.kde.elisa.desktop"],
    "texto": ["org.kde.kate.desktop", "org.kde.kwrite.desktop", "org.gnome.TextEditor.desktop", "com.microsoft.VSCode.desktop"],
    "correo": ["org.mozilla.Thunderbird.desktop", "thunderbird.desktop", "org.gnome.Evolution.desktop", "org.kde.kmail2.desktop", "zen.desktop"],
}
# Lo demás que abre la misma app: el .mov y el .avi van con el .mp4, y la foto del teléfono (.heic) con el .png
_FAMILIA = {"imagenes": lambda t: t.startswith("image/") and not re.search(r"eps|djvu|fax|xcf|openraster|psd", t),
            "video": lambda t: t.startswith("video/"), "musica": lambda t: t.startswith("audio/"),
            "pdf": lambda t: "epub" in t or "cb" in t.rsplit("/", 1)[-1][:4]}
# Una dirección de red («smb://servidor/carpeta») la abre el administrador de archivos; sin esto se iba a un navegador
REDES = [f"x-scheme-handler/{x}" for x in ("smb", "sftp", "ftp", "nfs", "webdav", "webdavs")]
INSTALADORES = ["application/vnd.debian.binary-package", "application/x-deb", "application/x-rpm"]
_TEXTOS = ["application/json", "application/xml", "text/xml", "application/yaml", "application/toml", "application/x-shellscript"]


def tipos_mime(tipo: str, app: str) -> list[str]:
    """Todos los tipos de una categoría que esa app abre, con su nombre de antes y el de hoy."""
    va = _FAMILIA.get(tipo)
    suyos = [*CATEGORIAS[tipo], *([t for t in accesos.tipos_de(app) if va(t)] if va else _TEXTOS if tipo == "texto" else [])]
    return list(dict.fromkeys(x for t in suyos for x in (t, accesos.tipo_real(t))))


def _elegidas() -> dict[str, str]:
    """Los tipos con app elegida a propósito ([Default Applications] de mimeapps.list)."""
    r: dict[str, str] = {}
    f = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "mimeapps.list"
    seccion = ""
    try:
        for l in f.read_text(encoding="utf-8").splitlines():
            l = l.strip()
            if l.startswith("["):
                seccion = l
            elif seccion == "[Default Applications]" and "=" in l:
                k, v = l.split("=", 1)
                r[k.strip()] = v.strip().split(";")[0]
    except OSError:
        pass
    return r


def sensatas() -> list[str]:
    """Pone una app adecuada en los tipos que nadie eligió; nunca cambia una elección. Devuelve lo hecho.

    Una familia se reparte entera una sola vez, cuando nadie ha elegido nada de ella. Después (quien actualiza, o quien
    instaló otra app) solo se completa lo que no abre nadie: el .mov que ya se abría en un editor se sigue abriendo ahí."""
    elegidas, hecho = _elegidas(), []
    navega = elegidas.get(CATEGORIAS["navegador"][0], "")
    de_antes = any(t in elegidas for x in ("texto", "imagenes", "pdf") for t in CATEGORIAS[x])      # aquí ya se repartió
    nadie = lambda t: t not in elegidas and not (de_antes and accesos.quien_abre(t))
    for tipo, apps in SENSATAS.items():
        if tipo == "correo" and CATEGORIAS[tipo][0] not in elegidas:
            hoy = accesos.abre_con(CATEGORIAS[tipo][0])
            if hoy and not {"x-scheme-handler/http", "x-scheme-handler/https"} & set(accesos.tipos_de(hoy)):
                continue                         # ya lo abre una app de correo, esté o no en la lista
            if accesos.buscar(navega) and CATEGORIAS[tipo][0] in accesos.tipos_de(navega):
                apps = [*apps[:-1], navega]      # sin app de correo, el navegador que eligió; Zen solo si no eligió otro
        # si la persona ya eligió con qué abre lo principal (el .mp4), lo que falte de lo principal va con la misma
        suya = next((elegidas[m] for m in CATEGORIAS[tipo] if m in elegidas and accesos.buscar(elegidas[m])), None)
        app = suya or next((a for a in apps if accesos.buscar(a)), None)
        if suya:
            ellos = [*CATEGORIAS[tipo], *([t for t in _TEXTOS if nadie(t)] if tipo == "texto" else [])]
            ellos = list(dict.fromkeys(x for t in ellos for x in (t, accesos.tipo_real(t))))
        else:
            ellos = tipos_mime(tipo, app) if app else []
        faltan = [m for m in ellos if m not in elegidas]
        if faltan and app:
            if ejecutar(["xdg-mime", "default", app, *faltan], timeout=30).returncode == 0:
                hecho.append(f"{tipo} → {app}")
    carpetas = next((a for a in (predeterminada("archivos"), "org.kde.dolphin.desktop") if a and accesos.buscar(a)), "")
    if carpetas and (faltan := [m for m in REDES if nadie(m)]):
        ejecutar(["xdg-mime", "default", carpetas, *faltan], timeout=30)
    # El instalador de otro Linux que se baja de una página: Aunori lo explica, en vez de enseñar sus tripas en Ark
    if accesos.buscar(accesos.SIN_APP[0]) and (faltan := [m for m in INSTALADORES if nadie(m)]):
        ejecutar(["xdg-mime", "default", accesos.SIN_APP[0], *faltan], timeout=30)
    return hecho


def predeterminada(tipo: str) -> str:
    return accesos.abre_con(CATEGORIAS[tipo][0])


def _resolver_app_info(app_id: str, vistas: dict[str, dict[str, str]], visibles_id: dict[str, str]) -> dict[str, str]:
    if not app_id:
        return {"id": "", "nombre": ""}
    c = vistas.get(app_id) or {}
    if not c:
        p = accesos.buscar(app_id)
        if p:
            c = accesos.leer(p)
    nombre = accesos.nombre(c, app_id.removesuffix(".desktop"))
    id_out = visibles_id[nombre] if c.get("NoDisplay") == "true" and nombre in visibles_id else app_id
    return {"id": id_out, "nombre": nombre}


_ULTIMO_PRED_TIPO: dict[str, str] = {}


def _val_pred(args):
    if len(args) < 2 or args[0] not in CATEGORIAS:
        raise ValueError(idioma.t("Uso: aunori apps predeterminada <{tipos}> <app>.", tipos="|".join(CATEGORIAS)))
    from . import dispositivos
    p = accesos.buscar(dispositivos.app(" ".join(args[1:])))
    if not p:
        raise ValueError(idioma.t("No encuentro la app «{app}».", app=args[1]))
    _ULTIMO_PRED_TIPO["tipo"] = args[0]
    return {"tipo": args[0], "app": p.name}


def _leer_pred():
    t = _ULTIMO_PRED_TIPO.get("tipo")
    if not t:
        return None
    actual = predeterminada(t)
    return {"tipo": t, "app": actual} if actual else None


def _poner_pred(v):
    tipos = tipos_mime(v["tipo"], v["app"])
    _correr(["xdg-mime", "default", v["app"], *tipos], "elegir la app")


accion(id="apps.predeterminada", area="apps", orden="predeterminada", resumen="App predeterminada",
       uso=f'<{"|".join(CATEGORIAS)}> "<app>"', validar=_val_pred,
       leer=_leer_pred, aplicar=lambda v: _poner_pred(v) if v else None,
       verificar=lambda v: v is None or predeterminada(v["tipo"]) == v["app"],
       describir=lambda v: f"{v['tipo']}: {v['app']}" if isinstance(v, dict) else idioma.t("como estaba"))


def _silenciar(s, args):
    if len(args) < 2:
        raise ValueError(idioma.t("Uso: aunori apps avisos <app> <sí|no> (sí: muestra sus avisos)."))
    si, app = _si(args[-1]), " ".join(args[:-1])
    if si:                                   # como esté escrita en la lista: «discord» también quita «Discord»
        s["silenciadas"] = sorted(x for x in s["silenciadas"] if x.lower() != app.lower())
    elif app.lower() not in {x.lower() for x in s["silenciadas"]}:
        s["silenciadas"] = sorted([*s["silenciadas"], app])
    return s


_cambio_seccion("apps.avisos", "apps", "avisos", "Avisos de la app", '"<app>" <sí|no>', "apps", _silenciar, nota="«no» la calla")


# ── Almacenamiento ───────────────────────────────────────────────────────────────────────

# Un disco con algo de esto montado es el del sistema, aunque esté en un USB
DEL_SISTEMA = {"/", "/boot", "/boot/efi", "/efi", "/home", "/usr", "/var", "/var/log", "/nix"}


def _arbol() -> list[dict[str, Any]]:
    """Los discos con lo que tienen dentro (particiones y lo cifrado que está abierto), como los da lsblk."""
    try:
        d = json.loads(ejecutar(["lsblk", "-J", "-b", "-o", "NAME,PATH,SIZE,FSTYPE,FSUSED,FSSIZE,MOUNTPOINTS,LABEL,PARTTYPENAME,RM,HOTPLUG,TYPE,TRAN"],
                                timeout=5).stdout)
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return []
    return d.get("blockdevices") or []


def _montajes(n: dict[str, Any]) -> list[str]:
    return [mp for mp in (n.get("mountpoints") or ([n["mountpoint"]] if n.get("mountpoint") else [])) if mp and mp != "[SWAP]"]


def _dentro(n: dict[str, Any]) -> list[dict[str, Any]]:
    """Él y todo lo que cuelga de él, de fuera hacia dentro."""
    return [n, *(x for h in n.get("children") or [] for x in _dentro(h))]


def _del_sistema(n: dict[str, Any]) -> bool:
    return any(DEL_SISTEMA & set(_montajes(x)) for x in _dentro(n))


def discos() -> list[dict[str, Any]]:
    salida = []
    def recorrer(n, quitable, sistema):
        q = quitable or n.get("rm") or n.get("hotplug") or n.get("tran") == "usb"
        mps = _montajes(n)
        # sin el intercambio (zram, swap): no es un disco que la persona use
        if mps and n.get("type") in ("part", "disk", "crypt", "lvm"):
            montado = "/" if "/" in mps else mps[0]
            salida.append({"ruta": n["path"], "montado": montado, "etiqueta": n.get("label") or "",
                           "usado": n.get("fsused") or 0, "total": n.get("fssize") or n.get("size") or 0, "quitable": bool(q) and not sistema})
        for h in n.get("children") or []:
            recorrer(h, q, sistema)
    for n in _arbol():
        recorrer(n, False, _del_sistema(n))
    return salida


def _val_expulsar(args):
    from . import dispositivos
    x = dispositivos.memoria(" ".join(args))
    return {"ruta": x["id"], "nombre": x["nombre"]}


def _quien_usa(carpetas: list[str]) -> list[str]:
    """Los programas con algo abierto ahí, por el nombre de su ventana si la tienen (la terminal, y no su «fish»)."""
    from . import reabrir
    dentro = lambda r: any(r == c or r.startswith(c.rstrip("/") + "/") for c in carpetas)  # noqa: E731
    ventanas = {int(c.get("pid") or 0): c.get("class") or c.get("initialClass") or "" for c in reabrir._leer_clientes()}
    out: list[str] = []
    for p in Path("/proc").glob("[0-9]*"):
        try:
            if not any(dentro(os.readlink(x)) for x in (p / "cwd", p / "exe", *(p / "fd").iterdir())):
                continue
            nombre, pid = (p / "comm").read_text(encoding="utf-8", errors="replace").strip(), int(p.name)
            while pid > 1:
                if ventanas.get(pid):
                    nombre = reabrir._buscar_desktop(ventanas[pid])[1] or ventanas[pid]
                    break
                pid = int((Path("/proc") / str(pid) / "stat").read_text().rsplit(")", 1)[1].split()[1])
        except (OSError, ValueError, IndexError):      # de otra cuenta, o terminó mientras se miraba
            continue
        if nombre not in out:
            out.append(nombre)
    return out


def _expulsar(v):
    """El disco entero: todas sus particiones desmontadas, lo cifrado cerrado y sin corriente. Así se puede desconectar."""
    disco = next((n for n in _arbol() if any(x.get("path") == v["ruta"] for x in _dentro(n))), None)
    if not disco:
        return
    for n in reversed(_dentro(disco)):
        for _ in _montajes(n):
            r = ejecutar(["udisksctl", "unmount", "-b", n["path"]], timeout=60)     # escribe lo que falte: en una memoria lenta tarda
            if r.returncode == 0:
                continue
            error = (r.stderr or r.stdout).strip()
            usan = _quien_usa(_montajes(n)) if re.search(r"busy|en uso|ocupad", error, re.I) else []
            raise RuntimeError(idioma.t("«{nombre}» está en uso por {apps}: ciérralo e inténtalo otra vez.", nombre=n.get("label") or v["nombre"], apps=", ".join(usan[:3]))
                               if usan else idioma.t("No se pudo {que}: {error}", que=idioma.t("desmontar"), error=error[:200]))
        for h in n.get("children") or []:
            if h.get("type") == "crypt":
                _correr(["udisksctl", "lock", "-b", n["path"]], "cerrar lo cifrado")
    ejecutar(["udisksctl", "power-off", "-b", disco["path"]], timeout=20)           # un lector de tarjetas no se deja: ya está desmontado


accion(id="alm.expulsar", area="alm", orden="expulsar", resumen="Expulsado", uso='["<memoria o disco externo>"]',
       validar=_val_expulsar, leer=lambda: None, aplicar=_expulsar, deshacible=False, inocua=True,
       verificar=lambda v: not any(x["ruta"] == v["ruta"] for x in discos()),
       describir=lambda v: idioma.t("{nombre} (ya puedes desconectarlo)", nombre=v["nombre"]) if v else "")


def _tam(p: Path) -> int:
    if not p.is_dir():
        return 0
    total = 0
    for f in p.rglob("*"):
        try:
            if f.is_file() and not f.is_symlink():
                total += f.stat().st_size
        except OSError:
            continue
    return total


LIMPIABLE = {"miniaturas": Path.home() / ".cache/thumbnails", "papelera": Path.home() / ".local/share/Trash"}


def _borrar(p: Path) -> None:
    def con_permiso(hacer, ruta, _error):              # una carpeta de solo lectura no deja borrar lo de dentro: se le da permiso
        os.chmod(os.path.dirname(ruta), 0o700)
        if hacer is not os.unlink:                     # abrirla o listarla: de nuevo, entera
            os.chmod(ruta, 0o700)
            shutil.rmtree(ruta)
        else:
            hacer(ruta)
    if p.is_dir() and not p.is_symlink():
        shutil.rmtree(p, onexc=con_permiso)
    else:
        p.unlink()


def _limpiar(v):
    for k in v:
        if LIMPIABLE[k].is_dir():
            for h in LIMPIABLE[k].iterdir():
                _borrar(h)


accion(id="alm.limpiar", area="alm", orden="limpiar", resumen="Espacio liberado", uso="<miniaturas|papelera>…",
       pedir_si=lambda v: "papelera" in (v or []),
       validar=lambda a: [x for x in a if x in LIMPIABLE] or (_ for _ in ()).throw(ValueError(idioma.t("Di miniaturas o papelera."))),
       leer=lambda: None, aplicar=lambda v: _limpiar(v) if v else None, deshacible=False, inocua=lambda v: v == ["miniaturas"],
       verificar=lambda v: v is None or all(not any(LIMPIABLE[k].iterdir()) for k in v if LIMPIABLE[k].is_dir()),
       describir=lambda v: ", ".join(idioma.t(x) for x in v) if isinstance(v, list) else "")


# ── Privacidad ───────────────────────────────────────────────────────────────────────────

def _borrar_recientes(v):
    if not v:
        return
    p = Path.home() / ".local/share/recently-used.xbel"
    if p.exists():
        p.write_text('<?xml version="1.0" encoding="UTF-8"?>\n<xbel version="1.0"/>\n', encoding="utf-8")
    if shutil.which("cliphist"):
        ejecutar(["cliphist", "wipe"], timeout=10)
    if shutil.which("wl-copy"):
        ejecutar(["wl-copy", "--clear"], timeout=5)


accion(id="priv.recientes", area="priv", orden="recientes", resumen="Recientes y portapapeles borrados",
       uso="", validar=lambda a: True, leer=lambda: None, aplicar=_borrar_recientes, deshacible=False,
       verificar=lambda v: True, describir=lambda v: idioma.t("borrados") if v else "")


def _cortafuegos_activo() -> str:
    if ejecutar(["systemctl", "is-active", "--quiet", "ufw"], timeout=5).returncode == 0:
        try:
            conf = Path("/etc/ufw/ufw.conf").read_text(encoding="utf-8", errors="replace")
            if re.search(r"(?im)^ENABLED\s*=\s*yes\s*$", conf):
                return "ufw"
        except OSError:
            pass
    if ejecutar(["systemctl", "is-active", "--quiet", "firewalld"], timeout=5).returncode == 0:
        return "firewalld"
    return ""


def _cortafuegos_instalado() -> str:
    if shutil.which("ufw"):
        return "ufw"
    if shutil.which("firewalld"):
        return "firewalld"
    return ""


def _activar_cortafuegos(v: bool) -> None:
    if v:
        _aplicar_raiz("cortafuegos-activar")


accion(id="priv.cortafuegos_activar", area="priv", orden="cortafuegos-activar",
       resumen="Cortafuegos activado", uso="", validar=lambda a: True,
       leer=lambda: _cortafuegos_activo() == "ufw", aplicar=_activar_cortafuegos, deshacible=False,
       verificar=lambda v: _cortafuegos_activo() != "", describir=lambda v: idioma.t("ufw activo") if v else "")


# ── Red, Bluetooth y sonido: lo fino ─────────────────────────────────────────────────────

def _val_conectar(args):
    if not args:
        raise ValueError(idioma.t('Uso: aunori red conectar "<red>" ["<contraseña>"].'))
    if len(args) > 1:                        # con su clave se intenta tal cual: puede ser una red oculta
        return {"id": "wifi", "red": args[0], "clave": args[1]}
    from . import dispositivos, equipo
    x = dispositivos.red(args[0])
    if not x["guardada"] and x["clave"]:
        raise ValueError(idioma.t("«{red}» tiene contraseña y no la conozco: conéctate la primera vez en Ajustes › Red.", red=x["nombre"]))
    if not x["cerca"] and equipo._wifi():
        raise ValueError(idioma.t("«{red}» no está a la vista.", red=x["nombre"]))
    return {"id": "wifi", "red": x["nombre"], "clave": ""}


def _conectar(v):
    if not v:
        return
    from . import dispositivos, equipo
    if not v["red"]:                         # deshacer cuando no había ninguna
        aparatos = [l.split(":", 1)[0] for l in ejecutar(["nmcli", "-t", "-f", "DEVICE,TYPE", "device"], timeout=5).stdout.splitlines()
                    if l.endswith(":wifi")]
        for a in aparatos:
            ejecutar(["nmcli", "device", "disconnect", a], timeout=10)
        return
    if not equipo._wifi():
        ejecutar(["nmcli", "radio", "wifi", "on"], timeout=5)
        equipo._esperar(lambda: any(x["cerca"] and x["id"] == v["red"] for x in dispositivos.redes()), 10)
    if v["clave"]:                           # con la clave dicha: nueva, o cambió. Si no se ve, puede ser oculta
        cerca = any(x["cerca"] and x["id"] == v["red"] for x in dispositivos.redes(buscar=True))
        wifi.unir(wifi.leer(json.dumps({"red": v["red"], "clave": v["clave"], "seguridad": "clave", "oculta": not cerca})))
        return
    r = subprocess.run(["nmcli", "--wait", "25", "device", "wifi", "connect", v["red"]], stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=30)
    if r.returncode != 0:
        msg = (r.stderr or r.stdout).lower()
        raise RuntimeError(idioma.t("La contraseña de «{red}» cambió: conéctate en Ajustes › Red.", red=v["red"]) if "secret" in msg or "password" in msg
                           else idioma.t("No pude conectar a «{red}»: {error}",
                                         red=v["red"], error=(r.stderr or r.stdout).strip()[:160]))


def _red_actual() -> str:
    try:
        for l in ejecutar(["nmcli", "-t", "-f", "ACTIVE,SSID", "device", "wifi", "list", "--rescan", "no"], timeout=5).stdout.splitlines():
            if l.startswith("yes:"):
                return l[4:].replace("\\:", ":").replace("\\\\", "\\")
    except (OSError, subprocess.TimeoutExpired):
        pass
    return ""


def _olvidable(args):
    if not args:
        raise ValueError(idioma.t('Uso: aunori red olvidar "<red>".'))
    from . import dispositivos
    return dispositivos.red(" ".join(args), guardada=True)["id"]


def _olvidar_red(red: str) -> None:
    from . import dispositivos
    suyas = dispositivos.redes_guardadas().get(red, [])
    _correr(["nmcli", "connection", "delete", "uuid"] + suyas, "olvidar la red")


accion(id="red.conectar", area="red", orden="conectar", resumen="Wi-Fi", uso='"<red>" ["<contraseña>"]',
       validar=_val_conectar, leer=lambda: None, leer_de=lambda v: {"id": "wifi", "red": _red_actual(), "clave": ""}, aplicar=_conectar,
       verificar=lambda v: v is None or _red_actual() == v["red"],
       describir=lambda v: (idioma.t("conectado a {red}", red=v["red"]) if v["red"] else idioma.t("sin conectar")) if v else "")
accion(id="red.olvidar", area="red", orden="olvidar", resumen="Red olvidada", uso='"<red>"',
       validar=lambda a: _olvidable(a),
       leer=lambda: None, aplicar=lambda v: _olvidar_red(v) if v else None,
       deshacible=False, verificar=lambda v: True, describir=str)


def vpns() -> list[dict[str, Any]]:
    """Todas las VPN configuradas (NetworkManager): [{nombre, tipo, activa}]."""
    try:
        activas = set(ejecutar(["nmcli", "-t", "-f", "NAME", "connection", "show", "--active"], timeout=5).stdout.splitlines())
        out = []
        for l in ejecutar(["nmcli", "-t", "-f", "NAME,TYPE", "connection", "show"], timeout=5).stdout.splitlines():
            if ":" not in l:
                continue
            nombre, tipo = l.rsplit(":", 1)
            if tipo in ("vpn", "wireguard"):
                out.append({"nombre": re.sub(r"\\(.)", r"\1", nombre), "tipo": tipo, "activa": nombre in activas})
        return out
    except (OSError, subprocess.TimeoutExpired):
        return []


def vpn() -> tuple[str, bool]:
    """La VPN activa (o primera configurada) en NetworkManager y si está activa."""
    lista = vpns()
    if not lista:
        return "", False
    elegida = next((x for x in lista if x["activa"]), lista[0])
    return elegida["nombre"], elegida["activa"]


def _val_vpn(args):
    lista = vpns()
    if not lista:
        raise ValueError(idioma.t("No hay una VPN configurada: impórtala con el archivo de tu proveedor."))
    if not args:
        raise ValueError(idioma.t("Uso: aunori red vpn [nombre] <sí|no>."))
    if len(args) == 1:
        elegida = next((x for x in lista if x["activa"]), lista[0])
    else:
        from . import dispositivos
        elegida = dispositivos.vpn(" ".join(args[:-1]))
    return {"id": elegida["nombre"], "nombre": elegida["nombre"], "activa": not elegida["activa"] if args[-1] == "alternar" else _si(args[-1])}


accion(id="red.vpn", area="red", orden="vpn", resumen="VPN", uso='["<nombre>"] <sí|no|alternar>', validar=_val_vpn, leer=lambda: None,
       leer_de=lambda v: {**v, "activa": any(x["nombre"] == v["nombre"] and x["activa"] for x in vpns())},
       aplicar=lambda v: _correr(["nmcli", "connection", "up" if v["activa"] else "down", "id", v["nombre"]], "cambiar la VPN", timeout=30) if v else None,
       verificar=lambda v: v is None or any(x["nombre"] == v["nombre"] and x["activa"] == v["activa"] for x in vpns()),
       describir=lambda v: (idioma.t("{nombre} conectada", nombre=v["nombre"]) if v["activa"]
                            else idioma.t("{nombre} desconectada", nombre=v["nombre"])) if isinstance(v, dict) else str(v))


def _val_vpn_quitar(args):
    lista = vpns()
    if not lista:
        raise ValueError(idioma.t("No hay ninguna VPN configurada."))
    if not args:
        return lista[0]["nombre"]
    from . import dispositivos
    return dispositivos.vpn(" ".join(args))["nombre"]


accion(id="red.vpn_quitar", area="red", orden="vpn-quitar", resumen="VPN quitada", uso='["<nombre>"]',
       validar=_val_vpn_quitar, leer=lambda: None,
       aplicar=lambda v: _correr(["nmcli", "connection", "delete", "id", v], "quitar la VPN", timeout=20) if v else None,
       deshacible=False, verificar=lambda v: v is None or not any(x["nombre"] == v for x in vpns()),
       describir=str)


def _val_vpn_importar(args):
    """El archivo de tu proveedor: .ovpn (OpenVPN) o .conf (WireGuard)."""
    if len(args) != 1 or not Path(args[0]).is_file():
        raise ValueError(idioma.t("Uso: aunori red vpn-importar <archivo .ovpn o .conf>."))
    f = Path(args[0]).expanduser().resolve()
    tipo = {".ovpn": "openvpn", ".conf": "wireguard"}.get(f.suffix.lower())
    if not tipo:
        raise ValueError(idioma.t("Ese archivo no parece de VPN: usa el .ovpn (OpenVPN) o el .conf (WireGuard) de tu proveedor."))
    if any(x["nombre"] == f.stem for x in vpns()):
        raise ValueError(idioma.t("Ya hay una VPN «{nombre}»: quítala primero, o cambia el nombre del archivo.", nombre=f.stem))
    return {"tipo": tipo, "archivo": str(f)}


def _importar_vpn(v: dict[str, Any]) -> None:
    """Queda lista y apagada: NetworkManager conecta las de WireGuard en cuanto llegan, y en cada inicio de sesión."""
    f = Path(v["archivo"])
    with tempfile.TemporaryDirectory(prefix="aunori-vpn-") as d:
        origen = f
        if v["tipo"] == "wireguard" and not re.fullmatch(r"[A-Za-z0-9_=+.-]{1,15}", f.stem):
            # el nombre del archivo pasa a ser el de la red: 15 letras y sin espacios («proton-mx-gratis-12» no entraba)
            origen = Path(d) / f"{re.sub(r'[^A-Za-z0-9_-]+', '', f.stem)[:15] or 'wg'}.conf"
            origen.write_bytes(f.read_bytes())
        orden = ["nmcli", "connection", "import", "type", v["tipo"], "file", str(origen)]
        salida = _correr(orden, "importar la VPN", timeout=20)
    uuid = re.search(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}", salida)
    if uuid:
        _correr(["nmcli", "connection", "modify", "uuid", uuid[0], "connection.id", f.stem, "connection.autoconnect", "no"], "importar la VPN")
        ejecutar(["nmcli", "connection", "down", "uuid", uuid[0]], timeout=20)      # si no llegó a conectarse, se queja y no importa


def _verificar_vpn_importar(v: Any) -> bool:
    return any(x["nombre"] == Path(v["archivo"]).stem for x in vpns())


def vpn_elegir(args: list[str]) -> Resultado:
    """El archivo de la VPN, con el selector; elegido, se importa."""
    from . import acciones, selector
    ruta = selector.elegir(idioma.t("Archivo de tu VPN"), inicio=Path.home(), filtro=("VPN", ("*.ovpn", "*.conf")))
    return acciones.ejecutar(acciones.CATALOGO["red.vpn_importar"], [ruta], origen="shell") if ruta else Resultado(True, idioma.t("Sin cambios."))


accion(id="red.vpn_importar", area="red", orden="vpn-importar", resumen="Importar una VPN", uso="<archivo .ovpn|.conf>",
       validar=_val_vpn_importar, leer=lambda: None,
       aplicar=_importar_vpn,
       deshacible=False, inocua=True, verificar=_verificar_vpn_importar, describir=lambda v: Path(v["archivo"]).name if isinstance(v, dict) else str(v))


def _bt_info(mac: str) -> str:
    try:
        return ejecutar(["bluetoothctl", "info", mac], timeout=5).stdout
    except (OSError, subprocess.TimeoutExpired):
        return ""


def _val_bt(para: str, **quiere: bool):
    """El aparato por su nombre, por lo que es («audífonos») o por su dirección (13 §5.10)."""
    def v(args: list[str]) -> dict[str, Any]:
        from . import dispositivos
        x = dispositivos.aparato_bt(" ".join(args), para)
        return {"id": x["id"], "nombre": x["nombre"], **quiere}
    return v


def _leer_bt(v: dict[str, Any]) -> dict[str, Any]:
    from . import equipo
    ahora = {"conectado": "Connected: yes" in _bt_info(v["id"]), "encendido": equipo._bt()}
    return {**v, **{k: x for k, x in ahora.items() if k in v}}


def _poner_conexion(v: dict[str, Any]) -> None:
    from . import equipo
    hay = lambda: "Connected: yes" in _bt_info(v["id"])  # noqa: E731
    if v.get("encendido") and not equipo._bt():
        equipo._poner_bt(True)
        equipo._esperar(equipo._bt, 4)
    if hay() != v["conectado"]:
        r = ejecutar(["bluetoothctl", "--timeout", "15", "connect" if v["conectado"] else "disconnect", v["id"]], timeout=25)
        if not equipo._esperar(lambda: hay() == v["conectado"], 4):
            raise RuntimeError(f"«{v['nombre']}»: {_porque('conectar', r)}" if v["conectado"] else idioma.t("No pude desconectar «{nombre}».", nombre=v["nombre"]))
    if v.get("encendido") is False and equipo._bt():      # deshacer cuando estaba apagado
        equipo._poner_bt(False)


def _porque(orden: str, r: Any) -> str:
    """Lo que dijo BlueZ, en palabras. Sin respuesta en el tiempo dado, es que no contesta."""
    from . import bluetooth
    m = re.search(r"org\.bluez\.Error\.\S+.*", (r.stdout or "") + (r.stderr or ""))
    return bluetooth.explica(orden, bluetooth.motivo(m[0]) if m else "no-responde")


def _emparejar(v: dict[str, Any]) -> None:
    """Busca aquí, y no al revisar la orden: buscar enciende el Bluetooth y tarda. Lo vincula el agente del shell, que
    pregunta en pantalla lo que haga falta; sin shell (una consola), se hace directo y solo sirve si no piden un código."""
    from . import dispositivos, equipo, paneles
    x = dispositivos.aparato_bt(v["id"], "emparejar")
    v.update(id=x["id"], nombre=x["nombre"])
    if paneles.pregunta("bluetooth", "vincular", x["id"]) == "bien":
        fin = time.monotonic() + 90
        while time.monotonic() < fin:
            time.sleep(0.5)
            e = json.loads(paneles.pregunta("bluetooth", "estado", x["id"]) or "{}")
            if e.get("fallo"):
                raise RuntimeError(f"«{x['nombre']}»: {e['fallo']}")
            if not e.get("fase"):
                break
        return
    r = ejecutar(["bluetoothctl", "--agent", "NoInputNoOutput", "--timeout", "20", "pair", x["id"]], timeout=30)
    if not equipo._esperar(lambda: "Paired: yes" in _bt_info(x["id"]), 3):
        raise RuntimeError(f"«{x['nombre']}»: {_porque('vincular', r)}")
    ejecutar(["bluetoothctl", "trust", x["id"]], timeout=5)
    ejecutar(["bluetoothctl", "--timeout", "12", "connect", x["id"]], timeout=20)


_CONEXION = lambda v: idioma.t("{nombre} conectado", nombre=v["nombre"]) if v["conectado"] else idioma.t("{nombre} desconectado", nombre=v["nombre"])  # noqa: E731
_CONECTADO = lambda v: ("Connected: yes" in _bt_info(v["id"])) == v["conectado"]  # noqa: E731
accion(id="bt.conectar", area="bt", orden="conectar", resumen="Bluetooth", uso='"<aparato>"', validar=_val_bt("conectar", conectado=True, encendido=True),
       leer=lambda: None, leer_de=_leer_bt, aplicar=_poner_conexion, verificar=_CONECTADO, describir=_CONEXION, nota="lo enciende si hace falta")
accion(id="bt.desconectar", area="bt", orden="desconectar", resumen="Bluetooth", uso='["<aparato>"]', validar=_val_bt("desconectar", conectado=False),
       leer=lambda: None, leer_de=_leer_bt, aplicar=_poner_conexion, verificar=_CONECTADO, describir=_CONEXION)
accion(id="bt.emparejar", area="bt", orden="emparejar", resumen="Emparejado", uso='["<aparato nuevo>"]', deshacible=False, inocua=True,
       validar=lambda a: {"id": " ".join(a), "nombre": " ".join(a)}, leer=lambda: None, aplicar=_emparejar, nota="busca los que estén cerca, unos 10 s",
       verificar=lambda v: "Paired: yes" in _bt_info(v["id"]), describir=lambda v: v["nombre"])
accion(id="bt.olvidar", area="bt", orden="olvidar", resumen="Olvidado", uso='"<aparato>"', validar=_val_bt("olvidar"), leer=lambda: None,
       aplicar=lambda v: _correr(["bluetoothctl", "remove", v["id"]], "olvidar ese aparato", timeout=15), deshacible=False,
       verificar=lambda v: "Paired: yes" not in _bt_info(v["id"]), describir=lambda v: v["nombre"])


def _por_defecto(tipo: str) -> str:
    try:
        r = ejecutar(["wpctl", "inspect", "@DEFAULT_AUDIO_SINK@" if tipo == "salida" else "@DEFAULT_AUDIO_SOURCE@"], timeout=5)
        m = re.match(r"id (\d+)", r.stdout)
        return m.group(1) if m else ""
    except (OSError, subprocess.TimeoutExpired):
        return ""


def _sonido(tipo: str, args: list[str]) -> dict[str, str]:
    from . import dispositivos
    if not args:
        raise ValueError(idioma.t("Di el dispositivo de sonido por su nombre."))
    x = dispositivos.sonido(tipo, " ".join(args))
    return {"id": x["id"], "nombre": x["nombre"]}


def _sonido_actual(tipo: str) -> dict[str, str] | None:
    from . import dispositivos
    id_ = _por_defecto(tipo)
    return {"id": id_, "nombre": next((x["nombre"] for x in dispositivos.sonidos(tipo) if x["id"] == id_), id_)} if id_ else None


def _poner_sonido(tipo: str, v: Any) -> None:
    """Los números cambian al reiniciar: al deshacer se busca por su nombre."""
    from . import dispositivos
    if not v:
        return
    v = v if isinstance(v, dict) else {"id": str(v), "nombre": str(v)}
    hay = dispositivos.sonidos(tipo)
    if not any(x["id"] == v["id"] and x["nombre"] == v["nombre"] for x in hay):
        v["id"] = next((x["id"] for x in hay if x["nombre"] == v["nombre"]), v["id"])
    _correr(["wpctl", "set-default", v["id"]], "cambiar el dispositivo")


for _t in ("salida", "entrada"):
    accion(id=f"son.{_t}", area="sonido", orden=_t, resumen=f"Sonido: {_t}", uso='"<dispositivo>"',
           validar=lambda a, t=_t: _sonido(t, a), leer=lambda t=_t: _sonido_actual(t), aplicar=lambda v, t=_t: _poner_sonido(t, v),
           verificar=lambda v, t=_t: not v or _por_defecto(t) == (v["id"] if isinstance(v, dict) else v),
           describir=lambda v: v["nombre"] if isinstance(v, dict) else str(v),
           nota="por dónde suena: bocinas, audífonos, la tele…" if _t == "salida" else "qué micrófono se usa")


# ── Sistema ──────────────────────────────────────────────────────────────────────────────

def _de_modulos(orden: str) -> Any:
    """Lo de modulos.py: nada que hacer al leer; al aplicar, abre su terminal."""
    def aplicar(v: Any) -> None:
        from . import modulos
        if v:
            getattr(modulos, orden)(*([v] if isinstance(v, str) else []))
    return aplicar


def _val_modulo(args: list[str]) -> str:
    from . import modulos
    return modulos.validar(args)


def _val_encender(args: list[str]) -> str:
    from . import modulos
    return modulos.validar_encender(args)


def _encendido(m: Any) -> bool:
    from . import modulos
    return not m or modulos.encendido(m)


def _val_quitar(args: list[str]) -> str:
    from . import modulos
    return modulos.validar_quitar(args)


def _val_preparar(args: list[str]) -> str:
    from . import modulos
    return modulos.validar_preparar(args)


def _val_uso(args: list[str]) -> str:
    from . import modulos
    return modulos.validar_uso(args)


accion(id="sis.uso", area="sis", orden="uso", resumen="Instalación de los programas de un uso", uso="<estudiar|oficina|programar|jugar|foto>",
       nota="los instala en una terminal que pide la contraseña", validar=_val_uso, leer=lambda: None, aplicar=_de_modulos("instalar_uso"),
       deshacible=False, inocua=True, verificar=lambda v: True, describir=lambda v: idioma.t("{paquete} en una terminal", paquete=v) if v else "")
accion(id="sis.actualizar", area="sis", orden="actualizar", resumen="Actualización abierta", uso="", nota="abre una terminal que pide la contraseña",
       validar=lambda a: True, leer=lambda: None, aplicar=_de_modulos("actualizar_sistema"), deshacible=False, inocua=True,
       verificar=lambda v: True, describir=lambda v: idioma.t("en una terminal") if v else "")
accion(id="sis.aunori", area="sis", orden="aunori", resumen="Actualización de Aunori abierta", uso="", nota="trae lo nuevo de Aunori y lo aplica, en una terminal",
       validar=lambda a: True, leer=lambda: None, aplicar=_de_modulos("actualizar_aunori"), deshacible=False, inocua=True,
       verificar=lambda v: True, describir=lambda v: idioma.t("en una terminal") if v else "")
accion(id="sis.modulo", area="sis", orden="modulo", resumen="Instalación de un módulo abierta", uso="<módulo>", nota="lo instala en una terminal; puede pedir la contraseña",
       validar=_val_modulo, leer=lambda: None, aplicar=_de_modulos("instalar"), deshacible=False, inocua=True,
       verificar=lambda v: True, describir=lambda v: idioma.t("{paquete} en una terminal", paquete=v) if v else "")
accion(id="sis.encender", area="sis", orden="encender", resumen="Servicio encendido", uso="<asistente|reposo>",
       validar=_val_encender, leer=lambda: None, aplicar=_de_modulos("encender"), deshacible=False, inocua=True,
       verificar=_encendido, describir=lambda v: str(v or ""))
accion(id="sis.quitar", area="sis", orden="quitar", resumen="Desinstalación abierta", uso="<asistente>", nota="en una terminal que dice qué se borra y pregunta",
       validar=_val_quitar, leer=lambda: None, aplicar=_de_modulos("quitar"), deshacible=False, inocua=True, persona=True,
       verificar=lambda v: True, describir=lambda v: idioma.t("{paquete} en una terminal", paquete=v) if v else "")
accion(id="sis.preparar", area="sis", orden="preparar", resumen="Preparación abierta", uso="<impresoras|cortafuegos|respaldo|drive|nucleo-juegos>",
       nota="instala y enciende lo que le falta, en una terminal que pide la contraseña",
       validar=_val_preparar, leer=lambda: None, aplicar=_de_modulos("preparar"), deshacible=False, inocua=True,
       verificar=lambda v: True, describir=lambda v: idioma.t("{paquete} en una terminal", paquete=v) if v else "")


# ── Primer uso (09 §6.1): la bienvenida se muestra mientras no esté «hecha» ───────────────

def _v_bienvenida(antes: dict[str, Any], args: list[str]) -> dict[str, Any]:
    if not args or args[0] not in ("hecha", "pendiente"):
        raise ValueError(idioma.t('Uso: aunori ajustes bienvenida <hecha|pendiente> ["nombre"].'))
    antes["hecho"] = args[0] == "hecha"
    if len(args) > 1:
        antes["nombre"] = args[1].strip()[:40]
        antes["sin_nombre"] = not antes["nombre"]      # se le saluda sin nombre (shell/comun/Persona.qml)
    return antes


_cambio_seccion("aj.bienvenida", "ajustes", "bienvenida", "Bienvenida", '<hecha|pendiente> ["nombre"]', "primer_uso", _v_bienvenida,
                describir=lambda v: (idioma.t("hecha") if v.get("hecho") else idioma.t("pendiente")) if isinstance(v, dict) else str(v))


def _v_recorrido(antes: dict[str, Any], args: list[str]) -> dict[str, Any]:
    """Si al entrar se pregunta por el recorrido («No volver a mostrar» lo pone en no)."""
    if len(args) != 1:
        raise ValueError(idioma.t("Uso: aunori ajustes recorrido <sí|no>."))
    antes["recorrido"] = _si(args[0])
    return antes


_cambio_seccion("aj.recorrido", "ajustes", "recorrido", "Recorrido al entrar", "<sí|no>", "primer_uso", _v_recorrido,
                describir=lambda v: (idioma.t("se ofrece al entrar") if v.get("recorrido") else idioma.t("no se ofrece")) if isinstance(v, dict) else str(v))


def _v_apoyo(antes: dict[str, Any], args: list[str]) -> dict[str, Any]:
    """Si se recuerda apoyar a Aunori en Ko-fi (09 §6.4): una vez por encendido, a los 30 min."""
    if len(args) != 1:
        raise ValueError(idioma.t("Uso: aunori ajustes apoyo <sí|no>."))
    antes["apoyo"] = _si(args[0])
    return antes


_cambio_seccion("aj.apoyo", "ajustes", "apoyo", "Recordar el apoyo", "<sí|no>", "primer_uso", _v_apoyo,
                describir=lambda v: (idioma.t("se recuerda una vez por encendido") if v.get("apoyo") else idioma.t("no se recuerda")) if isinstance(v, dict) else str(v))


def _v_llegada(antes: dict[str, Any], args: list[str]) -> dict[str, Any]:
    """Si al entrar a la sesión se pregunta «¿Qué haremos hoy?» antes del escritorio (05 §19)."""
    if len(args) != 1:
        raise ValueError(idioma.t("Uso: aunori ajustes llegada <sí|no>."))
    antes["llegada"] = _si(args[0])
    return antes


_cambio_seccion("aj.llegada", "ajustes", "llegada", "Elegir entorno al entrar", "<sí|no>", "primer_uso", _v_llegada,
                describir=lambda v: (idioma.t("se pregunta al entrar") if v.get("llegada") else idioma.t("se entra directo")) if isinstance(v, dict) else str(v))


def _v_idioma(antes: dict[str, Any], args: list[str]) -> dict[str, Any]:
    """Idioma de Aunori y de las apps de la sesión (05 §16, 09 §6.1)."""
    from . import idioma as _idi
    if len(args) != 1 or args[0].lower() not in _idi.IDIOMAS:
        raise ValueError(_idi.t("Uso: aunori ajustes idioma <{lista}>.", lista="|".join(_idi.IDIOMAS)))
    antes["codigo"] = args[0].lower()
    return antes


def _nombres_de_fabrica() -> None:
    """Mientras no termina la bienvenida, el entorno de fábrica («Personal») sigue al idioma elegido
    si conserva su nombre de fábrica en alguno de los idiomas; un nombre puesto por la persona no se toca."""
    from . import acciones, entornos, idioma as _idi
    if seccion("primer_uso")["hecho"] or not datos.ruta("entornos").exists():
        return
    fab = {e["id"]: e["nombre"] for e in datos.fabrica("entornos").get("entornos", [])}
    for e in entornos.foto()["entornos"]["entornos"]:
        base = fab.get(e["id"])
        if not base:
            continue
        de_fabrica = {base} | {v for c in _idi.IDIOMAS if isinstance(v := _idi.catalogo(c).get(base), str)}
        nuevo = _idi.t(base)
        if e["nombre"] in de_fabrica and e["nombre"] != nuevo:
            acciones.ejecutar(acciones.CATALOGO["entorno.editar"], [e["id"], "nombre", nuevo], origen="sesion")


def _despues_idioma(v: dict[str, Any]) -> None:
    from . import idioma as _idi
    from .base import AUNORI_RAIZ, llamar_raiz
    _idi.limpiar_cache()
    _nombres_de_fabrica()
    _hypr_generar()
    _actualizar_hyprlock()
    if not os.environ.get("AUNORI_SIN_SISTEMA") and AUNORI_RAIZ.exists():
        # Pantalla de entrada (SDDM) y arranque (Plymouth): mejor esfuerzo, no bloquea el cambio
        llamar_raiz("entrada-idioma", v["codigo"])


def _describir_idioma(v: Any) -> str:
    from . import idioma as _idi
    if isinstance(v, dict):
        return _idi.NOMBRES_PROPIOS.get(v.get("codigo", ""), str(v.get("codigo", "")))
    return str(v)


_cambio_seccion("aj.idioma", "ajustes", "idioma", "Idioma", "<es|en|pt|it|ru>", "idioma", _v_idioma,
                _despues_idioma, describir=_describir_idioma)


# ── Lectura para la ventana de Ajustes ───────────────────────────────────────────────────

def _so() -> dict[str, str]:
    try:
        return dict(l.split("=", 1) for l in Path("/etc/os-release").read_text().splitlines() if "=" in l)
    except OSError:
        return {}


def _radios_estado() -> tuple[bool, bool]:
    try:
        l = ejecutar(["rfkill", "-n", "-o", "SOFT"], timeout=5).stdout.split()
    except (OSError, subprocess.TimeoutExpired):
        return False, False
    return bool(l), bool(l) and all(x == "blocked" for x in l)


def _touchpad_vivo() -> bool:
    from . import hardware
    t = hardware._touchpad()
    if t is not None:
        return t
    return bool(hardware.cargar_hardware().get("touchpad", False))


_IDIOMAS = {
    "es_MX": "Español (México)", "es_ES": "Español (España)", "es_AR": "Español (Argentina)",
    "es_CO": "Español (Colombia)", "es_CL": "Español (Chile)", "en_US": "Inglés (EE. UU.)",
    "en_GB": "Inglés (Reino Unido)", "pt_BR": "Portugués (Brasil)", "pt_PT": "Portugués",
    "fr_FR": "Francés", "de_DE": "Alemán", "it_IT": "Italiano", "ru_RU": "Ruso",
}


def _idioma_sistema() -> tuple[str, str]:
    lang = _ini(Path("/etc/locale.conf")).get("LANG", "") or os.environ.get("LANG", "")
    if not lang:
        from . import hardware
        lang = str(hardware.cargar_hardware().get("idioma", ""))
    corto = lang.split(".")[0]
    nombre = idioma.t(_IDIOMAS.get(corto, lang or "Español (México)"))
    return lang, nombre


def _cups_activo() -> bool:
    if not shutil.which("lpstat"):
        return False
    return any(ejecutar(["systemctl", "is-active", "--quiet", u], timeout=5).returncode == 0
               for u in ("cups.service", "cups.socket"))


def _equipo() -> dict[str, Any]:
    from . import equipo
    from concurrent.futures import ThreadPoolExecutor

    def seguro(f):
        try:
            return f()
        except Exception:  # noqa: BLE001 — lo que el equipo no tenga queda vacío
            return None
    pares = (("brillo", equipo._brillo), ("luz", equipo._luz_nocturna), ("perfil", equipo._perfil),
             ("pantallas", equipo._monitores), ("modo_pantallas", equipo._modo),
             ("no_dormir", equipo.despierto_estado), ("touchpad", _touchpad_vivo))
    with ThreadPoolExecutor(max_workers=len(pares)) as ex:
        d: dict[str, Any] = dict(zip([k for k, _ in pares], ex.map(seguro, [f for _, f in pares])))
    bats = sorted(Path("/sys/class/power_supply").glob("BAT*"))
    if bats:
        try:
            d["bateria"] = {"carga": int((bats[0] / "capacity").read_text()), "estado": (bats[0] / "status").read_text().strip()}
        except OSError:
            pass
    return d


def _asistente() -> dict[str, Any]:
    from . import asistente_ajustes, modulos
    try:
        return {**asistente_ajustes.estado(), "encendido": modulos.encendido("asistente")}
    except Exception:  # noqa: BLE001 — sin asistente, Ajustes sigue
        return {}


def _modulos() -> list[dict[str, Any]]:
    from . import modulos
    return modulos.estado()


def _usos() -> list[dict[str, Any]]:
    from . import modulos
    return modulos.usos()


def _relevo() -> dict[str, Any]:
    from . import relevo
    return relevo.estado()


def estado(args: list[str]) -> Resultado:
    """Todo lo que muestra Ajustes, de una vez. Las consultas al sistema van en paralelo."""
    from concurrent.futures import ThreadPoolExecutor
    from .base import AUNORI_RAIZ
    mem = 0
    try:
        mem = int(re.search(r"MemTotal:\s+(\d+)", Path("/proc/meminfo").read_text()).group(1)) * 1024
    except (OSError, AttributeError):
        pass
    cpu = ""
    try:
        cpu = re.search(r"model name\s*:\s*(.+)", Path("/proc/cpuinfo").read_text()).group(1).strip()
    except (OSError, AttributeError):
        pass

    def version() -> str:   # «0.1.0 (eae883e)»: la versión y el commit instalado
        try:
            c = ejecutar(["git", "-C", str(Path(__file__).resolve().parents[2]), "rev-parse", "--short", "HEAD"], timeout=5).stdout.strip()
        except (OSError, subprocess.TimeoutExpired):
            c = ""
        return f"{__version__} ({c})" if c else __version__

    tareas = {"td": _timedate, "so": _so, "aunori_v": version, "vpns": vpns, "al_iniciar": al_entrar.lista, "discos": discos,
              "equipo": _equipo, "radios": _radios_estado, "vistas": _vistas_desktop, "candidatas": candidatas,
              "cortafuegos": _cortafuegos_activo, "cups": _cups_activo, "idioma": _idioma_sistema,
              "reposo_config": _reposo_config, "reposo_diario": _reposo_diario,
              "inactividad": lambda: ejecutar(["systemctl", "--user", "is-active", "--quiet", "aunori-inactividad"], timeout=5).returncode == 0,
              "asistente": _asistente, "modulos": _modulos, "usos": _usos, "sesion_respaldo": _relevo}
    with ThreadPoolExecutor(max_workers=len(tareas)) as ex:
        fut = {k: ex.submit(f) for k, f in tareas.items()}
        pred_raw = dict(zip(CATEGORIAS, ex.map(predeterminada, list(CATEGORIAS))))
        r = {k: f.result() for k, f in fut.items()}
    td, so = r["td"], r["so"]
    vistas, visibles_id = r["vistas"]
    pred = {t: _resolver_app_info(app_id, vistas, visibles_id) for t, app_id in pred_raw.items()}
    lista_vpns = r["vpns"]
    activa_vpn = next((x for x in lista_vpns if x["activa"]), lista_vpns[0] if lista_vpns else None)
    hay_radios, avion = r["radios"]
    idioma_sis, idioma_nombre = r["idioma"]
    d = {s: seccion(s) for s in FABRICA}
    idioma_cod = d["idioma"]["codigo"]
    d.update({
        "zona": td.get("Timezone", ""), "ntp": td.get("NTP") == "yes", "ntp_sincronizado": td.get("NTPSynchronized") == "yes",
        "idioma": idioma_sis, "idioma_nombre": idioma_nombre, "idioma_codigo": idioma_cod,
        "predeterminadas": pred, "candidatas": r["candidatas"], "al_iniciar": r["al_iniciar"],
        "cortafuegos": r["cortafuegos"], "cortafuegos_instalado": _cortafuegos_instalado(),
        "raiz_disponible": AUNORI_RAIZ.exists(), "tiene_tapa": _tiene_tapa(),
        "reposo_config": r["reposo_config"], "reposo_diario": r["reposo_diario"],
        "discos": r["discos"], "cups": r["cups"], "cups_instalado": bool(shutil.which("lpstat")),
        "inactividad_activa": r["inactividad"], "asistente": r["asistente"], "modulos": r["modulos"], "usos": r["usos"], "sesion_respaldo": r["sesion_respaldo"],
        "sistema": {"nombre": so.get("PRETTY_NAME", "").strip('"'), "nucleo": Path("/proc/sys/kernel/osrelease").read_text().strip(),
                    "cpu": cpu, "memoria": mem, "equipo": Path("/proc/sys/kernel/hostname").read_text().strip(), "aunori": r["aunori_v"]},
        "vpn": activa_vpn["nombre"] if activa_vpn else "", "vpn_activa": bool(activa_vpn and activa_vpn["activa"]), "vpns": lista_vpns,
        "hay_radios": hay_radios, "avion": avion,
        **r["equipo"],
        "miniaturas": _tam(LIMPIABLE["miniaturas"]), "papelera": _tam(LIMPIABLE["papelera"]),
    })
    return Resultado(True, idioma.t("Estado de Ajustes."), d)


def impresoras(args: list[str]) -> Resultado:
    """Las impresoras de CUPS (aparte del estado: lpstat espera 1 s a las de la red)."""
    if not shutil.which("lpstat"):
        return Resultado(False, idioma.t("Falta CUPS."), {"impresoras": [], "predeterminada": ""})
    if not _cups_activo():
        return Resultado(False, idioma.t("El servicio de impresión (CUPS) no está activo."), {"impresoras": [], "predeterminada": ""})
    r = subprocess.run(["lpstat", "-p", "-d"], capture_output=True, text=True, timeout=5,
                       env={**os.environ, "LC_ALL": "C"})
    if r.returncode != 0 and "no destinations" not in (r.stderr + r.stdout).lower():
        return Resultado(False, (r.stderr or r.stdout or idioma.t("No se pudo consultar CUPS.")).strip()[:200],
                         {"impresoras": [], "predeterminada": ""})
    pred = ""
    l: list[dict[str, Any]] = []
    for x in r.stdout.splitlines():
        if x.startswith("system default destination:"):
            pred = x.split(":", 1)[1].strip()
        elif x.startswith("printer "):
            partes = x.split()
            nombre = partes[1]
            baja = x.lower()
            activa = "disabled" not in baja
            estado_txt = (idioma.t("Deshabilitada") if not activa
                          else (idioma.t("Imprimiendo") if "now printing" in baja else idioma.t("Lista")))
            l.append({"nombre": nombre, "estado": estado_txt, "activa": activa, "predeterminada": False})
    for item in l:
        item["predeterminada"] = item["nombre"] == pred
    return Resultado(True, idioma.n(len(l), "1 impresora.", "{n} impresoras."), {"impresoras": l, "predeterminada": pred})


def zonas(args: list[str]) -> Resultado:
    return Resultado(True, idioma.t("Zonas horarias."), {"zonas": _zonas()})


def videos(args: list[str]) -> Resultado:
    """Lo último que viste o escuchaste, para «Seguir viendo»: los videos y audios
    de recently-used.xbel y la lista de recientes de VLC (que no escribe en el xbel). Los de VLC no traen
    fecha: se ordenan por la del archivo de VLC, el primero el más nuevo."""
    import datetime as dt
    import xml.etree.ElementTree as ET
    from urllib.parse import unquote, urlparse
    vistos: dict[str, dict[str, Any]] = {}

    def poner(ruta: Path, cuando: str, tipo: str = "") -> None:
        tipo = tipo or ("audio" if ruta.suffix.lower() in _AUDIO else "video")
        if ruta.exists() and cuando > vistos.get(str(ruta), {}).get("cuando", ""):
            vistos[str(ruta)] = {"nombre": ruta.stem, "ruta": str(ruta), "cuando": cuando, "tipo": tipo}

    try:
        raiz = ET.parse(Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share") / "recently-used.xbel").getroot()
    except (OSError, ET.ParseError):
        raiz = None
    ns = {"mime": "http://www.freedesktop.org/standards/shared-mime-info"}
    for b in raiz.findall("bookmark") if raiz is not None else []:
        m = b.find(".//mime:mime-type", ns)
        u = urlparse(b.get("href", ""))
        if m is None or u.scheme != "file" or not m.get("type", "").startswith(("video/", "audio/")):
            continue
        poner(Path(unquote(u.path)), b.get("visited") or b.get("modified") or "", m.get("type", "").split("/")[0])
    vlc = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "vlc/vlc-qt-interface.conf"
    try:
        texto = vlc.read_text(errors="replace")
        base = dt.datetime.fromtimestamp(vlc.stat().st_mtime, dt.timezone.utc)
    except OSError:
        texto = ""
    m = re.search(r"^\[RecentsMRL\][^\[]*?^list=([^\n]*)$", texto, re.M | re.S)
    for i, u in enumerate(x.strip().strip('"') for x in (m.group(1).split(",") if m else [])):
        if u.startswith("file://"):
            poner(Path(unquote(urlparse(u).path)), (base - dt.timedelta(seconds=i)).strftime("%Y-%m-%dT%H:%M:%SZ"))
    lista = sorted(vistos.values(), key=lambda x: x["cuando"], reverse=True)
    return Resultado(True, idioma.n(len(lista), "1 reciente para seguir.", "{n} recientes para seguir."), {"videos": lista[:5]})


_AUDIO = {".mp3", ".flac", ".ogg", ".opus", ".m4a", ".wav", ".aac", ".wma"}


LECTURAS = {"estado": estado, "zonas": zonas, "impresoras": impresoras, "videos": videos, "vpn-elegir": vpn_elegir, "al-entrar": al_entrar.abrir, "unirse": wifi.unirse}
