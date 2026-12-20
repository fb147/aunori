// SPDX-License-Identifier: GPL-3.0-or-later
// Botón redondo del pie de un panel (lápiz, engrane): ícono en degradado sobre tinte.
import QtQuick
import qs.comun

Item {
    id: b
    property string icono
    signal pulsado()
    activeFocusOnTab: true
    Keys.onReturnPressed: { onda.lanzar(); b.pulsado() }
    Keys.onSpacePressed: { onda.lanzar(); b.pulsado() }
    AnilloFoco { mostrar: b.activeFocus }
    implicitWidth: 34; implicitHeight: 34
    scale: zona.pressed ? 0.90 : (zona.containsMouse ? 1.05 : 1)
    Behavior on scale { Mov { clave: zona.pressed ? "pulsar" : "hover" } }
    Onda { id: onda; recortar: false; desde: 0.7; hasta: 1.85 }
    Rectangle {
        anchors.fill: parent; radius: width / 2
        color: Tema.alfa(Tema.tinte, zona.pressed ? 0.20 : (zona.containsMouse ? 0.13 : 0.06))
        Behavior on color { MovColor { clave: "hover" } }
    }
    Icono { anchors.centerIn: parent; nombre: b.icono; lado: 17 }
    MouseArea { id: zona; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: { onda.lanzar(); b.pulsado() } }
}
