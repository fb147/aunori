// SPDX-License-Identifier: GPL-3.0-or-later
// Barra superior (05 §2): cápsula flotante de 40 px a 6 px del borde, radio 20; zona reservada 48.
// Izquierda: dónde estoy · centro: la isla · derecha: cómo está el equipo. Una por pantalla.
import QtQuick
import Quickshell
import Quickshell.Wayland
import qs.comun
import qs.controles

PanelWindow {
    id: v
    required property var modelData
    screen: modelData
    WlrLayershell.layer: WlrLayer.Top
    WlrLayershell.namespace: "aunori-barra"
    contentItem.opacity: Llegada.vela   // «¿Qué haremos hoy?» (05 §19): escondida mientras se elige
    WlrLayershell.keyboardFocus: foco ? WlrKeyboardFocus.Exclusive : WlrKeyboardFocus.None
    anchors { top: true; left: true; right: true }
    implicitHeight: 58
    exclusiveZone: 48
    mask: Region { item: capsula }
    color: "transparent"

    readonly property var mapa: Estado.pantalla(modelData.name)
    // Super + B (05 §19): Tab recorre, Intro abre, Esc sale. Solo en la barra de la pantalla con el foco
    readonly property bool foco: Estado.focoBarra === modelData.name
    onFocoChanged: if (foco) izquierda.primero()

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

    Vidrio {
        // entrada a la sesión (04 §6.4): 12 px desde su borde, en 480 ms, a partir de los 200 ms
        transform: Translate { id: entrada; y: -12 }
        SequentialAnimation {
            running: true
            PauseAnimation { duration: Tema.tiempo("entrada_pausa") }
            NumberAnimation { target: entrada; property: "y"; to: 0; duration: Tema.tiempo("entrada_piezas"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") }
        }
        id: capsula
        x: 6; y: 6
        width: v.width - 12; height: 40
        radio: 20
        flotante: true; sombraCorta: true
        // un poco más transparente que el vidrio de fábrica: los colores de los grupos resaltan
        alfa: Tema.alfaBarra

        // Deslizar con dos dedos sobre la barra, como en el teléfono: hacia abajo abre lo de esa zona
        // (entornos a la izquierda, calendario en la isla, Centro de control a la derecha); hacia arriba cierra
        WheelHandler {
            id: gesto
            target: null
            acceptedDevices: PointerDevice.TouchPad | PointerDevice.Mouse
            property real suma: 0
            property double ultimo: 0
            onWheel: ev => {
                // hacia dónde se movieron los dedos, con desplazamiento natural o no
                const dedos = ev.inverted ? ev.angleDelta.y : -ev.angleDelta.y
                suma += dedos
                if (Math.abs(suma) < 90 || Date.now() - ultimo < 450) return
                ultimo = Date.now()
                const abajo = suma > 0
                suma = 0
                const x = ev.x / capsula.width
                if (!abajo) { Estado.selector = ""; Estado.panel = null; return }
                if (x < 0.35) { Estado._cerrarOtros("selector"); Estado.selector = v.modelData.name }
                else if (x > 0.65) { if (!Estado.panel || Estado.panel.nombre !== "centro" || Estado.panel.pantalla !== v.modelData.name) Estado.abrirPanel("centro") }
                else if (!Estado.panel || Estado.panel.nombre !== "calendario" || Estado.panel.pantalla !== v.modelData.name) Estado.abrirPanel("calendario")
            }
        }
        Izquierda {
            id: izquierda
            anchors { left: parent.left; leftMargin: 6; verticalCenter: parent.verticalCenter }
            mapa: v.mapa
            pantalla: v.modelData.name
        }
        Marca { clave: "entornos"; objetivo: izquierda; pantalla: v.modelData.name }
        Pista {   // la primera vez en Libre
            clave: "libre"; cerca: izquierda; lado: "derecha"
            cuando: (v.mapa.lugar || {}).tipo === "libre" && v.modelData.name === Estado.pantallaFoco
            titulo: Idioma.t("Libre: lo que no es de ningún elemento")
            texto: Idioma.t("Siempre al final de la barra («Li»). Ventanas sueltas, sin grupo: vienes con Super + Ctrl + → desde el último escritorio o con un clic. Super + 0 te devuelve a Inicio.")
        }
        Isla {
            id: isla
            anchors.centerIn: parent
            Marca { clave: "isla"; pantalla: v.modelData.name }
        }
        Derecha {
            anchors { right: parent.right; rightMargin: 8; verticalCenter: parent.verticalCenter }
            ventana: v
            // lo que queda entre la isla y el borde: en una pantalla angosta, la cápsula de rendimiento se acorta
            espacio: capsula.width / 2 - isla.width / 2 - 20
        }
    }
    }
}
