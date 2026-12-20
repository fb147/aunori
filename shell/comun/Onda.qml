// SPDX-License-Identifier: GPL-3.0-or-later
// Luz de un toque (04 §5.5): donde se pulsó (o en el centro) se enciende una luz radial suave
// que apenas se abre y se apaga sin prisa, como un reflejo en el vidrio. Nada de anillos que
// crecen fuera del control. Con «recortar: true» queda dentro de la forma redondeada del control;
// con «recortar: false» es un halo libre alrededor de un botón redondo.
import QtQuick
import QtQuick.Shapes

Item {
    id: o
    anchors.fill: parent
    property real radio: height / 2
    property bool recortar: true
    property color color: Tema.brilloFin
    property real fuerza: 0.24
    property int duracion: Tema.tiempo("onda")

    property real _cx: width / 2
    property real _cy: height / 2
    property real _t: 0          // 0 → 1: cuánto se abrió
    property real _luz: 0        // 0 → 1 → 0: cuánto brilla
    readonly property real _r: Math.max(width, height, 28) * (recortar ? 0.72 : 0.95) * (0.62 + 0.38 * _t)

    function lanzar(px, py) {
        if (!Tema.conEfectos || Tema.reducido) return
        _cx = px === undefined ? width / 2 : px
        _cy = py === undefined ? height / 2 : py
        anim.restart()
    }

    Shape {
        visible: o._luz > 0.01
        x: o.recortar ? 0 : o._cx - o._r; y: o.recortar ? 0 : o._cy - o._r
        width: o.recortar ? o.width : 2 * o._r; height: o.recortar ? o.height : 2 * o._r
        opacity: o._luz
        preferredRendererType: Shape.CurveRenderer
        ShapePath {
            strokeWidth: -1; strokeColor: "transparent"
            fillGradient: RadialGradient {
                readonly property real cx: o.recortar ? o._cx : o._r
                readonly property real cy: o.recortar ? o._cy : o._r
                centerX: cx; centerY: cy; focalX: cx; focalY: cy
                centerRadius: o._r; focalRadius: 0
                GradientStop { position: 0; color: Tema.alfa(o.color, Math.min(1, o.fuerza * 1.5) * Tema.luz) }
                GradientStop { position: 0.45; color: Tema.alfa(o.color, o.fuerza * 0.5 * Tema.luz) }
                GradientStop { position: 1; color: Tema.alfa(o.color, 0) }
            }
            PathRectangle {
                x: 0; y: 0
                width: o.recortar ? o.width : 2 * o._r; height: o.recortar ? o.height : 2 * o._r
                radius: o.recortar ? o.radio : o._r
            }
        }
    }
    ParallelAnimation {
        id: anim
        NumberAnimation { target: o; property: "_t"; from: 0; to: 1; duration: o.duracion; easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") }
        SequentialAnimation {
            NumberAnimation { target: o; property: "_luz"; from: 0; to: 1; duration: o.duracion * 0.18; easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
            NumberAnimation { target: o; property: "_luz"; to: 0; duration: o.duracion * 0.82; easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
        }
    }
}
