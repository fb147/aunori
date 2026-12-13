// SPDX-License-Identifier: GPL-3.0-or-later
// Luz del puntero (03 §6.1): halo interior radial de 140 px en acento y filo encendido de
// 160 px recortado al borde de 1 px, en brillo_fin. Sigue al puntero en 150 ms; al pulsar
// crece 1.8× en 80 ms y vuelve en 220 ms. Sin puntero encima se apaga en 450 ms. Quien lo usa
// (Vidrio) le da la posición, si está encima y si está pulsado.
import QtQuick
import QtQuick.Shapes

Item {
    id: halo
    property real radio: 0
    property bool encendido: false
    property bool pulsado: false
    property point puntero: Qt.point(width / 2, height / 2)

    property real px: puntero.x
    property real py: puntero.y
    property real escala: 1
    onPulsadoChanged: { if (pulsado) { animPulso.stop(); escala = 1.8 } else animPulso.restart() }
    Behavior on px { SmoothedAnimation { duration: Tema.tiempo("halo_seguir"); velocity: -1 } }
    Behavior on py { SmoothedAnimation { duration: Tema.tiempo("halo_seguir"); velocity: -1 } }
    Behavior on escala { enabled: !animPulso.running; NumberAnimation { duration: Tema.tiempo("pulsar") } }
    NumberAnimation { id: animPulso; target: halo; property: "escala"; to: 1; duration: Tema.tiempo("halo_volver"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }

    opacity: 0
    Component.onCompleted: opacity = Qt.binding(() => halo.encendido ? 1 : 0)   // nace apagado y se enciende con su curva
    Behavior on opacity { NumberAnimation { duration: Tema.tiempo("halo_aparecer"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") } }
    visible: opacity > 0

    readonly property real rInterior: (Tema.datos.halo ? Tema.datos.halo.interior_px : 140) * escala
    readonly property real rFilo: Tema.datos.halo ? Tema.datos.halo.filo_px : 160

    Shape {
        anchors.fill: parent
        preferredRendererType: Shape.CurveRenderer
        // halo interior, recortado a la forma de la superficie
        ShapePath {
            strokeWidth: -1
            fillGradient: RadialGradient {
                centerX: halo.px; centerY: halo.py; focalX: halo.px; focalY: halo.py
                centerRadius: halo.rInterior; focalRadius: 0
                GradientStop { position: 0; color: Tema.alfa(Tema.acento, Tema.efectos.halo) }
                GradientStop { position: 1; color: Tema.alfa(Tema.acento, 0) }
            }
            PathRectangle { x: 0; y: 0; width: halo.width; height: halo.height; radius: halo.radio }
        }
        // filo encendido: anillo de 1 px (dos rectángulos, relleno par-impar)
        ShapePath {
            strokeWidth: -1
            fillRule: ShapePath.OddEvenFill
            fillGradient: RadialGradient {
                centerX: halo.px; centerY: halo.py; focalX: halo.px; focalY: halo.py
                centerRadius: halo.rFilo; focalRadius: 0
                GradientStop { position: 0; color: Tema.alfa(Tema.brilloFin, 0.75 * Tema.luz) }
                GradientStop { position: 1; color: Tema.alfa(Tema.brilloFin, 0) }
            }
            PathRectangle { x: 0; y: 0; width: halo.width; height: halo.height; radius: halo.radio }
            PathRectangle { x: 1; y: 1; width: halo.width - 2; height: halo.height - 2; radius: Math.max(0, halo.radio - 1) }
        }
    }
}
