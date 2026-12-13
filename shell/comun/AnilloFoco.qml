// SPDX-License-Identifier: GPL-3.0-or-later
// Foco de teclado (03 §8.1): anillo de 2 px de acento2 y halo de 4 px de acento a 0.20.
import QtQuick

Item {
    id: f
    property real radio: height / 2
    property bool mostrar: false
    anchors.fill: parent
    anchors.margins: -4
    opacity: mostrar ? 1 : 0
    scale: mostrar ? 1 : 0.98   // el foco llega con un asentamiento leve
    visible: opacity > 0
    Behavior on opacity { Mov { clave: "hover" } }
    Behavior on scale { Mov { clave: "hover"; curvaNombre: "entra" } }
    Rectangle {
        anchors.fill: parent
        radius: f.radio + 4
        color: "transparent"
        border.width: 4
        border.color: Tema.alfa(Tema.acento, 0.20)
    }
    Rectangle {
        anchors.fill: parent
        anchors.margins: 2
        radius: f.radio + 2
        color: "transparent"
        border.width: 2
        border.color: Tema.acento2
    }
}
