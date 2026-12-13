// SPDX-License-Identifier: GPL-3.0-or-later
// Una marca para el recorrido (09 §6.2): dice dónde está su padre en la pantalla. «ox» y «oy» son
// el origen de su ventana en la pantalla (las capas no lo saben: lo pone quien la usa).
import QtQuick
import Quickshell

Item {
    id: m
    property string clave
    property Item objetivo: parent
    property real ox: 0
    property real oy: 0
    property string pantalla: ""
    function medir() {
        const w = QsWindow.window
        if (!w || !objetivo || !objetivo.visible || !w.visible) return null
        const r = w.itemRect(objetivo)
        if (r.width < 2 || r.height < 2 || r.x + r.width <= 0 || r.y + r.height <= 0) return null
        return { x: r.x + ox, y: r.y + oy, w: r.width, h: r.height }
    }
    Component.onCompleted: Estado.marcas = Estado.marcas.concat([m])
    Component.onDestruction: Estado.marcas = Estado.marcas.filter(x => x !== m)
}
