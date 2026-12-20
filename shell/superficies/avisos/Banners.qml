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
    mask: Avisos.banners.length > 0 ? null : sinPuntero
    Region { id: sinPuntero }
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.namespace: "aunori-banners"
    exclusionMode: ExclusionMode.Ignore
    anchors { top: true; right: true }
    // sitio alrededor para la sombra amplia (03 §5.1): sin él, se cortaba contra el borde de la ventana
    margins { top: 50; right: 0 }
    implicitWidth: Tema.ancho(360) + 44
    implicitHeight: Math.max(1, pila.implicitHeight + 40)
    color: "transparent"

    Particulas { id: chispas; anchors.fill: parent }
    Column {
        id: pila
        x: 22; y: 8
        spacing: 12
        Repeater {
            model: Avisos.banners
            Banner { required property var modelData; aviso: modelData; width: Tema.ancho(360)
                     onEstalla: (x, y) => chispas.rafaga(x + 22, y + 8 + mapToItem(pila, 0, 0).y, 16, "gesto", 1, -0.2) }
        }
    }
}
