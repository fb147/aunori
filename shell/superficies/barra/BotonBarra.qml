// SPDX-License-Identifier: GPL-3.0-or-later
// Botón redondo de la barra: ícono en degradado sobre un círculo de tinte que se enciende con el puntero.
import QtQuick
import qs.comun

Item {
    id: b
    property string icono
    signal pulsado()
    activeFocusOnTab: true
    Keys.onReturnPressed: { toque.tocar(); onda.lanzar(); b.pulsado() }
    Keys.onSpacePressed: { toque.tocar(); onda.lanzar(); b.pulsado() }
    AnilloFoco { mostrar: b.activeFocus }
    implicitWidth: 30; implicitHeight: 30
    Toque { id: toque; pulsado: zona.pressed; hundir: 0.94 }   // el toque de Aunori: se hunde y sube con un rebote medido (04 §1.8)
    Onda { id: onda; recortar: false; fuerza: 0.20 }
    Rectangle {
        anchors.fill: parent; radius: width / 2
        color: Tema.alfa(Tema.tinte, zona.pressed ? 0.20 : (zona.containsMouse ? 0.12 : 0))
        Behavior on color { MovColor { clave: "hover" } }
    }
    Icono { anchors.centerIn: parent; nombre: b.icono; lado: 18 }
    MouseArea { id: zona; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: { onda.lanzar(); b.pulsado() } }
}
