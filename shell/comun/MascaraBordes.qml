// SPDX-License-Identifier: GPL-3.0-or-later
// La máscara de una hoja que se desplaza: si hay más arriba o más abajo, ese borde se desvanece
// (en vez de cortar un widget a la mitad contra el muelle). Se usa así, en el Flickable:
//   layer.enabled: mascara.activa
//   layer.effect: MultiEffect { maskEnabled: true; maskSource: mascara; maskSpreadAtMin: 1 }
// y MascaraBordes { id: mascara; hoja: <el Flickable>; anchors.fill: <el Flickable> } a su lado.
import QtQuick

Item {
    id: m
    property Flickable hoja
    property real arribaPx: 28
    property real abajoPx: 72
    readonly property bool arriba: !!hoja && hoja.contentY > 2
    readonly property bool abajo: !!hoja && hoja.contentY + hoja.height < hoja.contentHeight - 2
    readonly property bool activa: arriba || abajo
    visible: false
    layer.enabled: activa
    readonly property real _a: height > 0 ? Math.min(0.4, arribaPx / height) : 0
    readonly property real _b: height > 0 ? Math.min(0.4, abajoPx / height) : 0
    Rectangle {
        anchors.fill: parent
        gradient: Gradient {
            GradientStop { position: 0; color: m.arriba ? Tema.alfa(Tema.blanco, 0) : Tema.blanco }
            GradientStop { position: m._a; color: Tema.blanco }
            GradientStop { position: 1 - m._b; color: Tema.blanco }
            GradientStop { position: 1; color: m.abajo ? Tema.alfa(Tema.blanco, 0) : Tema.blanco }
        }
    }
}
