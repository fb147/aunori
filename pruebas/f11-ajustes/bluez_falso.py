# SPDX-License-Identifier: GPL-3.0-or-later
"""Un BlueZ de mentira en un bus propio (DBUS_SYSTEM_BUS_ADDRESS): aparatos que se portan bien y mal, para
probar la vinculación sin tocar el Bluetooth del equipo. Con «org.aunori.Prueba» se simula lo que hacen otros."""
from __future__ import annotations

import sys

from gi.repository import Gio, GLib

V = GLib.Variant
AD = "/org/bluez/hci0"
XML = """<node>
<interface name="org.freedesktop.DBus.ObjectManager"><method name="GetManagedObjects"><arg type="a{oa{sa{sv}}}" direction="out"/></method>
 <signal name="InterfacesAdded"><arg type="o"/><arg type="a{sa{sv}}"/></signal><signal name="InterfacesRemoved"><arg type="o"/><arg type="as"/></signal></interface>
<interface name="org.bluez.AgentManager1"><method name="RegisterAgent"><arg type="o" direction="in"/><arg type="s" direction="in"/></method>
 <method name="UnregisterAgent"><arg type="o" direction="in"/></method><method name="RequestDefaultAgent"><arg type="o" direction="in"/></method></interface>
<interface name="org.aunori.Prueba"><method name="Entra"><arg type="s" direction="in"/><arg type="s" direction="in"/><arg type="s" direction="out"/></method>
 <method name="Dice"><arg type="s" direction="out"/></method></interface>
<interface name="org.bluez.Adapter1"><method name="StartDiscovery"/><method name="StopDiscovery"/><method name="SetDiscoveryFilter"><arg type="a{sv}" direction="in"/></method>
 <method name="RemoveDevice"><arg type="o" direction="in"/></method>
 <property name="Address" type="s" access="read"/><property name="Name" type="s" access="read"/><property name="Alias" type="s" access="readwrite"/>
 <property name="Powered" type="b" access="readwrite"/><property name="Discoverable" type="b" access="readwrite"/><property name="DiscoverableTimeout" type="u" access="readwrite"/>
 <property name="Pairable" type="b" access="readwrite"/><property name="PairableTimeout" type="u" access="readwrite"/><property name="Discovering" type="b" access="read"/></interface>
<interface name="org.bluez.Device1"><method name="Connect"/><method name="Disconnect"/><method name="Pair"/><method name="CancelPairing"/>
 <property name="Address" type="s" access="read"/><property name="Name" type="s" access="read"/><property name="Alias" type="s" access="readwrite"/>
 <property name="Icon" type="s" access="read"/><property name="Class" type="u" access="read"/><property name="Paired" type="b" access="read"/><property name="Bonded" type="b" access="read"/>
 <property name="Trusted" type="b" access="readwrite"/><property name="Blocked" type="b" access="readwrite"/><property name="Connected" type="b" access="read"/>
 <property name="WakeAllowed" type="b" access="readwrite"/><property name="RSSI" type="n" access="read"/><property name="Adapter" type="o" access="read"/></interface>
<interface name="org.bluez.Battery1"><property name="Percentage" type="y" access="read"/></interface>
</node>"""
IF = {i.name: i for i in Gio.DBusNodeInfo.new_for_xml(XML).interfaces}
TIPO = {p.name: p.signature for i in IF.values() for p in i.properties}

# nombre, ícono, clase, señal, cómo se porta al vincular y al conectar, y si ya se conocía
APARATOS = [
    ("Sonora Aire Uno", "audio-headset", 0x240404, -41, "bien", "bien", ""),
    ("Teléfono de Ana", "phone", 0x5A020C, -58, "confirmar", "org.bluez.Error.Failed: br-connection-profile-unavailable", ""),
    ("Teclado K380", "input-keyboard", 0x2540, -49, "teclear", "bien", ""),
    ("Audífonos viejos", "audio-headphones", 0x240418, -63, "pin", "bien", ""),
    ("Bocina de la sala", "audio-card", 0x240414, -80, "org.bluez.Error.ConnectionAttemptFailed: Page Timeout", "", ""),
    ("Reloj Pulso", "", 0x704, -70, "org.bluez.Error.AuthenticationRejected: Authentication Rejected", "", ""),
    ("Bocina lenta", "audio-card", 0x240414, -75, "lento", "bien", ""),
    ("Mando Azul", "input-gaming", 0x2508, None, "", "org.bluez.Error.Failed: br-connection-key-missing", "vinculado"),
    ("Ratón MX", "input-mouse", 0x2580, None, "", "bien", "conectado"),
    ("Audífonos del cuarto", "audio-headphones", 0x240418, None, "", "org.bluez.Error.Failed: br-connection-page-timeout", "vinculado"),
    ("", "", 0, -90, "bien", "bien", ""),
]


class Bluez:
    def __init__(self) -> None:
        self.bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
        self.o: dict[str, dict[str, dict]] = {AD: {"org.bluez.Adapter1": {
            "Address": "00:11:22:33:44:55", "Name": "equipo", "Alias": "equipo", "Powered": True, "Discoverable": False, "DiscoverableTimeout": 180,
            "Pairable": False, "PairableTimeout": 0, "Discovering": "--buscando" in sys.argv}}}
        self.porta, self.agentes, self.principal, self.pares, self.dice, self.reg = {}, {}, None, {}, [], {}
        for r, i in (("/", "org.freedesktop.DBus.ObjectManager"), ("/org/bluez", "org.bluez.AgentManager1"), ("/org/bluez", "org.aunori.Prueba"), (AD, "org.bluez.Adapter1")):
            self.bus.register_object(r, IF[i], self.llamada, self.lee, self.pone)
        for n, (nombre, icono, clase, senal, vin, con, antes) in enumerate(APARATOS):
            mac = f"AA:BB:CC:00:00:{n + 1:02X}"
            d = {"Address": mac, "Name": nombre, "Alias": nombre or mac.replace(":", "-"), "Icon": icono, "Class": clase, "Paired": bool(antes), "Bonded": bool(antes),
                 "Trusted": bool(antes), "Blocked": False, "Connected": antes == "conectado", "WakeAllowed": False, "Adapter": AD}
            if not nombre:
                del d["Name"]
            if not icono:
                del d["Icon"]
            if senal is not None:
                d["RSSI"] = senal
            ruta = f"{AD}/dev_{mac.replace(':', '_')}"
            self.o[ruta] = {"org.bluez.Device1": d, **({"org.bluez.Battery1": {"Percentage": 80}} if antes == "conectado" else {})}
            self.porta[ruta] = (vin, con)
            self.reg[ruta] = [self.bus.register_object(ruta, IF[i], self.llamada, self.lee, self.pone) for i in self.o[ruta]]

    def var(self, interfaz: str) -> dict:
        return {k: V(TIPO[k], v) for k, v in interfaz.items()}

    def cambia(self, ruta: str, interfaz: str, **v) -> None:
        o = self.o.get(ruta, {}).get(interfaz)
        if o is None:
            return
        o.update(v)
        self.bus.emit_signal(None, ruta, "org.freedesktop.DBus.Properties", "PropertiesChanged", V("(sa{sv}as)", (interfaz, self.var(v), [])))

    def lee(self, _b, _q, ruta, interfaz, prop):
        v = self.o[ruta][interfaz].get(prop)
        return V(TIPO[prop], v) if v is not None else None

    def pone(self, _b, _q, ruta, interfaz, prop, valor):
        self.dice.append(f"{prop}={valor.unpack()}")
        self.cambia(ruta, interfaz, **{prop: valor.unpack()})
        return True

    def llamada(self, _b, quien, ruta, interfaz, metodo, args, inv) -> None:
        bien = lambda x=None: inv.return_value(x)  # noqa: E731
        mal = lambda e: inv.return_dbus_error(*e.split(": ", 1))  # noqa: E731
        dev = "org.bluez.Device1"
        self.dice.append(metodo)
        if metodo == "GetManagedObjects":
            bien(V("(a{oa{sa{sv}}})", ({r: {i: self.var(p) for i, p in x.items()} for r, x in self.o.items()},)))
        elif metodo == "RegisterAgent":
            self.agentes[quien] = args.unpack()[0]
            self.cambia(AD, "org.bluez.Adapter1", Pairable=True)       # como el de verdad (AlwaysPairable = false)
            bien()
        elif metodo == "RequestDefaultAgent":
            self.principal = quien
            bien()
        elif metodo == "UnregisterAgent":
            self.agentes.pop(quien, None)
            self.cambia(AD, "org.bluez.Adapter1", Pairable=False)
            bien()
        elif metodo in ("StartDiscovery", "StopDiscovery"):
            self.cambia(AD, "org.bluez.Adapter1", Discovering=metodo == "StartDiscovery")
            bien()
        elif metodo == "RemoveDevice":
            r = args.unpack()[0]
            for n in self.reg.pop(r, []):
                self.bus.unregister_object(n)
            ifs = list(self.o.pop(r, {}))
            self.bus.emit_signal(None, "/", "org.freedesktop.DBus.ObjectManager", "InterfacesRemoved", V("(oas)", (r, ifs)))
            bien()
        elif metodo == "Dice":
            bien(V("(s)", ("\n".join(self.dice),)))
        elif metodo == "Entra":
            self.entra(*args.unpack(), inv)
        elif metodo == "Disconnect":
            self.cambia(ruta, dev, Connected=False)
            bien()
        elif metodo == "Connect":
            como = self.porta[ruta][1]
            GLib.timeout_add(250, lambda: (mal(como) if como != "bien" else (self.cambia(ruta, dev, Connected=True), bien()), False)[1])
        elif metodo == "Pair":
            self.vincula(quien, ruta, inv)
        elif metodo == "CancelPairing":
            p = self.pares.pop(ruta, None)
            if p:
                p.return_dbus_error("org.bluez.Error.AuthenticationCanceled", "Authentication Canceled")
            bien()
        else:
            bien()

    def agente(self, quien, metodo, args, luego) -> None:
        def fin(bus, r):
            try:
                luego(bus.call_finish(r), "")
            except GLib.Error as ex:
                luego(None, ex.message)
        a = quien if quien in self.agentes else self.principal
        if a not in self.agentes:
            luego(None, "sin agente")
            return
        self.bus.call(a, self.agentes[a], "org.bluez.Agent1", metodo, args, None, Gio.DBusCallFlags.NONE, 60000, None, fin)

    def vincula(self, quien, ruta, inv) -> None:
        como = self.porta[ruta][0]
        self.pares[ruta] = inv

        def fin(error: str = "") -> bool:
            p = self.pares.pop(ruta, None)
            if p is None:
                return False
            if error:
                p.return_dbus_error(*error.split(": ", 1))
            else:
                self.cambia(ruta, "org.bluez.Device1", Paired=True, Bonded=True)
                p.return_value(None)
            return False
        no = "org.bluez.Error.AuthenticationFailed: Authentication Failed"
        if como == "bien":
            GLib.timeout_add(300, fin)
        elif como == "confirmar":
            self.agente(quien, "RequestConfirmation", V("(ou)", (ruta, 7305)), lambda _v, e: fin(no if e else ""))
        elif como == "pin":
            self.agente(quien, "RequestPinCode", V("(o)", (ruta,)), lambda v, e: fin("" if v and v.unpack()[0] == "0000" else no))
        elif como == "teclear":
            def tecla(n: int) -> bool:
                if ruta not in self.pares:
                    return False
                self.agente(quien, "DisplayPasskey", V("(ouq)", (ruta, 654321, n)), lambda *_: None)
                GLib.timeout_add(450 if "--despacio" in sys.argv else 80, (lambda: tecla(n + 1)) if n < 6 else fin)
                return False
            tecla(0)
        elif como != "lento":
            GLib.timeout_add(300, fin, como)

    def entra(self, mac, que, inv) -> None:
        """Otro aparato empieza: «permiso», «confirmar» o «servicio». Devuelve qué contestó el agente."""
        ruta = f"{AD}/dev_{mac.replace(':', '_')}"
        met, args = {"permiso": ("RequestAuthorization", V("(o)", (ruta,))), "confirmar": ("RequestConfirmation", V("(ou)", (ruta, 111222))),
                     "servicio": ("AuthorizeService", V("(os)", (ruta, "0000110b-0000-1000-8000-00805f9b34fb")))}[que]

        def luego(_v, e):
            if not e and que != "servicio":
                self.cambia(ruta, "org.bluez.Device1", Paired=True, Bonded=True)
            inv.return_value(V("(s)", (e or "sí",)))
        self.agente(None, met, args, luego)


if __name__ == "__main__":
    b = Bluez()
    Gio.bus_own_name_on_connection(b.bus, "org.bluez", Gio.BusNameOwnerFlags.NONE, lambda *_: print("listo", flush=True), None)
    GLib.MainLoop().run()
