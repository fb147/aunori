# SPDX-License-Identifier: GPL-3.0-or-later
"""El selector de archivos y carpetas: el del portal del sistema, que siempre está (xdg-desktop-portal), el mismo que abren
las apps. Sin zenity ni kdialog, que una instalación limpia no trae."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from . import idioma

ESPERA = 600        # segundos: si nadie contesta en 10 minutos, se cierra


def elegir(titulo: str, *, carpeta: bool = False, inicio: Path | str | None = None, filtro: tuple[str, tuple[str, ...]] | None = None) -> str:
    """La ruta elegida, o «» si se cerró sin elegir. filtro: («VPN», («*.ovpn», «*.conf»)). RuntimeError si no se puede abrir."""
    if os.environ.get("AUNORI_SIN_SISTEMA") == "1":
        return os.environ.get("AUNORI_ELEGIDA", "")
    try:
        from gi.repository import Gio, GLib
        bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    except Exception as e:  # noqa: BLE001 — sin gi o sin bus
        raise RuntimeError(idioma.t("No se pudo abrir el selector de archivos: {error}", error=str(e)[:120])) from None
    portal, senda = "org.freedesktop.portal.Desktop", "/org/freedesktop/portal/desktop"
    ficha = f"aunori{os.getpid()}"
    pedido = f"{senda}/request/{bus.get_unique_name()[1:].replace('.', '_')}/{ficha}"
    lazo, uris = GLib.MainLoop(), []

    def respuesta(_b: Any, _q: str, _r: str, _i: str, _s: str, datos: Any) -> None:
        codigo, d = datos.unpack()
        if codigo == 0:
            uris.extend(d.get("uris") or [])
        lazo.quit()

    # antes de pedir: si la respuesta llegara enseguida, no se pierde
    bus.signal_subscribe(portal, "org.freedesktop.portal.Request", "Response", pedido, None, Gio.DBusSignalFlags.NONE, respuesta)
    op: dict[str, Any] = {"handle_token": GLib.Variant("s", ficha), "modal": GLib.Variant("b", False)}
    if carpeta:
        op["directory"] = GLib.Variant("b", True)
    if inicio and Path(inicio).is_dir():
        op["current_folder"] = GLib.Variant("ay", [*os.fsencode(str(inicio)), 0])
    if filtro:
        op["filters"] = GLib.Variant("a(sa(us))", [(filtro[0], [(0, x) for x in filtro[1]])])
    try:
        bus.call_sync(portal, senda, "org.freedesktop.portal.FileChooser", "OpenFile", GLib.Variant("(ssa{sv})", ("", titulo, op)),
                      None, Gio.DBusCallFlags.NONE, 30000, None)
    except GLib.Error as e:
        raise RuntimeError(idioma.t("No se pudo abrir el selector de archivos: {error}", error=e.message.split(": ")[-1][:120])) from None
    GLib.timeout_add_seconds(ESPERA, lazo.quit)
    lazo.run()
    return Gio.File.new_for_uri(uris[0]).get_path() or "" if uris else ""
