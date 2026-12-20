// SPDX-License-Identifier: GPL-3.0-or-later
// Interruptor (03 §8.3): pista 38 × 22, perilla de 16 px. Encendido: la pista toma el
// degradado principal y la perilla se desliza 16 px. Al pulsar, la perilla se estira a 20 px hacia
// donde va; su sombra son dos círculos suaves, sin efecto en vivo.
import QtQuick
import qs.comun

Item {
    id: s
    property bool encendido: false
    property bool simFoco: false
    signal cambiado(bool valor)
    implicitWidth: 38; implicitHeight: 22
    activeFocusOnTab: true
    opacity: enabled ? 1 : 0.45
    // Se mueve al instante (optimista) pero nunca rompe el enlace con el estado real: si la orden
    // falla o el estado cambia por fuera, vuelve a mostrar lo que de verdad es
    property int _pedido: -1               // −1: muestra «encendido»; 0/1: lo pedido, mientras llega
    readonly property bool visto: _pedido < 0 ? encendido : _pedido === 1
    onEncendidoChanged: _pedido = -1
    Timer { id: olvido; interval: 8000; onTriggered: s._pedido = -1 }
    // al abrir, el estado aparece ya en su sitio; solo se anima lo que cambia después (04 §1.8)
    property bool _asentado: false
    Timer { running: !s._asentado; interval: Tema.espera("asentar"); onTriggered: s._asentado = true }
    function alternar() {
        const v = !visto; _pedido = v ? 1 : 0; olvido.restart()
        Avisos.sonar("toggle-click")
        cambiado(v)
    }

    Rectangle {
        anchors.fill: parent
        radius: height / 2
        color: Tema.alfa(Tema.tinte, zona.containsMouse ? 0.16 : 0.12)
        border.width: 1
        border.color: Tema.alfa(Tema.bordeVidrio, 0.13)
        Behavior on color { MovColor { clave: "hover" } }
    }
    Relleno {
        anchors.fill: parent
        desde: Tema.acento; hasta: Tema.acento2
        borde: Tema.alfa(Tema.tinte, 0.30); grosor: 1
        opacity: s.visto ? 1 : 0
        Behavior on opacity { enabled: s._asentado; Mov { clave: "interruptor"; curvaNombre: "entra" } }
    }
    Item {
        id: perilla
        width: zona.pressed ? 20 : 16; height: 16
        Behavior on width { Mov { clave: "pulsar" } }
        y: 3
        x: s.visto ? s.width - 3 - width : 3
        Behavior on x { enabled: s._asentado; Mov { clave: "interruptor"; curvaNombre: "rebote" } }
        Rectangle { x: -1; y: 0; width: parent.width + 2; height: parent.height + 2; radius: height / 2; color: Tema.alfa(Tema.sombra, 0.14) }
        Rectangle { y: 1; width: parent.width; height: parent.height; radius: height / 2; color: Tema.alfa(Tema.sombra, 0.22) }
        Relleno { id: bola; anchors.fill: parent; angulo: 180; desde: Tema.blanco; hasta: Tema.alfa(Tema.tinte, 0.8) }
    }
    AnilloFoco { mostrar: s.activeFocus || s.simFoco }
    MouseArea { id: zona; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: s.alternar() }
    Keys.onSpacePressed: s.alternar()
}
