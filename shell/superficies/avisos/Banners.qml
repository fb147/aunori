// SPDX-License-Identifier: GPL-3.0-or-later
// Banners de avisos (05 §5): arriba a la derecha, bajo la barra, 360 px, hasta 3 apilados. Se van
// solos a los 5 s (los críticos se quedan); con el puntero sobre cualquiera, el reloj de todos se
// detiene. Arrastrar a la derecha descarta; hacia arriba lo guarda en el centro sin descartarlo.
// Solo en la pantalla con el foco.
import QtQuick
import Quickshell
import Quickshell.Wayland
import qs.comun

PanelWindow {
    id: v
    required property var modelData
    screen: modelData
    readonly property bool aqui: Estado.pantallaFoco === modelData.name || Quickshell.screens.length === 1
    visible: aqui && (Avisos.banners.length > 0 || chispas.children.length > 0)
    mask: Avisos.banners.length > 0 ? soloPila : sinPuntero      // alrededor no estorba: ahí está el final de la barra
    Region { id: soloPila; item: pila }
    Region { id: sinPuntero }
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.namespace: "aunori-banners"
    exclusionMode: ExclusionMode.Ignore
    anchors { top: true; right: true }
    // sitio alrededor para la sombra amplia (03 §5.1): sin él, se cortaba contra el borde de la ventana
    margins { top: 58 - pila.y; right: 0 }
    implicitWidth: Tema.ancho(360) + pila.x + 22
    // al crecer, en seguida; al achicarse, cuando los de abajo terminaron de subir (si no, se cortaban)
    property real alto: pila.implicitHeight
    Connections { target: pila; function onImplicitHeightChanged() {
        if (pila.implicitHeight >= v.alto) { achicar.stop(); v.alto = pila.implicitHeight } else achicar.restart() } }
    Timer { id: achicar; interval: Tema.tiempo("avisos") * 2; onTriggered: v.alto = pila.implicitHeight }
    implicitHeight: Math.max(1, pila.y + v.alto + 38)
    color: "transparent"

    Particulas { id: chispas; anchors.fill: parent }
    Column {
        id: pila
        x: 28; y: 18
        spacing: 12
        // al llegar o irse uno, los demás se reacomodan deslizándose, sin saltar
        move: Transition { NumberAnimation { properties: "y"; duration: Tema.tiempo("avisos") * 1.6
                                             easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") } }
        Repeater {
            model: Avisos.banners
            Banner { required property var modelData; aviso: modelData; width: Tema.ancho(360)
                     pantalla: v.screen; ventana: Qt.point(v.screen.width - v.width, v.margins.top)
                     onEstalla: (x, y) => chispas.rafaga(x + pila.x, y + pila.y + mapToItem(pila, 0, 0).y, 16, "gesto", 1, -0.2) }
        }
    }
}
