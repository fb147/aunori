// SPDX-License-Identifier: GPL-3.0-or-later
// La ventana del menú de clic derecho (CuerpoMenu.qml): una capa propia sobre toda la pantalla, como los paneles; un clic
// fuera lo cierra. En Modo lite, si nada está a pantalla completa, cuelga de la barra (superficies/paneles/Colgadas.qml).
import QtQuick
import Quickshell
import Quickshell.Wayland
import qs.comun

PanelWindow {
    id: v
    required property var modelData
    screen: modelData
    visible: caja.vivo
    mask: caja.abierto ? null : sinPuntero
    Region { id: sinPuntero }
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.namespace: "aunori-menu"
    WlrLayershell.keyboardFocus: caja.abierto ? WlrKeyboardFocus.Exclusive : WlrKeyboardFocus.None
    exclusionMode: ExclusionMode.Ignore
    anchors { top: true; bottom: true; left: true; right: true }
    color: "transparent"

    MouseArea { anchors.fill: parent; enabled: caja.abierto; acceptedButtons: Qt.LeftButton | Qt.RightButton; onClicked: caja.cerrar() }
    CuerpoMenu { id: caja; pantalla: v.modelData; turno: !Lite.cuelga(v.modelData.name) }
}
