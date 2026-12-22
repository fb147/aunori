# SPDX-License-Identifier: GPL-3.0-or-later
"""El agente Bluetooth (05 §4): vincula, conecta y pregunta lo que haga falta.

BlueZ no vincula nada sin un «agente» que conteste. Este corre mientras el shell vive y el Bluetooth está
encendido; el shell le escribe órdenes y él contesta, una línea JSON cada vez:

  entra  {"orden": "vincular" | "conectar" | "desconectar" | "olvidar" | "cancelar", "id": "AA:BB:…"}
         {"orden": "responder", "pide": 3, "valor": true | false | "1234"}
         {"orden": "visible", "valor": true | false}
  sale   {"que": "listo"}
         {"que": "tipos", "tipos": {"AA:BB:…": "audifonos"}}      qué es cada uno
         {"que": "fase", "id": …, "fase": "vincular" | "conectar" | "desconectar" | ""}
         {"que": "pide", "pide": 3, "id": …, "nombre": …, "icono": …, "clase": …, "codigo": …, "escritas": 0, "propio": true}
         {"que": "ya", "pide": 3}                       lo que se pedía ya no hace falta
         {"que": "hecho" | "fallo", "id": …, "nombre": …, "orden": …, "motivo": …, "texto": …}
         {"que": "cerca", "senal": {"AA:BB:…": -54}}    lo que se ve ahora

Clases de lo que pide: «confirmar» (el mismo número en los dos), «mostrar» (escríbelo en el otro), «pin» y
«clave» (escríbelo aquí), «permiso» (otro aparato quiere vincularse) y «servicio» (uno conocido quiere entrar).
Nada se acepta solo si no lo empezó quien usa el equipo. «De confianza» se marca al terminar bien, nunca antes.
"""

from __future__ import annotations

import json
import re
import sys
from collections.abc import Callable
from typing import Any

from . import idioma

BLUEZ, AGENTE, RUTA = "org.bluez", "org.bluez.Agent1", "/org/aunori/agente"
APARATO, ADAPTADOR = "org.bluez.Device1", "org.bluez.Adapter1"
T_VINCULAR, T_CONECTAR, T_CORTO = 120_000, 45_000, 12_000

# Lo que dice BlueZ (error.h y device.c) → motivo. Lo que no está aquí sale como «otro», con su texto en el diario
MOTIVOS = (
    ("no-responde", r"ConnectionAttemptFailed|page-timeout|connection-timeout|AuthenticationTimeout|connection-create-socket|host is down"),
    ("olvidado", r"key-missing"),
    ("rechazo", r"AuthenticationRejected|AuthenticationFailed|connection-refused|Rejected|NotPermitted|NotAuthorized"),
    ("cancelado", r"AuthenticationCanceled|connection-canceled|by-local|Canceled"),
    ("ocupado", r"connection-busy|InProgress|concurrent-connection-limit|by-remote|In Progress"),
    ("sin-servicio", r"profile-unavailable|NotAvailable|sdp-search|gatt-browsing|not-supported|NotSupported"),
    ("apagado", r"not-powered|NotReady|Not Powered|Blocked"),
    ("ya-no-esta", r"DoesNotExist|UnknownObject|UnknownMethod"),
)


def motivo(error: str) -> str:
    return next((m for m, r in MOTIVOS if re.search(r, error, re.I)), "otro")


def explica(orden: str, m: str) -> str:
    """El fallo en palabras: qué pasó y qué hacer. Sin el nombre: lo pone quien lo muestra."""
    if m == "olvidado" or (orden == "conectar" and m == "rechazo"):
        return idioma.t("Ya no reconoce este equipo: olvídalo y vuelve a vincularlo.")
    if m == "no-responde" and orden != "vincular":
        return idioma.t("No responde: enciéndelo y acércalo.")
    return {"apagado": idioma.t("El Bluetooth de este equipo está apagado."),
            "cancelado": idioma.t("Cancelado."),
            "no-responde": idioma.t("No responde: ponlo en modo de vincular y acércalo."),
            "codigo": idioma.t("El código no coincidió. Inténtalo otra vez."),
            "rechazo": idioma.t("No aceptó: ponlo en modo de vincular. Si está conectado a otro equipo, desconéctalo de ahí."),
            "ocupado": idioma.t("Está ocupado. Espera un momento e inténtalo otra vez."),
            "sin-servicio": idioma.t("No ofrece nada que este equipo pueda usar."),
            "ya-no-esta": idioma.t("Dejó de verse. Acércalo y busca de nuevo.")}.get(m) or idioma.t("No se pudo. Apágalo, enciéndelo e inténtalo otra vez.")


def tipo(clase: int, icono: str = "", apariencia: int = 0) -> str:
    """Qué es un aparato, para su ícono y para nombrarlo («mis audífonos»). Primero por su clase: las bocinas también
    dicen «audio-headset». Luego por lo que anuncian los de bajo consumo, y al final por el ícono de BlueZ."""
    mayor, menor = (clase >> 8) & 0x1f, (clase >> 2) & 0x3f
    if mayor == 4:
        return {1: "audifonos", 2: "audifonos", 6: "audifonos", 4: "microfono", 5: "bocina", 7: "bocina", 8: "bocina", 10: "bocina",
                9: "monitor", 14: "monitor", 15: "monitor", 12: "camara", 13: "camara"}.get(menor, "bocina")
    if mayor == 5:
        return {1: "control", 2: "control"}.get(menor & 0xf) or {1: "teclado", 3: "teclado", 2: "raton"}.get(menor >> 4, "")
    if mayor == 6:
        return "impresora" if menor & 0x20 else "camara" if menor & 0x08 else "monitor" if menor & 0x04 else ""
    por_mayor = {1: "computadora", 2: "telefono", 7: "reloj"}.get(mayor)
    if por_mayor:
        return por_mayor
    por_uso = {1: "telefono", 2: "computadora", 3: "reloj", 5: "monitor", 33: "bocina", 37: "audifonos"}.get(apariencia >> 6) \
        or ({1: "teclado", 2: "raton", 3: "control", 4: "control"}.get(apariencia & 0x3f) if apariencia >> 6 == 15 else None)
    return por_uso or next((t for pista, t in (("headset", "audifonos"), ("headphone", "audifonos"), ("audio", "bocina"), ("keyboard", "teclado"), ("mouse", "raton"),
                                               ("gaming", "control"), ("phone", "telefono"), ("camera", "camara"), ("printer", "impresora"), ("computer", "computadora"),
                                               ("display", "monitor")) if pista in icono), "")


XML = """<node><interface name="org.bluez.Agent1">
<method name="Release"/><method name="Cancel"/>
<method name="RequestPinCode"><arg type="o" direction="in"/><arg type="s" direction="out"/></method>
<method name="DisplayPinCode"><arg type="o" direction="in"/><arg type="s" direction="in"/></method>
<method name="RequestPasskey"><arg type="o" direction="in"/><arg type="u" direction="out"/></method>
<method name="DisplayPasskey"><arg type="o" direction="in"/><arg type="u" direction="in"/><arg type="q" direction="in"/></method>
<method name="RequestConfirmation"><arg type="o" direction="in"/><arg type="u" direction="in"/></method>
<method name="RequestAuthorization"><arg type="o" direction="in"/></method>
<method name="AuthorizeService"><arg type="o" direction="in"/><arg type="s" direction="in"/></method>
</interface></node>"""


class Agente:
    """Un agente registrado en BlueZ. «dice» recibe cada cosa que pasa (un diccionario de los de arriba)."""

    def __init__(self, dice: Callable[[dict[str, Any]], None], principal: bool = True) -> None:
        from gi.repository import Gio, GLib
        self.Gio, self.GLib, self.dice, self.principal = Gio, GLib, dice, principal
        self.bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
        self.objetos: dict[str, dict[str, dict[str, Any]]] = {}
        self.haciendo: dict[str, dict[str, Any]] = {}      # id → {orden, cancelar, codigo_mal}
        self.pedido: dict[str, Any] | None = None          # lo que se está preguntando, con su respuesta pendiente
        self.numero = 0
        self.visible = False
        self._senal_pendiente = 0
        self._tipos: dict[str, str] = {}
        self._puerta: dict[str, bool] = {}
        nodo = Gio.DBusNodeInfo.new_for_xml(XML)
        self.bus.register_object(RUTA, nodo.interfaces[0], self._llamada, None, None)
        for miembro, f in (("InterfacesAdded", self._aparece), ("InterfacesRemoved", self._se_va), ("PropertiesChanged", self._cambia)):
            self.bus.signal_subscribe(BLUEZ, None, miembro, None, None, Gio.DBusSignalFlags.NONE, f)
        Gio.bus_watch_name_on_connection(self.bus, BLUEZ, Gio.BusNameWatcherFlags.NONE, self._llega_bluez, self._cae_bluez)

    # ── BlueZ ──
    def _pide(self, ruta: str, interfaz: str, metodo: str, args: Any = None, *, espera: int = T_CORTO,
              luego: Callable[[Any, str], None] | None = None) -> None:
        def fin(bus: Any, r: Any) -> None:
            try:
                valor, error = bus.call_finish(r), ""
            except self.GLib.Error as ex:
                valor, error = None, ex.message
            if luego:
                luego(valor, error)
        self.bus.call(BLUEZ, ruta, interfaz, metodo, args, None, self.Gio.DBusCallFlags.NONE, espera, None, fin)

    def _pone(self, ruta: str, interfaz: str, propiedad: str, valor: Any) -> None:
        self._pide(ruta, "org.freedesktop.DBus.Properties", "Set", self.GLib.Variant("(ssv)", (interfaz, propiedad, valor)))

    def _llega_bluez(self, *_: Any) -> None:
        def registrado(_v: Any, error: str) -> None:
            if error and "AlreadyExists" not in error:
                print(f"bluetooth: {error}", file=sys.stderr, flush=True)
                return
            if self.principal:
                self._pide("/org/bluez", "org.bluez.AgentManager1", "RequestDefaultAgent", self.GLib.Variant("(o)", (RUTA,)),
                           luego=lambda *_: (self._vinculable(), self.dice({"que": "listo"}), self._avisa_senal(),
                                             self.GLib.timeout_add(700, lambda: (self._vinculable(), False)[1])))   # BlueZ abre la puerta al registrarlo
            else:
                self.dice({"que": "listo"})

        def con_objetos(v: Any, error: str) -> None:
            self.objetos = v.unpack()[0] if v else {}
            self._pide("/org/bluez", "org.bluez.AgentManager1", "RegisterAgent", self.GLib.Variant("(os)", (RUTA, "KeyboardDisplay")), luego=registrado)
        self._pide("/", "org.freedesktop.DBus.ObjectManager", "GetManagedObjects", luego=con_objetos)

    def _cae_bluez(self, *_: Any) -> None:
        self.objetos = {}
        self._retira()
        for i in list(self.haciendo):
            self._termina(i, "apagado")

    def _aparece(self, _b: Any, _s: str, _r: str, _i: str, _m: str, p: Any) -> None:
        ruta, interfaces = p.unpack()
        self.objetos.setdefault(ruta, {}).update(interfaces)
        if ADAPTADOR in interfaces:
            self._puerta.pop(ruta, None)
            self._vinculable()
        self._avisa_senal()

    def _se_va(self, _b: Any, _s: str, _r: str, _i: str, _m: str, p: Any) -> None:
        ruta, interfaces = p.unpack()
        o = self.objetos.get(ruta, {})
        for i in interfaces:
            o.pop(i, None)
        if not o:
            self.objetos.pop(ruta, None)
        self._avisa_senal()

    def _cambia(self, _b: Any, _s: str, ruta: str, _i: str, _m: str, p: Any) -> None:
        interfaz, valores, fuera = p.unpack()
        o = self.objetos.setdefault(ruta, {}).setdefault(interfaz, {})
        o.update(valores)
        for k in fuera:
            o.pop(k, None)
        if "RSSI" in valores or "RSSI" in fuera:
            self._avisa_senal()
        if interfaz == ADAPTADOR and valores.get("Powered"):
            self._puerta.pop(ruta, None)
            self._vinculable()
        if interfaz == ADAPTADOR and "Discoverable" in valores and not valores["Discoverable"] and self.visible:
            self.visible = False                           # se acabó su tiempo a la vista de otros
            self._vinculable()

    def _avisa_senal(self) -> None:
        if self._senal_pendiente or not self.principal:
            return

        def ya() -> bool:
            self._senal_pendiente = 0
            tipos = {d["Address"]: tipo(d.get("Class", 0), d.get("Icon", ""), d.get("Appearance", 0)) for o in self.objetos.values()
                     if "Address" in (d := o.get(APARATO, {}))}
            if tipos != self._tipos:
                self._tipos = tipos
                self.dice({"que": "tipos", "tipos": {k: v for k, v in tipos.items() if v}})
            self.dice({"que": "cerca", "senal": {o[APARATO]["Address"]: o[APARATO]["RSSI"] for o in self.objetos.values()
                                                 if APARATO in o and "RSSI" in o[APARATO] and "Address" in o[APARATO]}})
            return False
        self._senal_pendiente = self.GLib.timeout_add(700, ya)

    def ruta(self, mac: str) -> str:
        return next((r for r, o in self.objetos.items() if o.get(APARATO, {}).get("Address") == mac), "")

    def aparato(self, ruta: str) -> dict[str, Any]:
        d = self.objetos.get(ruta, {}).get(APARATO, {})
        mac = d.get("Address") or ruta.rsplit("dev_", 1)[-1].replace("_", ":")
        return {"id": mac, "nombre": d.get("Alias") or d.get("Name") or mac, "icono": d.get("Icon") or ""}

    def _vinculable(self) -> None:
        """Con un agente registrado, BlueZ deja que cualquiera cerca pida vincularse. Solo se permite mientras se
        vincula algo o mientras el equipo está a la vista de otros."""
        si = self.visible or any(h["orden"] == "vincular" for h in self.haciendo.values())
        for r, o in self.objetos.items():                  # lo último pedido también cuenta: BlueZ tarda en decir que ya cambió
            if ADAPTADOR in o and o[ADAPTADOR].get("Powered") and (bool(o[ADAPTADOR].get("Pairable")) != si or self._puerta.get(r) != si):
                self._puerta[r] = si
                self._pone(r, ADAPTADOR, "Pairable", self.GLib.Variant("b", si))

    # ── órdenes ──
    def orden(self, o: dict[str, Any]) -> None:
        que, mac = str(o.get("orden") or ""), str(o.get("id") or "").upper()
        if que == "responder":
            self._responde(o.get("pide"), o.get("valor"))
        elif que == "visible":
            self._ver(bool(o.get("valor")))
        elif que == "cancelar":
            self._cancela(mac)
        elif que in ("vincular", "conectar", "desconectar", "olvidar"):
            ruta = self.ruta(mac)
            if not ruta:
                self.dice({"que": "fallo", "id": mac, "orden": que, "nombre": o.get("nombre") or mac, "motivo": "ya-no-esta", "texto": explica(que, "ya-no-esta")})
            elif mac not in self.haciendo:
                getattr(self, "_" + que)(mac, ruta)

    def _empieza(self, mac: str, que: str) -> None:
        self.haciendo[mac] = {"orden": que, "nombre": self.aparato(self.ruta(mac))["nombre"], "cancelar": False, "codigo_mal": False}
        self.dice({"que": "fase", "id": mac, "fase": que})
        self._vinculable()

    def _termina(self, mac: str, m: str = "", detalle: str = "") -> None:
        h = self.haciendo.pop(mac, None)
        if h is None:
            return
        if self.pedido and self.pedido["id"] == mac:
            self._retira()
        self._vinculable()
        self.dice({"que": "fase", "id": mac, "fase": ""})
        if not m:
            self.dice({"que": "hecho", "id": mac, "nombre": h["nombre"], "orden": h["orden"]})
            return
        if h["cancelar"]:
            m = "cancelado"
        elif h["codigo_mal"] and m in ("rechazo", "cancelado", "otro"):
            m = "codigo"
        if m == "otro":
            print(f"bluetooth: {h['orden']}: {detalle}", file=sys.stderr, flush=True)
        self.dice({"que": "fallo", "id": mac, "nombre": h["nombre"], "orden": h["orden"], "motivo": m, "texto": explica(h["orden"], m)})

    def _vincular(self, mac: str, ruta: str) -> None:
        self._empieza(mac, "vincular")
        ad = self.objetos[ruta][APARATO].get("Adapter", ruta.rsplit("/", 1)[0])
        if self.objetos.get(ad, {}).get(ADAPTADOR, {}).get("Discovering"):
            self._pide(ad, ADAPTADOR, "StopDiscovery")     # si la búsqueda es de otro, BlueZ la detiene él mismo

        def vinculado(_v: Any, error: str) -> None:
            if error and "AlreadyExists" not in error:
                self._termina(mac, motivo(error), error)
                return
            h = self.haciendo.get(mac)
            if h is None or h["cancelar"]:
                self._termina(mac, "cancelado")
                return
            self._pone(ruta, APARATO, "Trusted", self.GLib.Variant("b", True))
            h["orden"] = "conectar"
            h["vinculado"] = True
            self.dice({"que": "fase", "id": mac, "fase": "conectar"})
            self._conecta(mac, ruta, 2)
        self._pide(ruta, APARATO, "Pair", espera=T_VINCULAR, luego=vinculado)

    def _conectar(self, mac: str, ruta: str) -> None:
        self._empieza(mac, "conectar")
        self._conecta(mac, ruta, 1)

    def _conecta(self, mac: str, ruta: str, intentos: int) -> None:
        def conectado(_v: Any, error: str) -> None:
            h = self.haciendo.get(mac)
            if h is None:
                return
            m = motivo(error) if error and not re.search(r"AlreadyConnected|already-connected", error) else ""
            if m == "ocupado" and intentos > 1 and not h["cancelar"]:      # recién vinculado todavía se está presentando
                self.GLib.timeout_add(1200, lambda: (self._conecta(mac, ruta, intentos - 1), False)[1])
                return
            if h.get("vinculado") and m in ("", "sin-servicio", "ocupado"):    # vinculado sí quedó (un teléfono, un reloj):
                h["orden"], m = "vincular", ""                                 # no todos se quedan conectados
            self._termina(mac, m, error)
        self._pide(ruta, APARATO, "Connect", espera=T_CONECTAR, luego=conectado)

    def _desconectar(self, mac: str, ruta: str) -> None:
        self._empieza(mac, "desconectar")
        self._pide(ruta, APARATO, "Disconnect", luego=lambda _v, e: self._termina(mac, motivo(e) if e and "NotConnected" not in e else "", e))

    def _olvidar(self, mac: str, ruta: str) -> None:
        self._empieza(mac, "olvidar")
        self._pide(ruta.rsplit("/", 1)[0], ADAPTADOR, "RemoveDevice", self.GLib.Variant("(o)", (ruta,)),
                   luego=lambda _v, e: self._termina(mac, motivo(e) if e and "DoesNotExist" not in e else "", e))

    def _cancela(self, mac: str) -> None:
        h, ruta = self.haciendo.get(mac), self.ruta(mac)
        if self.pedido and self.pedido["id"] == mac:
            self._responde(self.pedido["pide"], False)
        if h and ruta:
            h["cancelar"] = True
            self._pide(ruta, APARATO, "CancelPairing" if h["orden"] == "vincular" else "Disconnect")

    def _ver(self, si: bool) -> None:
        self.visible = si
        for r, o in self.objetos.items():
            if ADAPTADOR in o and o[ADAPTADOR].get("Powered"):
                if si:
                    self._pone(r, ADAPTADOR, "DiscoverableTimeout", self.GLib.Variant("u", 180))
                self._pone(r, ADAPTADOR, "Discoverable", self.GLib.Variant("b", si))
        self._vinculable()

    # ── lo que BlueZ pregunta ──
    def _llamada(self, _b: Any, quien: str, _r: str, _i: str, metodo: str, args: Any, inv: Any) -> None:
        a = args.unpack()
        if metodo in ("Release", "Cancel"):
            self._retira()
            inv.return_value(None)
            return
        mac = self.aparato(a[0])["id"]
        propio = self.haciendo.get(mac, {}).get("orden") == "vincular"
        if metodo == "DisplayPasskey":
            p = self.pedido
            if p and p["clase"] == "mostrar" and p["id"] == mac:
                p["escritas"] = a[2]
                self._dice_pedido()
            else:
                self._pregunta(a[0], "mostrar", propio, codigo=f"{a[1]:06d}")
            inv.return_value(None)
        elif metodo == "DisplayPinCode":
            self._pregunta(a[0], "mostrar", propio, codigo=a[1])
            inv.return_value(None)
        elif metodo == "RequestConfirmation":
            self._pregunta(a[0], "confirmar", propio, codigo=f"{a[1]:06d}", inv=inv)
        elif metodo == "RequestAuthorization":
            if propio:                                     # lo empezó quien usa el equipo: no se pregunta dos veces
                inv.return_value(None)
            else:
                self._pregunta(a[0], "permiso", propio, inv=inv)
        elif metodo == "AuthorizeService":
            if propio or mac in self.haciendo:
                inv.return_value(None)
            else:
                self._pregunta(a[0], "servicio", propio, inv=inv)
        else:
            self._pregunta(a[0], "pin" if metodo == "RequestPinCode" else "clave", propio, inv=inv)

    def _pregunta(self, ruta: str, clase: str, propio: bool, codigo: str = "", inv: Any = None) -> None:
        self._retira()
        self.numero += 1
        self.pedido = {"pide": self.numero, **self.aparato(ruta), "ruta": ruta, "clase": clase, "codigo": codigo, "escritas": 0, "propio": propio, "inv": inv}
        self._dice_pedido()

    def _dice_pedido(self) -> None:
        p = self.pedido or {}
        self.dice({"que": "pide", **{k: p[k] for k in ("pide", "id", "nombre", "icono", "clase", "codigo", "escritas", "propio")}})

    def _retira(self) -> None:
        p, self.pedido = self.pedido, None
        if p is None:
            return
        if p["inv"] is not None:
            p["inv"].return_dbus_error("org.bluez.Error.Canceled", "Canceled")
        self.dice({"que": "ya", "pide": p["pide"]})

    def _responde(self, numero: Any, valor: Any) -> None:
        p = self.pedido
        if p is None or p["pide"] != numero:
            return
        self.pedido = None
        inv, clase, h = p["inv"], p["clase"], self.haciendo.get(p["id"])
        if inv is None:                                    # solo se mostraba: «no» es cancelar
            if valor is False and h:
                h["cancelar"] = True
                self._pide(p["ruta"], APARATO, "CancelPairing")
        elif valor is False or valor is None or (clase in ("pin", "clave") and not str(valor).strip()):
            if h:
                h["codigo_mal" if clase == "confirmar" else "cancelar"] = True
            inv.return_dbus_error("org.bluez.Error.Rejected", "Rejected")
        elif clase == "pin":
            if h:
                h["codigo_mal"] = True                     # si falla después de esto, fue por el código
            inv.return_value(self.GLib.Variant("(s)", (str(valor).strip()[:16],)))
        elif clase == "clave":
            solo = re.sub(r"\D", "", str(valor))
            if h:
                h["codigo_mal"] = True
            inv.return_value(self.GLib.Variant("(u)", (min(999_999, int(solo or 0)),)))
        else:
            inv.return_value(None)
            if clase in ("permiso", "confirmar", "servicio") and not p["propio"]:      # se aceptó: la próxima entra sin preguntar
                self._confia_al_vincular(p["ruta"])
        self.dice({"que": "ya", "pide": p["pide"]})

    def _confia_al_vincular(self, ruta: str, vueltas: int = 20) -> None:
        """El otro empezó la vinculación: se marca de confianza en cuanto BlueZ la da por hecha."""
        d = self.objetos.get(ruta, {}).get(APARATO, {})
        if d.get("Paired"):
            if not d.get("Trusted"):
                self._pone(ruta, APARATO, "Trusted", self.GLib.Variant("b", True))
                self.dice({"que": "hecho", "id": d.get("Address", ""), "nombre": self.aparato(ruta)["nombre"], "orden": "vincular"})
        elif vueltas > 0:
            self.GLib.timeout_add(500, lambda: (self._confia_al_vincular(ruta, vueltas - 1), False)[1])

    def soltar(self) -> None:
        self._retira()
        if self.visible:
            self._ver(False)
        self._pide("/org/bluez", "org.bluez.AgentManager1", "UnregisterAgent", self.GLib.Variant("(o)", (RUTA,)))
        self.bus.flush_sync(None)


# ── El proceso del shell ─────────────────────────────────────────────────────────────────

def servicio() -> int:
    try:
        from gi.repository import GLib
    except (ImportError, ValueError):
        print(json.dumps({"que": "falta", "texto": idioma.t("Falta «python-gobject»: instálalo con «sudo pacman -S python-gobject».")}, ensure_ascii=False), flush=True)
        return 3
    lazo = GLib.MainLoop()

    def dice(x: dict[str, Any]) -> None:
        try:
            print(json.dumps(x, ensure_ascii=False), flush=True)
        except (BrokenPipeError, OSError):
            lazo.quit()
    try:
        ag = Agente(dice)
    except GLib.Error as ex:
        print(f"bluetooth: {ex.message}", file=sys.stderr, flush=True)
        return 1
    canal = GLib.IOChannel.unix_new(sys.stdin.fileno())
    canal.set_encoding(None)
    canal.set_flags(canal.get_flags() | GLib.IOFlags.NONBLOCK)
    resto = bytearray()

    def llega(c: Any, cond: Any) -> bool:
        if cond & GLib.IOCondition.IN:
            import os
            try:
                pedazo = os.read(sys.stdin.fileno(), 65536)
            except BlockingIOError:
                return True
            if not pedazo:
                lazo.quit()
                return False
            resto.extend(pedazo)
            while (i := resto.find(b"\n")) >= 0:
                linea = bytes(resto[:i])
                del resto[:i + 1]
                try:
                    ag.orden(json.loads(linea))
                except (ValueError, AttributeError, KeyError, TypeError) as ex:
                    print(f"bluetooth: {ex}", file=sys.stderr, flush=True)
            return True
        lazo.quit()                                        # el shell se fue
        return False
    GLib.io_add_watch(canal, GLib.PRIORITY_DEFAULT, GLib.IOCondition.IN | GLib.IOCondition.HUP | GLib.IOCondition.ERR, llega)
    import signal
    for s in (signal.SIGTERM, signal.SIGINT):
        GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, s, lambda: (lazo.quit(), False)[1])
    lazo.run()
    ag.soltar()
    return 0
