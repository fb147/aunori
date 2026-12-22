// SPDX-License-Identifier: GPL-3.0-or-later
// Lo que Hyprland y el motor le piden a la interfaz (02 §2, canal 3): llega como un evento propio de Hyprland,
// «aunori ["destino","función",…]», por el socket que ya se escucha: en 0.1 ms, en orden y sin lanzar nada. Antes cada
// mensaje era un proceso «qs ipc call» de 50 ms y dos seguidos podían llegar al revés. Los destinos son los de siempre
// (cada Canal), que también responden a «qs -c aunori ipc call» desde la terminal, los atajos propios y las pruebas.
pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Hyprland

Singleton {
    id: o
    property var destinos: ({})
    function anotar(canal) { destinos[canal.target] = canal }
    function borrar(canal) { if (destinos[canal.target] === canal) delete destinos[canal.target] }
    function cumplir(texto) {
        let m = null
        try { m = JSON.parse(texto) } catch (e) { }
        const canal = Array.isArray(m) ? destinos[m[0]] : null
        if (!canal || typeof canal[m[1]] !== "function") { console.warn("Orden que nadie conoce: " + String(texto).slice(0, 80)); return }
        canal[m[1]].apply(canal, m.slice(2))
    }
    // Cerrar la vista de grupos, Alt + Tab o la lateral por otro lado (un clic, otro panel) suelta también su modo del
    // teclado en Hyprland. Si fue Hyprland quien lo pidió, ya lo soltó: repetirlo tarde cerraría el siguiente
    property bool _suyo: false
    function deHyprland(f) { _suyo = true; f(); _suyo = false }
    function _soltar(modo) { if (!_suyo) Estado.hypr("AUNORI.atajos.soltar_modo('aunori-" + modo + "')") }
    Connections {
        target: Estado
        function onVistaChanged() { if (Estado.vista === "") o._soltar("vista") }
        function onVentanasChanged() { if (Estado.ventanas === "") o._soltar("ventanas") }
        function onLateralChanged() { if (Estado.lateral === "") o._soltar("lateral") }
    }
    // «Aquí estoy»: mientras este proceso viva, Hyprland manda sus mensajes directos; si no, por «qs ipc call» o el respaldo
    function presentarse() { Estado.hypr("if AUNORI and AUNORI.base and AUNORI.base.interfaz_lista then AUNORI.base.interfaz_lista(" + Quickshell.processId + ") end") }
    Component.onCompleted: presentarse()
    Connections {
        target: Hyprland
        function onRawEvent(ev) {
            if (ev.name === "custom" && ev.data.startsWith("aunori ")) o.cumplir(ev.data.slice(7))
            else if (ev.name === "submap") Estado.modoTeclado = ev.data
            else if (ev.name === "configreloaded") o.presentarse()
        }
    }
}
