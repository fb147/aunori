# SPDX-License-Identifier: GPL-3.0-or-later
"""Una app de mentira en la bandeja (StatusNotifierItem + com.canonical.dbusmenu), para probar sus menús sin
abrir ninguna de verdad. Escribe en la salida cada opción que se le pide."""

import os
import sys

from gi.repository import Gio, GLib

SNI = """<node><interface name="org.kde.StatusNotifierItem">
<property name="Category" type="s" access="read"/><property name="Id" type="s" access="read"/><property name="Title" type="s" access="read"/>
<property name="Status" type="s" access="read"/><property name="IconName" type="s" access="read"/><property name="Menu" type="o" access="read"/>
<property name="ItemIsMenu" type="b" access="read"/>
<method name="Activate"><arg type="i" direction="in"/><arg type="i" direction="in"/></method></interface></node>"""
MENU = """<node><interface name="com.canonical.dbusmenu">
<property name="Version" type="u" access="read"/><property name="Status" type="s" access="read"/><property name="TextDirection" type="s" access="read"/>
<method name="GetLayout"><arg type="i" direction="in"/><arg type="i" direction="in"/><arg type="as" direction="in"/><arg type="u" direction="out"/><arg type="(ia{sv}av)" direction="out"/></method>
<method name="GetGroupProperties"><arg type="ai" direction="in"/><arg type="as" direction="in"/><arg type="a(ia{sv})" direction="out"/></method>
<method name="Event"><arg type="i" direction="in"/><arg type="s" direction="in"/><arg type="v" direction="in"/><arg type="u" direction="in"/></method>
<method name="AboutToShow"><arg type="i" direction="in"/><arg type="b" direction="out"/></method>
<signal name="LayoutUpdated"><arg type="u"/><arg type="i"/></signal></interface></node>"""
V = GLib.Variant
SEP = {"type": V("s", "separator")}
ITEMS = {0: ({"children-display": V("s", "submenu")}, [1, 2, 3, 4, 5, 9]),
         1: ({"label": V("s", "_Abrir la app")}, []),
         2: (SEP, []),
         3: ({"label": V("s", "Silenciar"), "toggle-type": V("s", "checkmark"), "toggle-state": V("i", 1)}, []),
         4: ({"label": V("s", "Estado"), "children-display": V("s", "submenu")}, [6, 7]),
         5: ({"label": V("s", "Sin permiso"), "enabled": V("b", False)}, []),
         6: ({"label": V("s", "Disponible")}, []), 7: ({"label": V("s", "<b>Ausente</b>")}, []),
         9: ({"label": V("s", "Salir")}, [])}


def nodo(i, hondo):
    prop, hijos = ITEMS[i]
    return V("(ia{sv}av)", (i, prop, [nodo(h, hondo - 1) for h in hijos] if hondo else []))


def llamar(con, quien, ruta, iface, metodo, args, inv):
    a = args.unpack()
    if metodo == "GetLayout":
        n = nodo(a[0], a[1] if a[1] >= 0 else 9)
        inv.return_value(GLib.Variant.new_tuple(V("u", 1), n))
    elif metodo == "GetGroupProperties":
        inv.return_value(V("(a(ia{sv}))", ([(i, ITEMS[i][0]) for i in a[0] or ITEMS],)))
    elif metodo == "AboutToShow":
        inv.return_value(V("(b)", (False,)))
    elif metodo == "Event":
        if a[1] == "clicked":
            print("ELEGIDO", ITEMS[a[0]][0]["label"].unpack(), flush=True)
        inv.return_value(None)
    else:
        print("ACTIVADA", flush=True)
        inv.return_value(None)


def leer(con, quien, ruta, iface, prop):
    return {"Category": V("s", "ApplicationStatus"), "Id": V("s", "falsa"), "Title": V("s", "Falsa"), "Status": V("s", "normal" if "menu" in iface else "Active"),
            "IconName": V("s", "folder"), "Menu": V("o", "/Menu"), "ItemIsMenu": V("b", False), "Version": V("u", 3), "TextDirection": V("s", "ltr")}[prop]


bus = Gio.bus_get_sync(Gio.BusType.SESSION)
for ruta, xml in (("/StatusNotifierItem", SNI), ("/Menu", MENU)):
    bus.register_object(ruta, Gio.DBusNodeInfo.new_for_xml(xml).interfaces[0], llamar, leer, None)
nombre = f"org.kde.StatusNotifierItem-{os.getpid()}-1"
Gio.bus_own_name_on_connection(bus, nombre, Gio.BusNameOwnerFlags.NONE, None, None)


def registrar(*_):
    bus.call("org.kde.StatusNotifierWatcher", "/StatusNotifierWatcher", "org.kde.StatusNotifierWatcher", "RegisterStatusNotifierItem",
             V("(s)", (nombre,)), None, Gio.DBusCallFlags.NONE, 2000, None, None)


Gio.bus_watch_name_on_connection(bus, "org.kde.StatusNotifierWatcher", Gio.BusNameWatcherFlags.NONE, registrar, None)
GLib.timeout_add_seconds(90, lambda: sys.exit(0))
GLib.MainLoop().run()
