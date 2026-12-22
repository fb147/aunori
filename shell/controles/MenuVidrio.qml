// SPDX-License-Identifier: GPL-3.0-or-later
// Menú contextual de vidrio (04 §5.1, familia «menú»). Solo pide: el menú se dibuja en su propia
// capa (superficies/menu), que sí recibe el puntero. «opciones»: [{ texto, icono (o imagen, el de una
// app), peligro, apagado, sub, hacer }] y "-" separa. «lado»: arriba · abajo · derecha, hacia dónde abre.
import QtQuick
import Quickshell
import qs.comun

QtObject {
    id: m
    property string lado: "arriba"
    property real anchoCerca: -1      // si lo que lo abre cambia de ancho (la barra lateral desplegada), uno fijo
    property real corrimientoY: 0     // capas ancladas arriba y abajo: Hyprland las pone bajo la zona de la barra
    readonly property bool visible: !!Estado.menu && Estado.menu.duenio === m

    // dónde está en la pantalla la ventana de capa que lo contiene (por sus anclas y márgenes)
    function _origen(w, pantalla) {
        const a = w.anchors || {}, g = w.margins || {}
        const x = a.left ? (g.left || 0) : a.right ? pantalla.width - w.width - (g.right || 0) : (pantalla.width - w.width) / 2
        const y = a.top ? (g.top || 0) : a.bottom ? pantalla.height - w.height - (g.bottom || 0) : (pantalla.height - w.height) / 2
        return { x: x, y: y }
    }
    function abrir(item, ops) {
        const w = item.QsWindow.window
        const pantalla = w.screen
        const o = _origen(w, pantalla)
        const p = item.mapToItem(null, 0, 0)
        Estado.menu = { duenio: m, pantalla: pantalla.name, lado: lado, opciones: ops,
                        x: o.x + p.x, y: o.y + p.y + corrimientoY, w: anchoCerca >= 0 ? anchoCerca : item.width, h: item.height }
    }
    function cerrar() { if (visible) Estado.menu = null }
}
