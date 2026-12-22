# SPDX-License-Identifier: GPL-3.0-or-later
"""Un reproductor de mentira (MPRIS) en el bus de sesión, para probar la isla con algo sonando sin que suene nada."""

import sys

from gi.repository import Gio, GLib

XML = """<node><interface name="org.mpris.MediaPlayer2"><property name="Identity" type="s" access="read"/><property name="CanQuit" type="b" access="read"/>
<property name="CanRaise" type="b" access="read"/><property name="HasTrackList" type="b" access="read"/><property name="DesktopEntry" type="s" access="read"/>
<property name="SupportedUriSchemes" type="as" access="read"/><property name="SupportedMimeTypes" type="as" access="read"/><method name="Raise"/><method name="Quit"/></interface>
<interface name="org.mpris.MediaPlayer2.Player"><property name="PlaybackStatus" type="s" access="read"/><property name="Metadata" type="a{sv}" access="read"/>
<property name="CanControl" type="b" access="read"/><property name="CanPlay" type="b" access="read"/><property name="CanPause" type="b" access="read"/>
<property name="CanGoNext" type="b" access="read"/><property name="CanGoPrevious" type="b" access="read"/><property name="CanSeek" type="b" access="read"/>
<property name="Rate" type="d" access="read"/><property name="MinimumRate" type="d" access="read"/><property name="MaximumRate" type="d" access="read"/>
<property name="Volume" type="d" access="read"/><property name="Position" type="x" access="read"/><method name="PlayPause"/><method name="Play"/><method name="Pause"/>
<method name="Next"/><method name="Previous"/><method name="Stop"/></interface></node>"""
V = GLib.Variant
TITULO = sys.argv[1] if len(sys.argv) > 1 else "Una canción de nombre larguísimo que no cabe"
DATOS = {"Identity": V("s", "Música falsa"), "CanQuit": V("b", False), "CanRaise": V("b", False), "HasTrackList": V("b", False), "DesktopEntry": V("s", ""),
         "SupportedUriSchemes": V("as", []), "SupportedMimeTypes": V("as", []), "PlaybackStatus": V("s", "Playing"),
         "Metadata": V("a{sv}", {"mpris:trackid": V("o", "/pista/1"), "xesam:title": V("s", TITULO), "xesam:artist": V("as", ["Nadie"]), "mpris:length": V("x", 200000000)}),
         "Rate": V("d", 1.0), "MinimumRate": V("d", 1.0), "MaximumRate": V("d", 1.0), "Volume": V("d", 1.0), "Position": V("x", 0)}


def listo(con, _nombre):
    for i in Gio.DBusNodeInfo.new_for_xml(XML).interfaces:
        con.register_object("/org/mpris/MediaPlayer2", i, lambda *a: a[-1].return_value(None), lambda c, q, r, f, p: DATOS.get(p, V("b", True)), None)


Gio.bus_own_name(Gio.BusType.SESSION, "org.mpris.MediaPlayer2.falsa", 0, listo, None, None)
GLib.MainLoop().run()
