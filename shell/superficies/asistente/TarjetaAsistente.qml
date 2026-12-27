// SPDX-License-Identifier: GPL-3.0-or-later
// La tarjeta del asistente (05 §20): bajo la isla, en la pantalla donde empezó. Lo entendido, la
// respuesta, lo hecho con Deshacer, la confirmación con Enter/Esc y los avisos. No es un panel: no
// toma el teclado ni cierra el panel abierto (Esc y Enter le llegan por las teclas del servicio, solo
// mientras hacen falta), salvo mientras se le escribe (13 §11.1): un clic fuera se lo quita. Con el dictado, o con pantalla completa o un juego enfrente, es una píldora
// de una línea. Se va sola tras la respuesta (asistente_respuesta), salvo con el puntero encima.
import QtQuick
import Quickshell
import Quickshell.Wayland
import Quickshell.Hyprland
import qs.comun

PanelWindow {
    id: w
    required property var modelData
    screen: modelData
    readonly property bool aqui: Asistente.pantalla === modelData.name
    property bool _lista: false                             // recién creada: entra animada, no de golpe
    Component.onCompleted: Qt.callLater(() => { w._sitio = w.sitio; w._lista = true })
    readonly property bool ver: Asistente.mostrar && aqui && _lista && sitio === _sitio
    // Si hizo algo y lo cuenta se va a la orilla, para no tapar lo que abrió. Cambia de sitio mientras no se ve
    readonly property string sitio: Asistente.aparte ? "orilla" : "isla"
    property string _sitio: "isla"
    readonly property bool _mudanza: sitio !== _sitio && caja.opacity <= 0.01
    on_MudanzaChanged: if (_mudanza) Qt.callLater(() => _sitio = sitio)
    readonly property bool pildora: Asistente.comoPildora
    visible: ver || caja.opacity > 0.01
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.namespace: "aunori-asistente"
    // ── Mientras se le escribe, el teclado es suyo (13 §11.1) ──
    readonly property bool escribe: ver && Asistente.escribiendo
    WlrLayershell.keyboardFocus: escribe && !_otraVez ? WlrKeyboardFocus.Exclusive : WlrKeyboardFocus.None
    HyprlandFocusGrab { id: toma; windows: [w]; onCleared: Asistente.dejarDeEscribir() }     // un clic fuera
    // Hyprland le da el teclado a la ventana de abajo cuando otra capa se va (el indicador del volumen, la luz de arriba): si
    // el cuadro lo pierde sin que nadie lo cerrara, lo pide otra vez. La toma va siempre después: pedir el teclado la suelta
    property bool _otraVez: false
    property int _veces: 0
    readonly property bool sinTeclado: escribe && !caja.conTeclado
    onSinTecladoChanged: { if (sinTeclado) { cuida.stop(); retoma.restart() } else { retoma.stop(); _veces = 0; if (escribe) cuida.restart() } }
    onEscribeChanged: { _veces = 0; if (!escribe) { retoma.stop(); vuelve.stop(); cuida.stop(); _otraVez = false; toma.active = false } }
    Timer { id: cuida; interval: 150; onTriggered: toma.active = w.escribe }     // pedida al instante, el propio teclado que llega la suelta
    Timer { id: retoma; interval: 100; onTriggered: if (++w._veces < 20) { toma.active = false; w._otraVez = true; vuelve.restart() } }
    Timer { id: vuelve; interval: 40; onTriggered: { w._otraVez = false; if (w.sinTeclado) retoma.restart() } }
    exclusionMode: ExclusionMode.Ignore
    anchors.top: true
    anchors.right: _sitio !== "isla"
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
        pantalla: w.screen; ventana: Qt.point((w.screen.width - w.width) / (w._sitio === "isla" ? 2 : 1), w.margins.top)
        onEncimaChanged: Asistente.encima = encima
    }
}
