// SPDX-License-Identifier: GPL-3.0-or-later
// Penumbra (08 §5.2, regla 3): poco antes de bloquearse por inactividad, todas las pantallas se oscurecen
// despacio; al mover algo, se aclaran. Es una capa y no el brillo del panel: así también avisan los monitores
// que no se regulan desde el equipo, y no hay un brillo que devolver. No recibe el puntero ni las teclas.
// Y el velo del bloqueo (04 §6.5): lo tapa todo justo antes de que Hyprland esconda el escritorio, y al volver lo
// descubre en un fundido. Es del color con que empieza y termina la pantalla de bloqueo: no se nota el relevo.
import QtQuick
import Quickshell
import Quickshell.Wayland
import qs.comun
import qs.controles

PanelWindow {
    id: w
    required property var modelData
    screen: modelData
    property bool _nacido: false             // se crea al pedirse: así su entrada se anima
    Component.onCompleted: Qt.callLater(() => _nacido = true)
    readonly property bool oscura: _nacido && Latido.penumbra
    readonly property bool tapada: _nacido && Latido.velo
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.namespace: "aunori-penumbra"
    exclusionMode: ExclusionMode.Ignore
    anchors { top: true; bottom: true; left: true; right: true }
    color: "transparent"
    mask: Region {}
    Rectangle {
        anchors.fill: parent
        color: Tema.velo
        opacity: w.oscura ? 0.6 : 0
        Behavior on opacity { NumberAnimation { duration: Tema.tiempo(w.oscura ? "fondo" : "capas"); easing.type: Easing.InOutQuad } }
    }
    Rectangle {
        anchors.fill: parent
        color: Tema.fondo
        opacity: w.tapada ? 1 : 0
        Behavior on opacity { Mov { clave: w.tapada ? "crecer" : "desbloquear"; curvaNombre: "calma" } }
    }
}
