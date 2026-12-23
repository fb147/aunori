# SPDX-License-Identifier: GPL-3.0-or-later
"""Unirse a una red Wi-Fi que pide más que su contraseña (05 §4): una oculta, o una con usuario y contraseña (eduroam, la
de una empresa). Las demás las conecta el shell, con Quickshell.

Lo que se escribe llega en JSON por la entrada estándar, nunca en la orden, que cualquier programa puede ver:
  {"red": "eduroam", "seguridad": "empresa", "usuario": "…", "clave": "…", "dominio": "", "metodo": "peap", "oculta": false}
«seguridad»: «abierta», «clave» o «empresa». Se habla con NetworkManager por D-Bus; la red se guarda solo si conectó.
"""

from __future__ import annotations

import json
import os
import re
import signal
import sys
import uuid
from typing import Any

from . import idioma
from .base import Resultado

NM, RUTA = "org.freedesktop.NetworkManager", "/org/freedesktop/NetworkManager"
APARATO, ACTIVA = f"{NM}.Device", f"{NM}.Connection.Active"
AJUSTES, GUARDADA = f"{NM}.Settings", f"{NM}.Settings.Connection"
T_UNIRSE = 60_000                                                # NetworkManager espera 45 s una dirección
WIFI, ACTIVADA, SOLTADA, FALLO = 2, 2, 4, 120                     # NMDeviceType, NMActiveConnectionState y NMDeviceState
SIN_CLAVE = {7, 8, 9, 10, 11}                                     # NMDeviceStateReason: la clave o quien la comprueba
NO_ESTA, SIN_DIRECCION = 53, {5, 15, 16, 17}


def leer(dicho: str) -> dict[str, Any]:
    """Lo que llegó, revisado: ValueError con qué falta."""
    try:
        d = json.loads(dicho)
        d = {k: d.get(k) or "" for k in ("red", "seguridad", "usuario", "clave", "dominio", "metodo", "oculta")}
    except (ValueError, AttributeError):
        raise ValueError(idioma.t("Escribe el nombre de la red.")) from None
    d.update(red=str(d["red"]).strip("\r\n"), usuario=str(d["usuario"]).strip(), dominio=str(d["dominio"]).strip().lstrip("@*."),
             clave=str(d["clave"]), oculta=bool(d["oculta"]), metodo="ttls" if d["metodo"] == "ttls" else "peap")
    if not d["red"].strip():
        raise ValueError(idioma.t("Escribe el nombre de la red."))
    if len(d["red"].encode()) > 32:
        raise ValueError(idioma.t("Ese nombre es muy largo: el de una red tiene 32 letras como máximo."))
    if d["seguridad"] not in ("abierta", "clave", "empresa"):
        d["seguridad"] = "empresa" if d["usuario"] else "clave" if d["clave"] else "abierta"
    if d["seguridad"] == "clave" and not (8 <= len(d["clave"].encode()) <= 63 or re.fullmatch(r"[0-9a-fA-F]{64}", d["clave"])):
        raise ValueError(idioma.t("Las contraseñas de Wi-Fi tienen al menos 8 caracteres."))
    if d["seguridad"] == "empresa" and not (d["usuario"] and d["clave"]):
        raise ValueError(idioma.t("Escribe el usuario y la contraseña que te dieron para esta red."))
    return d


def ajustes(d: dict[str, Any]) -> dict[str, dict[str, tuple[str, Any]]]:
    """La red como la guarda NetworkManager: sección → clave → (tipo de D-Bus, valor)."""
    s: dict[str, dict[str, tuple[str, Any]]] = {
        "connection": {"id": ("s", d["red"]), "uuid": ("s", str(uuid.uuid4())), "type": ("s", "802-11-wireless")},
        "802-11-wireless": {"ssid": ("ay", d["red"].encode()), "mode": ("s", "infrastructure"), "hidden": ("b", d["oculta"])}}
    if d["seguridad"] == "clave":
        s["802-11-wireless-security"] = {"key-mgmt": ("s", "wpa-psk"), "psk": ("s", d["clave"])}      # WPA2 y WPA3
    elif d["seguridad"] == "empresa":
        s["802-11-wireless-security"] = {"key-mgmt": ("s", "wpa-eap")}
        s["802-1x"] = {"eap": ("as", [d["metodo"]]), "identity": ("s", d["usuario"]), "password": ("s", d["clave"]),
                       "phase2-auth": ("s", "pap" if d["metodo"] == "ttls" else "mschapv2")}
        if d["dominio"]:                                          # el servidor tiene que ser el de la escuela, con certificado
            s["802-1x"].update({"system-ca-certs": ("b", True), "domain-suffix-match": ("s", d["dominio"])})
    return s


def explica(d: dict[str, Any], motivo: int) -> str:
    """Por qué no se pudo, y qué hacer."""
    if motivo in SIN_CLAVE and d["seguridad"] == "empresa":
        if d["dominio"]:
            return idioma.t("«{nombre}» no te dejó entrar. Revisa el usuario, la contraseña y el dominio del servidor.", nombre=d["red"])
        return idioma.t("«{nombre}» no te dejó entrar. Revisa el usuario (a veces lleva @ y el dominio) y la contraseña.", nombre=d["red"])
    if motivo in SIN_CLAVE:
        return idioma.t("La contraseña de «{nombre}» no es correcta. Revísala con el ojo e inténtalo otra vez.", nombre=d["red"])
    if motivo == NO_ESTA:
        return idioma.t("No encontré «{nombre}». Escríbela igual que en el módem (con sus mayúsculas) y acércate.", nombre=d["red"])
    if motivo in SIN_DIRECCION:
        return idioma.t("«{nombre}» aceptó la conexión, pero no dio una dirección. Reinicia el módem o prueba más tarde.", nombre=d["red"])
    return idioma.t("«{nombre}» no respondió. Inténtalo otra vez.", nombre=d["red"])


class _Red:
    """Lo que se le pide a NetworkManager."""

    def __init__(self) -> None:
        if os.environ.get("AUNORI_SIN_SISTEMA") == "1":          # las pruebas no tocan las redes de nadie
            raise RuntimeError("sin sistema")
        from gi.repository import Gio, GLib
        self.Gio, self.GLib = Gio, GLib
        self.bus = Gio.bus_get_sync(Gio.BusType.SYSTEM)

    def llamar(self, ruta: str, interfaz: str, metodo: str, args: Any = None, limite: int = 15_000) -> tuple:
        return self.bus.call_sync(NM, ruta, interfaz, metodo, args, None, self.Gio.DBusCallFlags.NONE, limite, None).unpack()

    def dato(self, ruta: str, interfaz: str, nombre: str) -> Any:
        return self.llamar(ruta, "org.freedesktop.DBus.Properties", "Get", self.GLib.Variant("(ss)", (interfaz, nombre)))[0]

    def aparato(self) -> str:
        """El primer Wi-Fi que NetworkManager puede usar."""
        for r in self.llamar(RUTA, NM, "GetDevices")[0]:
            if self.dato(r, APARATO, "DeviceType") == WIFI and self.dato(r, APARATO, "State") >= 20:
                return r
        raise RuntimeError(idioma.t("Este equipo no tiene Wi-Fi, o está apagado."))

    def guardadas(self, red: str) -> list[tuple[str, bool]]:
        """Las que ya hay de esa red, y si estaban como ocultas."""
        out = []
        for r in self.llamar(f"{RUTA}/Settings", AJUSTES, "ListConnections")[0]:
            try:
                suyo = self.llamar(r, GUARDADA, "GetSettings")[0].get("802-11-wireless", {})
                if bytes(suyo.get("ssid", b"")) == red.encode():
                    out.append((r, bool(suyo.get("hidden"))))
            except self.GLib.Error:                               # de otra cuenta
                continue
        return out

    def borrar(self, ruta: str) -> None:
        try:
            self.llamar(ruta, GUARDADA, "Delete")
        except self.GLib.Error:
            pass

    def unirse(self, d: dict[str, Any]) -> int:
        """Conecta y espera. 0: conectado; si no, el motivo de NetworkManager. Lo que no conectó no se guarda."""
        G, aparato, antes = self.GLib, self.aparato(), self.guardadas(d["red"])
        d = {**d, "oculta": d["oculta"] or any(o for _, o in antes)}      # con la contraseña nueva sigue siendo oculta
        lazo, final = G.MainLoop(), {"motivo": 1, "listo": False}

        def cambio_aparato(*a: Any) -> None:
            nuevo, _viejo, motivo = a[5].unpack()
            if nuevo == FALLO:
                final["motivo"] = motivo or 1
        avisos = [self.bus.signal_subscribe(NM, APARATO, "StateChanged", aparato, None, self.Gio.DBusSignalFlags.NONE, cambio_aparato)]
        datos = {s: {k: G.Variant(t, v) for k, (t, v) in c.items()} for s, c in ajustes(d).items()}
        ruta, activa, _ = self.llamar(RUTA, NM, "AddAndActivateConnection2", G.Variant("(a{sa{sv}}ooa{sv})", (datos, aparato, "/", {})))

        def mirar() -> bool:
            try:
                estado = self.dato(activa, ACTIVA, "State")
            except G.Error:                                       # ya no existe: falló
                estado = SOLTADA
            if estado in (ACTIVADA, SOLTADA):
                final["listo"] = estado == ACTIVADA
                lazo.quit()
                return False
            return True
        G.timeout_add(250, mirar)
        G.timeout_add(T_UNIRSE, lazo.quit)
        for x in (signal.SIGTERM, signal.SIGINT):                 # «Cancelar»: se suelta y no queda guardada
            G.unix_signal_add(G.PRIORITY_DEFAULT, x, lazo.quit)
        try:
            lazo.run()
        finally:
            for r in [r for r, _ in antes] if final["listo"] else [ruta]:         # la de antes, con la contraseña vieja, ya no hace falta
                self.borrar(r)
            for a in avisos:
                self.bus.signal_unsubscribe(a)
        return 0 if final["listo"] else final["motivo"]


def unir(d: dict[str, Any]) -> None:
    from gi.repository import GLib
    try:
        motivo = _Red().unirse(d)
    except GLib.Error as e:
        raise RuntimeError(idioma.t("No pude conectar a «{red}»: {error}", red=d["red"], error=re.sub(r"^GDBus\.Error:[\w.]+: ", "", e.message)[:200])) from None
    if motivo:
        raise RuntimeError(explica(d, motivo))


def unirse(args: list[str]) -> Resultado:
    if args:
        return Resultado(False, idioma.t("La red se escribe por la entrada estándar, no en la orden: su contraseña quedaría a la vista."))
    d = leer(sys.stdin.readline())
    unir(d)
    return Resultado(True, idioma.t("Conectado a «{nombre}».", nombre=d["red"]), {"red": d["red"]})
