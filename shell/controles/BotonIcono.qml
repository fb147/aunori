// SPDX-License-Identifier: GPL-3.0-or-later
// Botón redondo con solo su ícono (el pie de un panel, los controles de un widget): ícono en degradado sobre tinte.
import QtQuick
import qs.comun

Item {
    id: b
    property string icono
    property real lado: 34
    readonly property alias encima: zona.containsMouse
    signal pulsado()
    activeFocusOnTab: true
    Keys.onReturnPressed: { toque.tocar(); onda.lanzar(); b.pulsado() }
    Keys.onSpacePressed: { toque.tocar(); onda.lanzar(); b.pulsado() }
    AnilloFoco { mostrar: b.activeFocus }
    implicitWidth: lado; implicitHeight: lado
    Toque { id: toque; pulsado: zona.pressed; hundir: 0.94 }   // el toque de Aunori: se hunde y sube con un rebote medido (04 §1.8)
    Onda { id: onda; recortar: false; fuerza: 0.20 }
    Rectangle {
        anchors.fill: parent; radius: width / 2
        color: Tema.alfa(Tema.tinte, zona.pressed ? 0.20 : (zona.containsMouse ? 0.13 : 0.06))
        Behavior on color { MovColor { clave: "hover" } }
    }
    Icono { anchors.centerIn: parent; nombre: b.icono; lado: Math.round(b.lado / 2) }
    MouseArea { id: zona; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: { onda.lanzar(); b.pulsado() } }
}
