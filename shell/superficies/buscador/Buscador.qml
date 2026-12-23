// SPDX-License-Identifier: GPL-3.0-or-later
// La ventana de Todas las apps (CuerpoBuscador.qml): una capa sobre toda la pantalla, con su velo; un clic fuera la
// cierra. En Modo lite, si nada está a pantalla completa, cuelga de la barra (superficies/paneles/Colgadas.qml).
import QtQuick
import Quickshell
import Quickshell.Wayland
import qs.comun

PanelWindow {
    id: v
    required property var modelData
    screen: modelData
    readonly property bool turno: !Lite.cuelga(modelData.name)
    readonly property bool abierto: turno && !!Estado.buscador && Estado.buscador.pantalla === modelData.name
    visible: abierto || velo.opacity > 0.01
    // al cerrarse sigue visible mientras se desvanece: ya no toma el puntero
    mask: abierto ? null : sinPuntero
    Region { id: sinPuntero }
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.namespace: "aunori-buscador"
    WlrLayershell.keyboardFocus: abierto ? WlrKeyboardFocus.Exclusive : WlrKeyboardFocus.None
    exclusionMode: ExclusionMode.Ignore
    anchors { top: true; bottom: true; left: true; right: true }
    color: "transparent"

    Rectangle {
        id: velo
        anchors.fill: parent
        color: Tema.velo
        opacity: v.abierto ? 0.45 : 0
        Behavior on opacity { NumberAnimation { duration: Tema.tiempo("paneles"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") } }
        MouseArea { anchors.fill: parent; enabled: v.abierto; onClicked: Estado.buscador = null }
    }
    Loader {   // en Modo lite casi nunca hace falta: solo mientras se ve
        anchors.fill: parent; focus: true
        active: !Tema.modoLite || v.visible
        sourceComponent: Item { CuerpoBuscador { pantalla: v.modelData; turno: v.turno; Component.onCompleted: if (abierto) empezar() } }
    }
}
