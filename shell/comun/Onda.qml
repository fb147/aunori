// SPDX-License-Identifier: GPL-3.0-or-later
// Onda zen de Aunori: una sola onda circular lenta que nace desde el punto pulsado (o el centro),
// se expande con la curva «calma» y se desvanece sin prisa. Con «recortar: true» respeta la forma
// redondeada del control; con «recortar: false» flota libre alrededor de un botón circular.
import QtQuick
import Quickshell.Widgets

Item {
    id: o
    anchors.fill: parent
    property real radio: height / 2
    property bool recortar: true
    property color color: Tema.brilloFin
    property real fuerza: 0.24
    property real borde: 0.55
    property int duracion: Tema.tiempo("onda")
    property real desde: 0.16
    property real hasta: 1.35

    property real _cx: width / 2
    property real _cy: height / 2
    readonly property real _diam: Math.max(width, height, 28) * 1.45

    function lanzar(px, py) {
        if (!Tema.conEfectos || Tema.reducido) return
        _cx = px === undefined ? width / 2 : px
        _cy = py === undefined ? height / 2 : py
        anim.restart()
    }

    ClippingRectangle {
        visible: o.recortar && aroR.opacity > 0.01
        anchors.fill: parent
        radius: o.radio
        color: "transparent"
        Rectangle {
            id: aroR
            x: o._cx - width / 2; y: o._cy - height / 2
            width: o._diam; height: width; radius: width / 2
            color: Tema.alfa(o.color, o.fuerza * Tema.luz)
            border.width: 1.5; border.color: Tema.alfa(o.color, o.borde * Tema.luz)
            opacity: 0
        }
    }
    Rectangle {
        id: aroL
        visible: !o.recortar && opacity > 0.01
        x: o._cx - width / 2; y: o._cy - height / 2
        width: Math.max(o.width, o.height, 24); height: width; radius: width / 2
        color: Tema.alfa(o.color, o.fuerza * Tema.luz)
        border.width: 1.5; border.color: Tema.alfa(o.color, o.borde * Tema.luz)
        opacity: 0
    }
    ParallelAnimation {
        id: anim
        NumberAnimation { target: o.recortar ? aroR : aroL; property: "scale"; from: o.desde; to: o.hasta; duration: o.duracion; easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
        NumberAnimation { target: o.recortar ? aroR : aroL; property: "opacity"; from: 0.85; to: 0; duration: o.duracion; easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
    }
}
