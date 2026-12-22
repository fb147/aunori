// SPDX-License-Identifier: GPL-3.0-or-later
// Las pantallas como las diría una persona: «Laptop», «Acme A27V5». Sin datos del fabricante, el nombre de su
// salida («HDMI…»). Para avisos y píldoras: Hyprland y el motor siguen usando el de la salida.
pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Hyprland

Singleton {
    function interna(salida) { return /^(eDP|LVDS|DSI)/.test(salida || "") }
    function nombre(salida) {
        if (interna(salida)) return Idioma.t("Laptop")
        const s = Quickshell.screens.find(x => x.name === salida), m = Hyprland.monitors.values.find(x => x.name === salida)
        const modelo = s && !/^(0x)?[0-9a-f]*$/i.test(s.model || "") ? s.model : "", marca = ((m && m.description) || "").split(" ")[0]
        return modelo ? (marca && marca !== "Unknown" && modelo.indexOf(marca) < 0 ? marca + " " : "") + modelo : (salida || "")
    }
}
