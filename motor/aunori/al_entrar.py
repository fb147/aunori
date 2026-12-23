# SPDX-License-Identifier: GPL-3.0-or-later
"""Las apps que se abren al iniciar sesión (10 §3): la norma de freedesktop (~/.config/autostart y /etc/xdg/autostart),
como en cualquier escritorio.

Las abre systemd, con «xdg-desktop-autostart.target». Ese grupo no se deja arrancar a mano, solo como dependencia de otra
unidad: por eso existe systemd/aunori-apps.target. Antes de abrirlas se espera a que haya bandeja (una app que no la
encuentra al abrir se queda sin su ícono) y se apartan, solo en esta sesión, las que harían lo que ya hace Aunori.
"""

from __future__ import annotations

import os
import re
import shutil
from pathlib import Path
from typing import Any

from . import accesos, idioma
from .acciones import accion
from .base import Resultado, ejecutar, runtime_dir, xdg_dir

ESCRITORIO = "Hyprland"
# Otro agente de Bluetooth que conteste por Aunori, otro ícono de red y la bienvenida de la distribución
DUPLICAN = ("blueman.desktop", "nm-applet.desktop", "cachyos-hello.desktop")
BANDEJA = "org.kde.StatusNotifierWatcher"


def propia() -> Path:
    return xdg_dir("XDG_CONFIG_HOME", ".config") / "autostart"


def _carpetas() -> list[Path]:
    """De la que manda a la que menos."""
    return [propia(), *(Path(d) / "autostart" for d in (os.environ.get("XDG_CONFIG_DIRS") or "/etc/xdg").split(":") if d)]


def _verdad(c: dict[str, str], clave: str) -> bool:
    return c.get(clave, "").lower() == "true"


def _toca(c: dict[str, str]) -> bool:
    """¿Se abre en esta sesión? Lo mismo que mira systemd."""
    solo, menos = ([x for x in c.get(k, "").split(";") if x] for k in ("OnlyShowIn", "NotShowIn"))
    probar = c.get("TryExec", "")
    return bool(c.get("Exec")) and not _verdad(c, "Hidden") and not _verdad(c, "X-systemd-skip") \
        and (not solo or ESCRITORIO in solo) and ESCRITORIO not in menos and (not probar or shutil.which(probar) is not None)


def _todas() -> dict[str, Path]:
    r: dict[str, Path] = {}
    for d in _carpetas():
        for f in sorted(d.glob("*.desktop")) if d.is_dir() else []:
            r.setdefault(f.name, f)
    return r


def lista() -> list[dict[str, str]]:
    """Las que se abren, con su nombre y para qué sirven. Las piezas del sistema que no se ven (NoDisplay) no se cuentan: no son apps."""
    out = []
    for n, f in _todas().items():
        c = accesos.leer(f)
        if n not in DUPLICAN and _toca(c) and (f.parent == propia() or not _verdad(c, "NoDisplay") or "tray" in c.get("Exec", "")):
            out.append({"id": n, "nombre": accesos.nombre(c, n.removesuffix(".desktop")), "detalle": accesos.describe(c)})
    return sorted(out, key=lambda x: x["nombre"].lower())


def _abre(id_: str) -> bool:
    return any(x["id"] == id_ for x in lista())


def _con(texto: str, linea: str) -> str:
    """La línea, justo debajo de [Desktop Entry]."""
    return re.sub(r"(?m)^(\[Desktop Entry\][^\n]*\n)", lambda m: m[1] + linea + "\n", texto, count=1)


def _apagar(id_: str) -> None:
    f, texto = propia() / id_, ""
    try:
        texto = f.read_text(encoding="utf-8", errors="replace")
    except OSError:
        pass
    if texto and "X-Aunori=true" in texto:                  # la agregó Aunori: se quita
        f.unlink()
    elif texto:                                             # la puso la persona: solo se apaga, sin perder lo que escribió
        f.write_text(_con(re.sub(r"(?m)^Hidden\s*=.*\n?", "", texto), "Hidden=true"), encoding="utf-8")
    if _abre(id_):                                          # es del sistema: una copia que la calla aquí, y no en otros escritorios
        texto = _todas()[id_].read_text(encoding="utf-8", errors="replace")
        menos = "".join(re.findall(r"(?m)^NotShowIn\s*=\s*(.*?);?\s*$", texto)[:1])
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(_con(re.sub(r"(?m)^(?:NotShowIn|OnlyShowIn)\s*=.*\n?", "", texto),
                          f"X-Aunori=true\nNotShowIn={menos + ';' if menos else ''}{ESCRITORIO};"), encoding="utf-8")


def _encender(id_: str) -> None:
    f = propia() / id_
    if f.exists():
        texto = f.read_text(encoding="utf-8", errors="replace")
        if "X-Aunori=true" in texto:
            f.unlink()                                      # nuestra copia que la callaba: vuelve a valer la del sistema
        else:
            f.write_text(re.sub(r"(?m)^Hidden\s*=.*\n?", "", texto), encoding="utf-8")
    if not _abre(id_) and (o := accesos.buscar(id_)):
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(_con(o.read_text(encoding="utf-8", errors="replace"), "X-Aunori=true"), encoding="utf-8")


def _validar(args: list[str]) -> dict[str, Any]:
    from .preferencias import _si
    if len(args) < 2:
        raise ValueError(idioma.t("Uso: aunori apps inicio <app> <sí|no>."))
    si, dicha = _si(args[-1]), " ".join(args[:-1])
    id_ = dicha if dicha.endswith(".desktop") else dicha + ".desktop"
    todas = _todas()
    if id_ not in todas and not accesos.buscar(id_):
        suya = next((x["id"] for x in lista() if x["nombre"].lower() == dicha.lower()), "")
        if not suya:
            from . import dispositivos
            suya = dispositivos.app(dicha)
        id_ = suya
    f = todas.get(id_) or accesos.buscar(id_)
    if not f:
        raise ValueError(idioma.t("No encuentro la app «{app}».", app=dicha))
    return {"app": id_, "nombre": accesos.nombre(accesos.leer(f), id_.removesuffix(".desktop")), "abre": si}


def _poner(v: Any) -> None:
    if isinstance(v, list):                                 # anotado antes: la lista entera de las de la persona
        suyas = {f.name for f in propia().glob("*.desktop") if _toca(accesos.leer(f))}
        for id_ in suyas - set(v):
            _apagar(id_)
        for id_ in set(v) - suyas:
            _encender(id_)
        return
    if _abre(v["app"]) != v["abre"]:
        (_encender if v["abre"] else _apagar)(v["app"])


accion(id="apps.inicio", area="apps", orden="inicio", resumen="Abrir al iniciar sesión", uso='"<app>" <sí|no>',
       validar=_validar, leer=lambda: None, leer_de=lambda v: {**v, "abre": _abre(v["app"])}, aplicar=_poner,
       verificar=lambda v: isinstance(v, list) or _abre(v["app"]) == v["abre"],
       describir=lambda v: f"{v['nombre']}: {idioma.t('sí' if v['abre'] else 'no')}" if isinstance(v, dict) else ", ".join(v) or idioma.t("ninguna"))


def _unidad(id_: str) -> str:
    """El nombre que le pone systemd: los guiones van como «\\x2d»."""
    limpio = "".join(c if re.fullmatch(r"[A-Za-z0-9:_.]", c) else "".join(f"\\x{b:02x}" for b in c.encode()) for c in id_.removesuffix(".desktop"))
    return f"app-{limpio}@autostart.service"


def _apartar() -> None:
    """Las que duplican a Aunori no se abren mientras el escritorio sea este. Vive en /run: otra sesión no lo nota."""
    base = runtime_dir().parent / "systemd" / "user"
    for id_ in DUPLICAN:
        if id_ in _todas():
            d = base / f"{_unidad(id_)}.d"
            d.mkdir(parents=True, exist_ok=True)
            (d / "aunori.conf").write_text(f"[Unit]\nConditionEnvironment=!XDG_CURRENT_DESKTOP={os.environ.get('XDG_CURRENT_DESKTOP') or ESCRITORIO}\n",
                                           encoding="utf-8")


def abrir(args: list[str]) -> Resultado:
    """La llama Hyprland una vez por sesión (09-arranque.lua), con las variables ya puestas."""
    _apartar()
    ejecutar(["systemctl", "--user", "daemon-reload"], timeout=20)       # las que cambiaron desde que entró la cuenta
    ejecutar(["gdbus", "wait", "--session", "--timeout", "15", BANDEJA], timeout=20)
    r = ejecutar(["systemctl", "--user", "start", "aunori-apps.target"], timeout=30)
    if r.returncode != 0:
        return Resultado(False, idioma.t("No se abrieron las apps del inicio: {error}", error=(r.stderr or "").strip()[:200]))
    return Resultado(True, idioma.t("Apps del inicio: {lista}.", lista=", ".join(x["nombre"] for x in lista()) or idioma.t("ninguna")))
