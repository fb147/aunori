// SPDX-License-Identifier: GPL-3.0-or-later
// La ventana de los banners de avisos (CuerpoBanners.qml): una capa del tamaño de la pila, en la esquina. En Modo lite,
// si nada está a pantalla completa, cuelgan de la barra (superficies/paneles/Colgadas.qml).
import QtQuick
import Quickshell
import Quickshell.Wayland
import qs.comun

PanelWindow {
    id: v
    required property var modelData
    screen: modelData
    visible: banners.vivo
    mask: Avisos.banners.length > 0 ? soloPila : sinPuntero      // alrededor no estorba: ahí está el final de la barra
    Region { id: soloPila; item: banners.pila }
    Region { id: sinPuntero }
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.namespace: "aunori-banners"
    exclusionMode: ExclusionMode.Ignore
    anchors { top: true; right: true }
    margins { top: banners.py; right: 0 }
    implicitWidth: banners.width; implicitHeight: banners.height
    color: "transparent"

    CuerpoBanners { id: banners; pantalla: v.modelData; origen: Qt.point(px, py); turno: !Lite.cuelga(v.modelData.name) }
}
