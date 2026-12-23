// SPDX-License-Identifier: GPL-3.0-or-later
// La ventana de los paneles de la barra (CuerpoPanel.qml): una capa sobre toda la pantalla; un clic fuera los cierra. En
// Modo lite, si nada está a pantalla completa, cuelgan de la barra (Colgadas.qml).
import QtQuick
import Quickshell
import Quickshell.Wayland
import qs.comun

PanelWindow {
    id: v
    required property var modelData
    screen: modelData
    visible: caja.vivo
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.namespace: "aunori-paneles"
    // abierto con clic o teclado: el panel recibe el teclado (Esc o un clic fuera lo cierran); al pasar el
    // puntero, no se lo quita a la ventana de abajo
    WlrLayershell.keyboardFocus: caja.abierto ? (Estado.porHover ? WlrKeyboardFocus.OnDemand : WlrKeyboardFocus.Exclusive) : WlrKeyboardFocus.None
    exclusionMode: ExclusionMode.Ignore
    anchors { top: true; bottom: true; left: true; right: true }
    color: "transparent"
    // abierto al pasar el puntero: solo el panel recibe el puntero, para que la barra de debajo siga
    // sabiendo que está encima (si no, se cerraba y se volvía a abrir en bucle)
    Region { id: soloPanel; item: caja }
    // al cerrarse (se desvanece) ya no toma el puntero: el primer clic llega a lo de abajo
    mask: !caja.abierto ? sinPuntero : Estado.porHover ? soloPanel : null
    Region { id: sinPuntero }

    MouseArea { anchors.fill: parent; enabled: caja.abierto; onClicked: caja.cerrar() }
    CuerpoPanel { id: caja; pantalla: v.modelData; turno: !Lite.cuelga(v.modelData.name) }
}
