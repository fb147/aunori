// SPDX-License-Identifier: GPL-3.0-or-later
// La rueda del ratón en todo lo que se desplaza (03 §8.10): una muesca avanza siempre lo mismo, gire como gire. Qt cancela
// lo que falta de un paso al llegar el siguiente, y con una rueda de alta precisión (ocho pasos por muesca) casi no se movía.
// Se pone dentro del Flickable, la lista o la cuadrícula: «Rueda {}». El touchpad sigue con lo suyo. En el tope, o si todo
// cabe, la rueda es de lo que haya detrás.
import QtQuick
import QtQuick.Window
import qs.comun

MouseArea {
    id: r
    property Flickable hoja: _cual(parent)
    function _cual(it) { while (it && !(it instanceof Flickable)) it = it.parent; return it }
    Component.onCompleted: if (parent === hoja) parent = hoja.contentItem      // una lista no mete ahí a sus hijos
    property bool horizontal: false                    // la rueda recorre de lado
    property real paso: 100                            // px por muesca: como la terminal
    readonly property alias activa: sigue.running
    signal empieza()                                   // para detener otra animación del mismo desplazamiento

    readonly property bool _dentro: !!hoja && parent === hoja.contentItem
    x: !hoja ? 0 : _dentro ? hoja.contentX : hoja.x
    y: !hoja ? 0 : _dentro ? hoja.contentY : hoja.y
    z: _dentro ? -1 : 0                                // debajo de todo: primero lo que use la rueda (un deslizador)
    width: hoja ? hoja.width : 0; height: hoja ? hoja.height : 0
    acceptedButtons: Qt.NoButton

    property real _meta: 0
    property real _puse: 0
    function _lugar() { return horizontal ? hoja.contentX : hoja.contentY }
    function _poner(v) {                               // en un punto exacto de la pantalla: el texto no queda borroso
        const e = Screen.devicePixelRatio || 1, p = Math.round(v * e) / e
        if (horizontal) hoja.contentX = p; else hoja.contentY = p
        _puse = _lugar()
    }
    function _cabe(v) {
        const de = horizontal ? hoja.originX : hoja.originY
        const hasta = de + (horizontal ? hoja.contentWidth - hoja.width : hoja.contentHeight - hoja.height)
        return Math.max(de, Math.min(Math.max(de, hasta), v))
    }
    onWheel: ev => {
        const dedos = ev.pixelDelta.x !== 0 || ev.pixelDelta.y !== 0
        const giro = horizontal ? ev.angleDelta.y || ev.angleDelta.x : ev.angleDelta.y
        if (!hoja || !hoja.interactive || giro === 0 || (dedos && !horizontal)) { sigue.stop(); ev.accepted = false; return }
        const mia = Math.abs(_lugar() - _puse) < 0.01 && (sigue.running || Math.abs(_meta - _puse) < 1)   // sin sumar los redondeos
        const de = mia ? _meta : _lugar()
        const meta = _cabe(de - (dedos ? giro : giro / 120 * Math.min(paso, 0.6 * (horizontal ? hoja.width : hoja.height))))
        if (Math.abs(meta - de) < 0.01) { ev.accepted = sigue.running; return }
        if (!sigue.running) { hoja.cancelFlick(); empieza(); _puse = _lugar() }
        _meta = meta
        if (dedos || Tema.reducido || Tema.tiempo("hover") === 0) { sigue.stop(); _poner(meta) } else sigue.start()
    }
    FrameAnimation {                                   // persigue la meta: cada paso la mueve y ninguno se pierde
        id: sigue
        onTriggered: {
            if (!r.hoja || Math.abs(r._lugar() - r._puse) > 1) { stop(); return }      // otro lo movió: manda ese
            const meta = r._cabe(r._meta), falta = meta - r._lugar()
            if (Math.abs(falta) < 1) { r._poner(meta); stop(); return }
            const v = falta * (1 - Math.exp(-Math.min(0.05, frameTime) / 0.035))
            r._poner(r._lugar() + (Math.abs(v) < 1 ? Math.sign(falta) : v))
        }
    }
}
