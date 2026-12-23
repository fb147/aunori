// SPDX-License-Identifier: GPL-3.0-or-later
// La ventana del indicador de volumen y brillo (CuerpoIndicador.qml): una capa en el borde derecho, que no estorba al
// puntero. En Modo lite, si nada está a pantalla completa, cuelga de la barra (superficies/paneles/Colgadas.qml).
import QtQuick
import Quickshell
import Quickshell.Wayland
import qs.comun

PanelWindow {
    id: v
    required property var modelData
    screen: modelData
    visible: cuerpo.vivo
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.namespace: "aunori-indicador"
    exclusionMode: ExclusionMode.Ignore
    anchors.right: true
    implicitWidth: cuerpo.width; implicitHeight: cuerpo.height
    color: "transparent"
    mask: Region {}

    CuerpoIndicador { id: cuerpo; pantalla: v.modelData; origen: Qt.point(px, py); turno: !Lite.cuelga(v.modelData.name) }
}
