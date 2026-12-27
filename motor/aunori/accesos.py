# SPDX-License-Identifier: GPL-3.0-or-later
"""Los accesos de aplicación (.desktop): dónde están, qué dicen y cómo se llama cada app en el idioma elegido.

Son cientos, y los consultan las apps predeterminadas, los juegos, la sesión que se reabre y el asistente en cada
orden. Lo leído queda en memoria y solo se vuelve a leer el archivo que cambió."""

from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

from . import idioma
from .base import ejecutar

_LEIDO: dict[str, tuple[tuple[int, int, int], dict[str, str]]] = {}
_ABRE: dict[str, str] = {}
_ABRE_DE: list[tuple] = [()]


def carpetas() -> tuple[Path, ...]:
    """De la que manda a la que menos: lo de la persona tapa a lo del sistema."""
    casa = Path.home() / ".local/share"
    return (casa / "applications", casa / "flatpak/exports/share/applications",
            Path("/usr/local/share/applications"), Path("/usr/share/applications"),
            Path("/var/lib/flatpak/exports/share/applications"))


def _firma(ruta: str | Path) -> tuple[int, int, int]:
    s = os.stat(ruta)
    return s.st_mtime_ns, s.st_size, s.st_ino


def leer(f: Path) -> dict[str, str]:
    """Los campos de [Desktop Entry]; vacío si no se puede leer. Es lo guardado: no se modifica."""
    ruta = str(f)
    try:
        firma = _firma(ruta)
        sabido = _LEIDO.get(ruta)
        if sabido and sabido[0] == firma:
            return sabido[1]
        texto = f.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return {}
    campos: dict[str, str] = {}
    dentro = False
    for linea in texto.splitlines():
        if linea.startswith("["):
            dentro = linea.strip() == "[Desktop Entry]"
        elif dentro and "=" in linea and not linea.startswith("#"):
            k, _, v = linea.partition("=")
            campos.setdefault(k.strip(), v.strip())
    _LEIDO[ruta] = (firma, campos)
    return campos


def todos() -> dict[str, dict[str, str]]:
    """«id.desktop» → sus campos. Si está en varias carpetas, vale la primera."""
    r: dict[str, dict[str, str]] = {}
    for d in carpetas():
        try:
            nombres = sorted(n for n in os.listdir(d) if n.endswith(".desktop"))
        except OSError:
            continue
        for n in nombres:
            if n not in r:
                r[n] = leer(d / n)
    return r


def buscar(id_: str) -> Path | None:
    """El archivo de una app por su id, con «.desktop» o sin él."""
    nombre = id_ if id_.endswith(".desktop") else id_ + ".desktop"
    return next((d / nombre for d in carpetas() if (d / nombre).exists()), None)


def _en_idioma(c: dict[str, str], campo: str) -> str:
    cod = idioma.activo()
    claves = (f"{campo}[pt_BR]", f"{campo}[pt]", campo) if cod == "pt" else (campo,) if cod == "en" else (f"{campo}[{cod}]", campo)
    return next((c[k] for k in claves if c.get(k)), "")


def nombre(c: dict[str, str], respaldo: str) -> str:
    """Cómo se llama en el idioma elegido."""
    return _en_idioma(c, "Name") or respaldo


def orden(c: dict[str, str]) -> str:
    """Lo que ejecuta, sin los huecos para archivos (%U, %f…) ni las marcas de Flatpak alrededor (@@u … @@)."""
    return re.sub(r"\s+(?:%[fFuUdDnNickvm]|@@u?)(?=\s|$)", "", c.get("Exec", "")).strip()


def describe(c: dict[str, str]) -> str:
    """Para qué sirve, según su acceso; vacío si no lo dice."""
    return _en_idioma(c, "Comment")


def oculta(c: dict[str, str]) -> bool:
    return c.get("NoDisplay", "").lower() == "true" or c.get("Hidden", "").lower() == "true"


# Los dos accesos de Aunori para lo que ninguna app abre (sin_app.py). «zz-»: KDE ordena por nombre, y así van al final
SIN_APP = ("zz-aunori-documentos.desktop", "zz-aunori-sin-app.desktop")
_ALIAS: dict[str, str] = {}


def tipo_real(tipo: str) -> str:
    """El nombre de hoy de un tipo: «video/x-matroska» es «video/matroska», y las apps siguen diciendo el de antes."""
    if not _ALIAS:
        try:
            _ALIAS.update(x.split() for x in Path("/usr/share/mime/aliases").read_text(encoding="utf-8").splitlines() if len(x.split()) == 2)
        except OSError:
            pass
        _ALIAS.setdefault("", "")
    return _ALIAS.get(tipo, tipo)


def tipos_de(id_: str) -> list[str]:
    """Los tipos que una app dice abrir, con los de sus accesos ocultos que se llaman igual (Okular pone ahí los suyos)."""
    vistas = todos()
    c = vistas.get(id_) or {}
    r: dict[str, None] = {}
    for x in vistas.values():
        if x is c or (c and x.get("NoDisplay") == "true" and x.get("Name") == c.get("Name")):
            r.update(dict.fromkeys(t for t in x.get("MimeType", "").split(";") if t))
    return list(r)


def quien_abre(tipo: str) -> str:
    """La primera app que dice abrir justo ese tipo, sin contar las de Aunori; vacío si ninguna."""
    real = tipo_real(tipo)
    for id_, c in todos().items():
        if id_ not in SIN_APP and c.get("Hidden") != "true" and c.get("Exec") and any(tipo_real(t) == real for t in c.get("MimeType", "").split(";") if t):
            return id_
    return ""


def abre_con(tipo: str) -> str:
    """El id de la app que abre un tipo («text/html»), según xdg-mime. Se vuelve a preguntar solo si cambió algo de lo
    que él lee: es un guion que tarda, y el asistente lo pide en cada orden."""
    conf = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    ahora = []
    for d in (conf, Path("/etc/xdg"), *carpetas()):
        for n in ("mimeapps.list", "hyprland-mimeapps.list", "mimeinfo.cache"):
            try:
                ahora.append((str(d), n, *_firma(d / n)))
            except OSError:
                pass
    if _ABRE_DE[0] != tuple(ahora):
        _ABRE_DE[0] = tuple(ahora)
        _ABRE.clear()
    if tipo not in _ABRE:
        try:
            x = ejecutar(["xdg-mime", "query", "default", tipo], timeout=5).stdout.strip()
            _ABRE[tipo] = "" if x in SIN_APP else x
        except (OSError, subprocess.TimeoutExpired):
            return ""
    return _ABRE[tipo]
