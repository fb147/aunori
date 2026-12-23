// SPDX-License-Identifier: GPL-3.0-or-later
// La tarjeta del asistente (05 §20): bajo la isla, en la pantalla donde empezó. Lo entendido, la
// respuesta, lo hecho con Deshacer, la confirmación con Enter/Esc y los avisos. No es un panel: no
// toma el teclado ni cierra el panel abierto (Esc y Enter le llegan por las teclas del servicio, solo
// mientras hacen falta). Con el dictado, o con pantalla completa o un juego enfrente, es una píldora
// de una línea. Se va sola tras la respuesta (asistente_respuesta), salvo con el puntero encima.
import QtQuick
import Quickshell
import Quickshell.Wayland
import qs.comun

PanelWindow {
    id: w
    required property var modelData
    screen: modelData
    readonly property bool aqui: Asistente.pantalla === modelData.name
    property bool _lista: false                             // recién creada: entra animada, no de golpe
    Component.onCompleted: Qt.callLater(() => w._lista = true)
    readonly property bool ver: Asistente.mostrar && aqui && _lista
    readonly property bool pildora: Asistente.comoPildora
    visible: ver || caja.opacity > 0.01
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.namespace: "aunori-asistente"
    WlrLayershell.keyboardFocus: WlrKeyboardFocus.None
    exclusionMode: ExclusionMode.Ignore
    anchors.top: true
    margins.top: 50
    implicitWidth: caja.width + 48
    implicitHeight: caja.height + 48
    color: "transparent"
    mask: Region { item: caja }                             // fuera de la tarjeta, el puntero pasa


    CuerpoAsistente {
        id: caja
        x: 24; y: 18
        pildora: w.pildora
        ver: w.ver
        pantalla: w.screen; ventana: Qt.point((w.screen.width - w.width) / 2, w.margins.top)
        onEncimaChanged: Asistente.encima = encima
    }
}
