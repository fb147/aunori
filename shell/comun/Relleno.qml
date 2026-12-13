// SPDX-License-Identifier: GPL-3.0-or-later
// Rectángulo redondeado con degradado lineal a cualquier ángulo (como CSS: 0° hacia arriba,
// 90° hacia la derecha, 180° hacia abajo, 135° hacia abajo a la derecha) y borde opcional.
// Los ángulos rectos (0, 90, 180, 270) se dibujan con un Rectangle nativo: va entero en la gráfica,
// sin teselar curvas en la CPU, así que puede cambiar de tamaño en cada cuadro sin costo. Los
// ángulos oblicuos usan un Shape, que solo se crea si hace falta.
import QtQuick
import QtQuick.Shapes

Item {
    id: r
    property color desde
    property color hasta: desde
    property real angulo: 135
    property real radio: height / 2
    property color borde: "transparent"
    property real grosor: 0

    readonly property real _n: ((angulo % 360) + 360) % 360
    readonly property bool _recto: _n === 0 || _n === 90 || _n === 180 || _n === 270
    // en los rectos: ¿de izquierda a derecha / de arriba abajo, o al revés?
    readonly property bool _alReves: _n === 0 || _n === 270

    Rectangle {
        visible: r._recto
        anchors.fill: parent
        radius: Math.min(r.radio, width / 2, height / 2)
        border.width: r.grosor
        border.color: r.borde
        gradient: Gradient {
            orientation: (r._n === 90 || r._n === 270) ? Gradient.Horizontal : Gradient.Vertical
            GradientStop { position: 0; color: r._alReves ? r.hasta : r.desde }
            GradientStop { position: 1; color: r._alReves ? r.desde : r.hasta }
        }
    }

    Loader {
        active: !r._recto
        anchors.fill: parent
        sourceComponent: Shape {
            id: forma
            preferredRendererType: Shape.CurveRenderer
            readonly property real _a: r.angulo * Math.PI / 180
            readonly property real _dx: Math.sin(_a)
            readonly property real _dy: -Math.cos(_a)
            readonly property real _l: (Math.abs(forma.width * _dx) + Math.abs(forma.height * _dy)) / 2
            ShapePath {
                strokeColor: r.borde
                strokeWidth: r.grosor > 0 ? r.grosor : -1
                fillGradient: LinearGradient {
                    x1: forma.width / 2 - forma._dx * forma._l; y1: forma.height / 2 - forma._dy * forma._l
                    x2: forma.width / 2 + forma._dx * forma._l; y2: forma.height / 2 + forma._dy * forma._l
                    GradientStop { position: 0; color: r.desde }
                    GradientStop { position: 1; color: r.hasta }
                }
                PathRectangle {
                    x: r.grosor / 2; y: r.grosor / 2
                    width: forma.width - r.grosor; height: forma.height - r.grosor
                    radius: Math.max(0, Math.min(r.radio, forma.width / 2, forma.height / 2) - r.grosor / 2)
                }
            }
        }
    }
}
