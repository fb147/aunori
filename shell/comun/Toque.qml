// SPDX-License-Identifier: GPL-3.0-or-later
// El toque de Aunori (04 §1.8), el mismo en todo el sistema: al pulsar, el objetivo se hunde a
// «hundir»; al soltar, sube a 1 + amplitud y se asienta, un solo rebote medido. La amplitud mueve el
// borde unos 1.2 px sea cual sea el tamaño (3 % en un botón redondo, 1.5 % en un mosaico).
// Uso:  Toque { objetivo: boton; pulsado: zona.pressed }   y   toque.tocar() para el teclado.
// «latir()» es el mismo rebote sin hundirse: lo que cambia solo (la pila al conectar el cargador).
import QtQuick

Item {
    id: t
    visible: false
    property Item objetivo: parent
    property bool pulsado: false
    property real hundir: 0.96
    property real amplitud: objetivo ? Math.min(0.03, 2.4 / Math.max(40, objetivo.width, objetivo.height)) : 0.02
    readonly property bool _vivo: !Tema.reducido && Tema.conEfectos

    onPulsadoChanged: {
        if (!objetivo) return
        if (pulsado) { sube.stop(); baja.restart() }
        else { baja.stop(); if (_vivo) sube.restart(); else vuelve.restart() }
    }
    function tocar() { if (!objetivo) return; baja.stop(); if (_vivo) { objetivo.scale = hundir; sube.restart() } }
    function latir(k) { if (!objetivo || !_vivo) return; baja.stop(); objetivo.scale = 1; late.k = k || 1; late.restart() }

    NumberAnimation { id: baja; target: t.objetivo; property: "scale"; to: t.hundir; duration: Tema.tiempo("pulsar")
                      easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
    NumberAnimation { id: vuelve; target: t.objetivo; property: "scale"; to: 1; duration: Tema.tiempo("pulsar")
                      easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
    SequentialAnimation {
        id: sube
        NumberAnimation { target: t.objetivo; property: "scale"; to: 1 + t.amplitud; duration: Tema.tiempo("rebote_sube")
                          easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") }
        NumberAnimation { target: t.objetivo; property: "scale"; to: 1; duration: Tema.tiempo("rebote_asienta")
                          easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
    }
    SequentialAnimation {
        id: late
        property real k: 1
        NumberAnimation { target: t.objetivo; property: "scale"; to: 1 + t.amplitud * 2 * late.k; duration: Tema.tiempo("rebote_sube") * 1.4
                          easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") }
        NumberAnimation { target: t.objetivo; property: "scale"; to: 1; duration: Tema.tiempo("rebote_asienta") * 1.3
                          easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
    }
}
