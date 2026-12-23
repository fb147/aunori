# SPDX-License-Identifier: GPL-3.0-or-later
"""La sesión de respaldo (02 §5.1, módulo «niri»), vista desde Aunori: pasar a ella ahora, y a cuál se entra al encender.

Quién abre cada sesión y qué hacer si Aunori falla no está aquí: lo decide /usr/lib/aunori/entrar, que no usa nada de
Aunori. Aquí solo se le deja escrito qué abrir cuando termine esta sesión."""

from __future__ import annotations

import re
import shutil
from pathlib import Path
from typing import Any

from . import idioma
from .base import llamar_raiz, runtime_dir

ENTRAR = Path("/usr/lib/aunori/entrar")
SDDM = Path("/etc/sddm.conf.d/zz-aunori.conf")
TEMA = Path("/var/lib/aunori/entrada/theme.conf.user")
SESIONES = {"aunori": "aunori", "respaldo": "aunori-respaldo"}


def _de_entrar() -> Path:
    return runtime_dir().parent / "aunori-entrada"


def puesta() -> bool:
    return ENTRAR.exists() and shutil.which("niri") is not None


def a_mano() -> bool:
    """¿Se puede pasar sin cerrar la sesión del todo? Solo si a esta la abrió «entrar» y sigue esperando a que termine."""
    try:
        pid = int((_de_entrar() / "pid").read_text())
        return puesta() and str(ENTRAR).encode() in Path(f"/proc/{pid}/cmdline").read_bytes().split(b"\0")
    except (OSError, ValueError):
        return False


def comprobar() -> None:
    if not puesta():
        raise ValueError(idioma.t("Falta la sesión de respaldo: instálala en Ajustes › Sistema."))
    if not a_mano():
        raise ValueError(idioma.t("Esta sesión se abrió sin su respaldo: ciérrala y, en la pantalla de entrada, elige «Sesión de respaldo»."))


def pedir() -> None:
    """Lo último antes de salir de Hyprland: qué abrir después. «entrar» lo usa una vez y lo borra."""
    comprobar()
    (_de_entrar() / "siguiente").write_text("respaldo\n", encoding="utf-8")


# ── A cuál se entra al encender ──────────────────────────────────────────────────────────

def _valor(f: Path, clave: str) -> str:
    try:
        m = re.search(rf"^{clave}=(.*)$", f.read_text(encoding="utf-8"), flags=re.M)
    except OSError:
        return ""
    return m.group(1).strip() if m else ""


def al_encender() -> str:
    # con entrada directa manda su sesión; sin ella, la que viene elegida en la pantalla de entrada
    s = _valor(SDDM, "Session") or _valor(TEMA, "sesion")
    return "respaldo" if s == SESIONES["respaldo"] else "aunori"


def validar(args: list[str]) -> str:
    if len(args) != 1 or args[0] not in SESIONES:
        raise ValueError(idioma.t("Di a cuál entrar al encender: aunori o respaldo."))
    if not puesta():
        raise ValueError(idioma.t("Falta la sesión de respaldo: instálala en Ajustes › Sistema."))
    if not SDDM.exists():
        raise ValueError(idioma.t("Eso se elige en la pantalla de entrada de Aunori, y este equipo usa otra."))
    return args[0]


def poner(v: str) -> None:
    r = llamar_raiz("al-encender", v)
    if not r.ok:
        raise RuntimeError(r.mensaje)


def nombre(v: str) -> str:
    return idioma.t("Sesión de respaldo") if v == "respaldo" else "Aunori"


def estado() -> dict[str, Any]:
    p = puesta()
    return {"puesta": p, "a_mano": p and a_mano(), "al_encender": al_encender() if p and SDDM.exists() else None,
            "directa": bool(_valor(SDDM, "Session"))}
