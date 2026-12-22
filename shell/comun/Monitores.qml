// SPDX-License-Identifier: GPL-3.0-or-later
// Las pantallas como las diría una persona: «Laptop», «Acme A27V5». Sin datos del fabricante, el nombre de su
// salida («HDMI…»). Para avisos y píldoras: Hyprland y el motor siguen usando el de la salida.
pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Hyprland

Singleton {
    id: ms
    readonly property var _vistas: ({})      // salida → su nombre: de una recién desconectada también hay que hablar
    function interna(salida) { return /^(eDP|LVDS|DSI)/.test(salida || "") }
    // «la de aquí»: la de la laptop o, en una PC de escritorio, la principal. Contra ella se entienden los modos y los lados
    readonly property string base: Estado.escritorios.base || ""
    readonly property bool conLaptop: base === "" || interna(base)
    readonly property var modos: [
        { m: "interna", t: conLaptop ? Idioma.t("Solo laptop") : Idioma.t("Solo la principal"), d: Idioma.t("Las demás se apagan.") },
        { m: "duplicar", t: Idioma.t("Duplicar"), d: Idioma.t("Lo mismo en todas: para presentar.") },
        { m: "extender", t: Idioma.t("Extender"), d: Idioma.t("Más espacio: cada una con sus ventanas.") },
        { m: "externa", t: conLaptop ? Idioma.t("Solo externa") : Idioma.t("Solo la otra"), d: conLaptop ? Idioma.t("La de la laptop se apaga.") : Idioma.t("La principal se apaga.") }]
    function nombre(salida) {
        if (interna(salida)) return Idioma.t("Laptop")
        const n = _leer(salida)
        if (n) _vistas[salida] = n
        const x = n || _vistas[salida] || salida || ""
        return Quickshell.screens.some(s => s.name !== salida && _leer(s.name) === x) ? x + " (" + salida + ")" : x      // dos iguales
    }
    function _apuntar() { Quickshell.screens.forEach(s => nombre(s.name)) }
    Component.onCompleted: _apuntar()
    Connections { target: Quickshell; function onScreensChanged() { Qt.callLater(ms._apuntar) } }
    function _leer(salida) {
        const s = Quickshell.screens.find(x => x.name === salida), m = Hyprland.monitors.values.find(x => x.name === salida)
        const modelo = s && !/^(0x)?[0-9a-f]*$/i.test(s.model || "") ? s.model : "", marca = ((m && m.description) || "").split(" ")[0]
        // un modelo de varias palabras ya trae su marca («DELL U2720Q»); un código solo («A27V5») la necesita
        return modelo && modelo.indexOf(" ") < 0 && marca && marca !== "Unknown" ? marca + " " + modelo : modelo
    }
}
