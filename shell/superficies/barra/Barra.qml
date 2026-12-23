// SPDX-License-Identifier: GPL-3.0-or-later
// Barra superior (05 §2): cápsula flotante de 40 px a 6 px del borde, radio 20; zona reservada 48.
// Una por pantalla. Lo que lleva y cómo se reparte está en CuerpoBarra.
import QtQuick
import Quickshell
import Quickshell.Wayland
import qs.comun

PanelWindow {
    id: v
    required property var modelData
    screen: modelData
    WlrLayershell.layer: WlrLayer.Top
    WlrLayershell.namespace: "aunori-barra"
    Component.onCompleted: Lite.ponerBarra(modelData.name, v)      // de ella cuelga lo que se abre en Modo lite (03 §6.6)
    Component.onDestruction: Lite.ponerBarra(modelData.name, null)
    contentItem.opacity: Llegada.vela   // «¿Qué haremos hoy?» (05 §19): escondida mientras se elige
    WlrLayershell.keyboardFocus: foco ? WlrKeyboardFocus.Exclusive : WlrKeyboardFocus.None
    anchors { top: true; left: true; right: true }
    implicitHeight: 62      // 16 px bajo la cápsula: lo que necesita su sombra para no cortarse
    exclusiveZone: 48
    mask: Region { item: capsula }
    color: "transparent"

    readonly property var mapa: Estado.pantalla(modelData.name)
    // Super + B (05 §19): Tab recorre, Intro abre, Esc sale. Solo en la barra de la pantalla con el foco
    readonly property bool foco: Estado.focoBarra === modelData.name
    onFocoChanged: if (foco) capsula.primero()

    FocusScope {
    id: alcance
    anchors.fill: parent
    focus: v.foco
    // ←/→ y Tab recorren; Intro o Espacio activan y sueltan; Esc suelta
    Keys.onPressed: ev => {
        Estado.teclaUsada()
        if (ev.key === Qt.Key_Escape) { Estado.soltarTeclado(); ev.accepted = true }
        else if (ev.key === Qt.Key_Left || ev.key === Qt.Key_Right) {
            const it = alcance.Window.activeFocusItem
            const nx = it ? it.nextItemInFocusChain(ev.key === Qt.Key_Right) : null
            if (nx) nx.forceActiveFocus(Qt.TabFocusReason)
            ev.accepted = true
        } else if (ev.key === Qt.Key_Return || ev.key === Qt.Key_Enter) { Estado.soltarTeclado(); ev.accepted = true }
    }
    Keys.onReleased: ev => {   // los botones atienden Intro/Espacio al presionar; al soltar, se libera el teclado
        if (ev.key === Qt.Key_Return || ev.key === Qt.Key_Enter || ev.key === Qt.Key_Space) Estado.soltarTeclado()
        else Estado.teclaUsada()
    }

    CuerpoBarra {
        id: capsula
        x: 6; y: 6
        width: v.width - 12; height: 40
        ventana: v
        pantalla: v.modelData.name
        mapa: v.mapa
    }
    }
}
