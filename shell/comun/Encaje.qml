// SPDX-License-Identifier: GPL-3.0-or-later
// Acomoda sus tarjetas sin huecos (encaje.js): en una fila de altos distintos, la siguiente sube a lo libre. El orden es
// el de «lugar» de cada una (lo que no lo dice, al final). Cada tarjeta anima sus propias x, y (Pieza.qml).
import QtQuick
import "encaje.js" as Calculo

Item {
    id: e
    property int hueco: 16
    readonly property var _suyos: {
        const l = []
        for (let i = 0; i < children.length; i++) if (children[i].visible && children[i].width > 0) l.push(children[i])
        const de = x => x.lugar === undefined ? 1e6 : x.lugar
        return l.sort((a, b) => de(a) - de(b))
    }
    readonly property var _hecho: Calculo.encajar(_suyos.map(x => ({ w: x.width, h: x.height })), width, hueco)
    implicitHeight: _hecho.alto
    height: implicitHeight
    function _poner() { _hecho.sitios.forEach((s, i) => { const x = _suyos[i]; if (x) { x.x = s.x; x.y = s.y } }) }
    on_HechoChanged: _poner()
    Component.onCompleted: _poner()
}
