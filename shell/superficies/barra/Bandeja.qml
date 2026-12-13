// SPDX-License-Identifier: GPL-3.0-or-later
// Bandeja de apps (05 §2.3, StatusNotifierItem): clic activa, clic derecho abre su menú.
import QtQuick
import Quickshell
import Quickshell.Services.SystemTray
import Quickshell.Widgets
import qs.comun

Row {
    id: b
    property var ventana
    spacing: 2
    Repeater {
        model: SystemTray.items
        Item {
            id: elem
            required property SystemTrayItem modelData
            width: 28; height: 28
            scale: zona.pressed ? 0.92 : (zona.containsMouse ? 1.06 : 1)
            Behavior on scale { Mov { clave: zona.pressed ? "pulsar" : "hover" } }
            Rectangle { anchors.fill: parent; radius: 14; color: Tema.alfa(Tema.tinte, zona.containsMouse ? 0.12 : 0)
                        Behavior on color { MovColor { clave: "hover" } } }
            IconoImagen { anchors.centerIn: parent; implicitSize: 18; source: elem.modelData.icon }
            QsMenuAnchor {
                id: menu
                menu: elem.modelData.menu
                anchor.item: elem
                anchor.edges: Edges.Bottom
                anchor.gravity: Edges.Bottom
            }
            MouseArea {
                id: zona
                anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                acceptedButtons: Qt.LeftButton | Qt.RightButton | Qt.MiddleButton
                onClicked: ev => {
                    if (ev.button === Qt.RightButton || elem.modelData.onlyMenu) { if (elem.modelData.hasMenu) menu.open() }
                    else if (ev.button === Qt.MiddleButton) elem.modelData.secondaryActivate()
                    else elem.modelData.activate()
                }
            }
        }
    }
}
