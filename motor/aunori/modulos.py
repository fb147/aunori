# SPDX-License-Identifier: GPL-3.0-or-later
"""Los módulos de Aunori y su actualización, desde Ajustes (10 §6 y §8).

Las dos cosas piden contraseña y tardan: se hacen a la vista, en una terminal que al final dice si salió bien. Aquí se
sabe qué módulos hay, cuáles sirven en este equipo y cuáles están puestos de verdad (no los que dice el registro:
«modulos/x/quitar» a mano no lo cambia, y la siguiente actualización los volvía a poner)."""

from __future__ import annotations

import os
import re
import shutil
from pathlib import Path
from typing import Any

from . import idioma
from .base import ejecutar, lanzar, ruta_repo, xdg_dir

ORDEN = ("raiz", "arranque", "niri", "reposo", "guardian", "hibernacion", "asistente", "juegos", "nvidia", "teclado-rgb")
EN_LA_CUENTA = {"asistente": "aunori-asistente.service", "reposo": "aunori-inactividad.service"}
CON_LA_SESION = "hyprland-session.target.wants"       # aquí deja «systemctl enable» el enlace que arranca cada uno al entrar


def textos() -> dict[str, tuple[str, str]]:
    """Cómo se llama cada uno para la persona, y qué le da."""
    return {
        "raiz": (idioma.t("Permisos de sistema"), idioma.t("Energía, tapa, instantáneas y arranque sin pedirte la contraseña cada vez; solo en tu sesión")),
        "arranque": (idioma.t("Arranque y entrada"), idioma.t("La pantalla de arranque, la contraseña del disco y la entrada, con tu paisaje")),
        "niri": (idioma.t("Sesión de respaldo"), idioma.t("Un escritorio sencillo, aparte de Aunori: entra solo si Aunori no abre dos veces, y trae «Reparar Aunori». Unos 56 MB")),
        "reposo": (idioma.t("Suspensión e inactividad"), idioma.t("Cuándo se atenúa y se apaga la pantalla y se bloquea el equipo; en una portátil, también la tapa y la batería al 5 %")),
        "guardian": (idioma.t("Guardián de la funda"), idioma.t("Si se queda despierto con la tapa cerrada, lo hiberna antes de que se caliente; y lleva un diario del reposo")),
        "hibernacion": (idioma.t("Hibernar"), idioma.t("Apagarse del todo y volver como estaba; al suspender, hiberna a los 10 min")),
        "asistente": (idioma.t("Asistente"), idioma.t("Peticiones rápidas del equipo y tus proyectos, por voz o texto, y dictado. Baja unos 500 MB")),
        "juegos": (idioma.t("Steam y Epic Games"), idioma.t("Las tiendas, en el entorno Juegos, y tus juegos en el muelle")),
        "nvidia": (idioma.t("Gráfica NVIDIA"), idioma.t("Video acelerado, y que la gráfica vuelva bien al suspender e hibernar")),
        "teclado-rgb": (idioma.t("Luz del teclado"), idioma.t("El color del teclado sigue al del paisaje")),
    }


def _swap_alcanza() -> bool:
    """¿Hay swap en disco (zram no cuenta) para guardar toda la memoria?"""
    try:
        ram = int(next(x for x in Path("/proc/meminfo").read_text().splitlines() if x.startswith("MemTotal:")).split()[1])
        swap = sum(int(x.split()[2]) for x in Path("/proc/swaps").read_text().splitlines()[1:] if "zram" not in x)
    except (OSError, ValueError, IndexError, StopIteration):
        return False
    return 0 < ram <= swap


def sirve(m: str) -> bool:
    """¿Tiene sentido en este equipo? (lo mismo que mira «instalar» antes de ofrecerlo)"""
    from . import hardware
    hw = hardware.cargar_hardware()
    portatil = (hw.get("portatil") or {}).get("es_portatil") is True
    return {"nvidia": lambda: hw.get("nvidia") is True, "teclado-rgb": lambda: (hw.get("teclado_rgb") or {}).get("tipo") == "msi",
            "guardian": lambda: portatil, "hibernacion": lambda: portatil and _swap_alcanza()}.get(m, lambda: True)()


def _unidades() -> Path:
    return xdg_dir("XDG_CONFIG_HOME", ".config") / "systemd" / "user"


def puesto(m: str) -> bool:
    """¿Está? Se mira lo primero de lo que crea (su lista «archivos») o, si vive en la cuenta, su servicio."""
    if m == "juegos":
        return any(shutil.which(x) for x in ("steam", "epic-games-launcher"))
    if m in EN_LA_CUENTA:
        return (_unidades() / EN_LA_CUENTA[m]).exists()
    try:
        primero = (ruta_repo() / "modulos" / m / "archivos").read_text(encoding="utf-8").split()[0]
    except (OSError, IndexError):
        return False
    return Path(primero).expanduser().exists()


def apagado(m: str) -> bool:
    """Puesto, pero la persona lo apagó (13 §13.1): no arranca con la sesión. «Detenido» es otra cosa: debía correr y se
    cayó. Se mira el enlace, sin preguntarle a systemd: lo consultan una tecla, la terminal y cada paso del tema."""
    return m in EN_LA_CUENTA and puesto(m) and not os.path.lexists(_unidades() / CON_LA_SESION / EN_LA_CUENTA[m])


def activo(m: str) -> bool:
    return puesto(m) and not apagado(m)


def para_actualizar(registro: list[str]) -> list[str]:
    """Los que «instalar --actualizar» vuelve a aplicar: los de esta cuenta que siguen puestos. El asistente vive entero
    en la carpeta de la persona, así que cuenta aunque se haya puesto a mano."""
    r = [m for m in registro if puesto(m) or m not in ORDEN]
    return r + (["asistente"] if "asistente" not in r and puesto("asistente") else [])


def estado() -> list[dict[str, Any]]:
    t = textos()
    return [{"id": m, "nombre": t[m][0], "detalle": t[m][1], "puesto": p}
            for m in ORDEN if (p := puesto(m)) or sirve(m)]


# ── Programas por uso (10 §7) ────────────────────────────────────────────────────────────

ORDEN_USOS = ("estudiar", "oficina", "programar", "jugar", "foto")


def _uso(u: str) -> dict[str, Any]:
    """Lo que dice paquetes/usos/<uso>.txt: el mismo archivo que lee «instalar»."""
    texto = (ruta_repo() / "paquetes" / "usos" / f"{u}.txt").read_text(encoding="utf-8")
    campos = dict(re.findall(r"^# (nombre|trae|descarga|entorno|modulo): (.+)$", texto, re.M))
    return {**campos, "paquetes": [x for x in (l.split("#")[0].strip() for l in texto.splitlines()) if x]}


def usos() -> list[dict[str, Any]]:
    """Los usos, con lo que trae cada uno y si ya está. Se mira qué hay de verdad, no lo que dice el registro."""
    todos = {u: _uso(u) for u in ORDEN_USOS}
    cada = {y for x in todos.values() for p in x["paquetes"] for y in p.split("|")}
    faltan = set(ejecutar(["pacman", "-T", *sorted(cada)], timeout=10).stdout.split())
    r = []
    for u, x in todos.items():
        esta = [any(y not in faltan for y in p.split("|")) for p in x["paquetes"]] + ([puesto(x["modulo"])] if x.get("modulo") else [])
        r.append({"id": u, "nombre": idioma.t(x["nombre"]), "detalle": idioma.t(x["trae"]), "descarga": int(x.get("descarga") or 0),
                  "entorno": x.get("entorno", ""), "puesto": all(esta)})
    return r


def validar_uso(args: list[str]) -> str:
    if len(args) != 1 or args[0] not in ORDEN_USOS:
        raise ValueError(idioma.t("Di un uso: {lista}.", lista=", ".join(ORDEN_USOS)))
    return args[0]


def orden_uso(u: str) -> list[str]:
    return [str(ruta_repo() / "instalar"), "--solo-usos", u]


def instalar_uso(u: str) -> None:
    nombre = idioma.t(_uso(u)["nombre"])
    en_terminal(idioma.t("Programas para «{nombre}»", nombre=nombre), idioma.t("Aunori: programas para «{nombre}» (pide tu contraseña).", nombre=nombre), orden_uso(u))


# «$1» lo que va a hacer; «$2» y «$3», cómo se dice que salió bien o mal; «$4», cómo cerrar; lo demás, la orden
_GUION = ('printf "%s\\n\\n" "$1"; bien=$2 mal=$3 cierra=$4; shift 4; "$@"; c=$?; '
          'if [ $c -eq 0 ]; then printf "\\n%s\\n" "$bien"; else printf "\\n%s\\n" "$mal"; fi; read -r -p "$cierra " _; exit $c')


def en_terminal(titulo: str, dice: str, orden: list[str], bien: str = "") -> None:
    lanzar(["kitty", "--title", titulo, "sh", "-c", _GUION, "aunori", dice, bien or idioma.t("Listo."),
            idioma.t("No terminó: lo de arriba dice por qué."), idioma.t("Intro para cerrar."), *orden])


def validar(args: list[str]) -> str:
    if len(args) != 1 or args[0] not in ORDEN:
        raise ValueError(idioma.t("Di un módulo: {lista}.", lista=", ".join(ORDEN)))
    return args[0]


def encendido(m: str) -> bool:
    return ejecutar(["systemctl", "--user", "is-active", "--quiet", EN_LA_CUENTA[m]], timeout=5).returncode == 0


def validar_encender(args: list[str]) -> str:
    m = validar(args)
    if m not in EN_LA_CUENTA or not puesto(m):
        raise ValueError(idioma.t("«{modulo}» no tiene un servicio que encender.", modulo=m))
    return m


def encender(m: str) -> None:
    """El módulo está, pero su servicio se detuvo: se enciende y queda para las próximas veces."""
    ejecutar(["systemctl", "--user", "reset-failed", EN_LA_CUENTA[m]], timeout=10)     # si se rindió tras varias caídas
    r = ejecutar(["systemctl", "--user", "enable", "--now", EN_LA_CUENTA[m]], timeout=30)
    if r.returncode != 0:
        raise RuntimeError(idioma.t("No arrancó: {causa}", causa=(r.stderr.strip().splitlines() or ["?"])[-1][:160]))
    _al_cambiar(m)


def apagar(m: str) -> None:
    """Se detiene y ya no arranca con la sesión. Sin «systemctl disable»: la unidad es un enlace al repositorio, y la
    borraría también, como si el módulo no estuviera puesto."""
    (_unidades() / CON_LA_SESION / EN_LA_CUENTA[m]).unlink(missing_ok=True)
    ejecutar(["systemctl", "--user", "daemon-reload"], timeout=30)
    _al_cambiar(m)
    r = ejecutar(["systemctl", "--user", "stop", EN_LA_CUENTA[m]], timeout=60)
    if r.returncode != 0:
        raise RuntimeError(idioma.t("No se detuvo: {causa}", causa=(r.stderr.strip().splitlines() or ["?"])[-1][:160]))


def _al_cambiar(m: str) -> None:
    if m == "asistente":
        from . import asistente_ajustes
        asistente_ajustes.al_dia()


def instalar(m: str) -> None:
    nombre = textos()[m][0]
    en_terminal(idioma.t("Instalar «{nombre}»", nombre=nombre), idioma.t("Aunori: instalar «{nombre}» (puede pedir tu contraseña).", nombre=nombre),
                [str(ruta_repo() / "instalar"), "--solo", m])


def validar_quitar(args: list[str]) -> str:
    if args != ["asistente"]:
        raise ValueError(idioma.t("Desde aquí solo se quita el asistente; los demás, con «modulos/<módulo>/quitar»."))
    if not puesto("asistente"):
        raise ValueError(idioma.t("El asistente no está instalado."))
    return "asistente"


def quitar(m: str) -> None:
    """A la vista, como instalar: la terminal dice qué se borra y pregunta (13 §13.1)."""
    nombre = textos()[m][0]
    en_terminal(idioma.t("Quitar «{nombre}»", nombre=nombre), idioma.t("Aunori: quitar «{nombre}» de este equipo.", nombre=nombre),
                [str(ruta_repo() / "modulos" / m / "quitar")], bien=idioma.t("Eso es todo."))


def actualizar_aunori() -> None:
    en_terminal(idioma.t("Actualizar Aunori"), idioma.t("Aunori: traer lo nuevo y aplicarlo (puede pedir tu contraseña)."), [str(ruta_repo() / "actualizar")])


def actualizar_sistema() -> None:
    """Con paru entran también los paquetes de AUR: sin eso, el grabador de pantalla se queda viejo y deja de arrancar."""
    orden = ["paru", "-Syu", "--skipreview"] if shutil.which("paru") else ["sudo", "pacman", "-Syu"]
    en_terminal(idioma.t("Actualizar el sistema"), idioma.t("Aunori: actualizar el sistema (pide tu contraseña)."), orden)


# ── Lo que a una fila de Ajustes le puede faltar ─────────────────────────────────────────

def _preparaciones() -> dict[str, tuple[str, str]]:
    """Cómo se llama y la orden que lo deja listo: instalado y encendido, no solo el paquete."""
    cortafuegos = ("sudo systemctl enable --now firewalld" if shutil.which("firewalld") and not shutil.which("ufw") else
                   "sudo pacman -S --needed ufw && sudo ufw --force enable && sudo systemctl enable --now ufw")
    return {
        "impresoras": (idioma.t("Impresoras"), "sudo pacman -S --needed cups && sudo systemctl enable --now cups.service"),
        "cortafuegos": (idioma.t("Cortafuegos"), cortafuegos),
        "respaldo": (idioma.t("Respaldo"), "sudo pacman -S --needed restic"),
        "drive": ("Google Drive", "sudo pacman -S --needed rclone"),
        "nucleo-juegos": (idioma.t("Modo juegos"), "sudo eac-setup"),
    }


def validar_preparar(args: list[str]) -> str:
    if len(args) != 1 or args[0] not in _preparaciones():
        raise ValueError(idioma.t("Di qué preparar: {lista}.", lista=", ".join(_preparaciones())))
    if args[0] == "nucleo-juegos" and not shutil.which("eac-setup"):
        raise ValueError(idioma.t("Ese núcleo es de CachyOS, y este sistema no lo tiene."))
    return args[0]


def preparar(cosa: str) -> None:
    nombre, orden = _preparaciones()[cosa]
    en_terminal(idioma.t("Preparar «{nombre}»", nombre=nombre),
                idioma.t("Aunori: preparar «{nombre}» (pide tu contraseña). Se corre:", nombre=nombre) + "\n  " + orden, ["sh", "-c", orden])
