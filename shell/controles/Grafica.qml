// SPDX-License-Identifier: GPL-3.0-or-later
// Gráfica de un dato en el tiempo (03 §8.6): una línea de luz (acento2 → acento) sobre un área que se
// desvanece hacia abajo, con el último punto encendido. Los valores van de 0 a 1, el más nuevo al final;
// se dibuja a lo ancho con «puntos» huecos, así un dato nuevo entra por la derecha. Sin animación propia:
// cambia solo cuando llega un dato.
import QtQuick
import QtQuick.Shapes
import qs.comun

Item {
    id: g
    property var valores: []
    property int puntos: 40
    property color desde: Tema.acento2
    property color hasta: Tema.acento
    implicitWidth: 240; implicitHeight: 64

    readonly property real _paso: width / Math.max(1, puntos - 1)
    readonly property var _xy: {
        const v = valores.slice(-puntos), n = v.length, l = []
        for (let k = 0; k < n; k++)
            l.push(Qt.point(width - (n - 1 - k) * _paso, 2 + (height - 4) * (1 - Math.max(0, Math.min(1, v[k])))))
        return l
    }

    Repeater {   // líneas guía, muy tenues: 50 % y 100 %
        model: 2
        Rectangle { y: index * (g.height - 1) / 2; width: g.width; height: 1; color: Tema.alfa(Tema.textoFuerte, 0.06) }
    }
    Shape {
        anchors.fill: parent
        visible: g._xy.length > 1
        preferredRendererType: Shape.CurveRenderer
        ShapePath {   // el área
            strokeWidth: -1; strokeColor: "transparent"
            fillGradient: LinearGradient {
                x1: 0; y1: 0; x2: 0; y2: g.height
                GradientStop { position: 0; color: Tema.alfa(g.hasta, 0.32) }
                GradientStop { position: 1; color: Tema.alfa(g.hasta, 0) }
            }
            PathPolyline { path: g._xy.length > 1 ? [Qt.point(g._xy[0].x, g.height)].concat(g._xy, [Qt.point(g.width, g.height)]) : [] }
        }
        ShapePath {   // la línea de luz
            strokeWidth: 2; fillColor: "transparent"
            capStyle: ShapePath.RoundCap; joinStyle: ShapePath.RoundJoin
            strokeGradient: LinearGradient {
                x1: 0; y1: 0; x2: g.width; y2: 0
                GradientStop { position: 0; color: Tema.alfa(g.desde, 0.55) }
                GradientStop { position: 1; color: g.hasta }
            }
            PathPolyline { path: g._xy }
        }
    }
    Rectangle {   // el último dato, encendido
        visible: g._xy.length > 0
        readonly property var p: g._xy.length ? g._xy[g._xy.length - 1] : Qt.point(0, 0)
        x: p.x - width / 2; y: p.y - height / 2
        width: 7; height: 7; radius: 3.5
        color: Tema.brilloFin
        border.width: 2; border.color: Tema.alfa(g.hasta, 0.6)
    }
}
