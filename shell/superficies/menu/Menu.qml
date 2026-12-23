// SPDX-License-Identifier: GPL-3.0-or-later
// El menú de clic derecho (04 §5.1, familia «menú»): una capa propia sobre toda la pantalla, como
// los paneles (una ventana emergente pegada a la barra no recibe en Hyprland ni el puntero ni los
// clics). Un clic fuera o Esc lo cierra; con el teclado, ↑/↓ eligen e Intro hace. Lo pide MenuVidrio.
import QtQuick
import Quickshell
import Quickshell.Wayland
import Quickshell.Hyprland
import qs.comun

PanelWindow {
    id: v
    required property var modelData
    screen: modelData
    readonly property var m: Estado.menu && Estado.menu.pantalla === modelData.name ? Estado.menu : null
    readonly property bool abierto: !!m
    property var _ultimo: null
    readonly property var datos: m || _ultimo
    visible: abierto || caja.opacity > 0.01
    mask: abierto ? null : sinPuntero
    Region { id: sinPuntero }
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.namespace: "aunori-menu"
    WlrLayershell.keyboardFocus: abierto ? WlrKeyboardFocus.Exclusive : WlrKeyboardFocus.None
    exclusionMode: ExclusionMode.Ignore
    anchors { top: true; bottom: true; left: true; right: true }
    color: "transparent"

    property var opciones: datos ? datos.opciones : []
    property int marcada: -1
    onMChanged: { if (m) _ultimo = m; marcada = -1 }
    function cerrar() { Estado.menu = null }
    function hacer(op) { cerrar(); if (op && op.hacer) op.hacer() }
    function mover(d) {
        const n = opciones.length
        if (!n) return
        let i = marcada
        for (let k = 0; k < n; k++) {
            i = ((i < 0 ? (d > 0 ? -1 : 0) : i) + d + n) % n
            if (opciones[i] !== "-" && !opciones[i].apagado) break
        }
        marcada = i
    }

    MouseArea { anchors.fill: parent; enabled: v.abierto; acceptedButtons: Qt.LeftButton | Qt.RightButton; onClicked: v.cerrar() }
    // las teclas de Hyprland siguen andando con el menú abierto: si cambia el lugar o sale otra pieza,
    // sus opciones ya serían viejas
    Connections { target: Hyprland; enabled: v.abierto
                  function onFocusedWorkspaceChanged() { v.cerrar() } function onFocusedMonitorChanged() { v.cerrar() } }
    Connections { target: Estado; enabled: v.abierto
                  function onPanelChanged() { v.cerrar() } function onVistaChanged() { v.cerrar() } function onEditandoChanged() { v.cerrar() }
                  function onSelectorChanged() { v.cerrar() } function onBuscadorChanged() { v.cerrar() }
                  function onTarjetaChanged() { v.cerrar() }
                  function onFormularioChanged() { v.cerrar() } function onApagadoChanged() { v.cerrar() }
                  function onCapturaChanged() { v.cerrar() } function onPantallasModoChanged() { v.cerrar() } }

    Vidrio {
        id: caja
        readonly property real ix: v.datos ? v.datos.x : 0
        readonly property real iy: v.datos ? v.datos.y : 0
        readonly property real iw: v.datos ? v.datos.w : 0
        readonly property real ih: v.datos ? v.datos.h : 0
        readonly property string lado: v.datos ? v.datos.lado : "arriba"
        width: lista.implicitWidth + 12
        height: Math.min(v.height - 16, lista.implicitHeight + 12)
        x: Math.max(8, Math.min(v.width - width - 8, lado === "derecha" ? ix + iw + 8 : ix + (iw - width) / 2))
        y: Math.max(8, Math.min(v.height - height - 8, lado === "derecha" ? iy : lado === "abajo" ? iy + ih + 8 : iy - height - 8))
        radio: 16; elevado: true; flotante: true
        pantalla: v.modelData; abierto: v.abierto
        // nace de lo que se pulsó (04 §5.1, «desde el puntero»): crece de 0.92 y se asienta con un rebote
        // medido; la luz llega antes. Al cerrarse, todo junto
        opacity: v.abierto ? 1 : 0
        scale: v.abierto ? 1 : 0.92
        transformOrigin: lado === "derecha" ? Item.Left : (lado === "abajo" ? Item.Top : Item.Bottom)
        Behavior on opacity { Mov { clave: v.abierto ? "contenido" : "capas"; curvaNombre: v.abierto ? "entra" : "sale" } }
        Behavior on scale { Mov { clave: v.abierto ? "paneles" : "capas"; curvaNombre: v.abierto ? "rebote" : "sale" } }
        MouseArea { anchors.fill: parent; hoverEnabled: false }   // un clic en el vidrio, entre opciones, no lo cierra
        focus: v.abierto
        Keys.onEscapePressed: v.cerrar()
        Keys.onUpPressed: v.mover(-1)
        Keys.onDownPressed: v.mover(1)
        Keys.onReturnPressed: if (v.marcada >= 0) v.hacer(v.opciones[v.marcada])
        Keys.onEnterPressed: if (v.marcada >= 0) v.hacer(v.opciones[v.marcada])
        Flickable {                          // el menú de una app puede no caber: entonces se desliza
            id: hoja
            x: 6; y: 6; width: lista.width; height: caja.height - 12
            contentHeight: lista.implicitHeight; interactive: contentHeight > height + 1; clip: interactive
            boundsBehavior: Flickable.StopAtBounds
            Column {
                id: lista
                readonly property real anchoMax: {
                    let w = 220
                    for (let i = 0; i < children.length; i++) w = Math.max(w, children[i].implicitWidth || 0)
                    return w
                }
                Repeater {
                    model: v.opciones
                    Item {
                        id: op
                        required property var modelData
                        required property int index
                        readonly property bool sep: modelData === "-"
                        readonly property bool marcada: !modelData.apagado && (z.containsMouse || v.marcada === index)
                        onMarcadaChanged: if (marcada && hoja.interactive)   // con las teclas, la elegida siempre a la vista
                                              hoja.contentY = Math.max(0, Math.min(Math.max(hoja.contentY, y + height - hoja.height), y))
                        implicitWidth: sep ? 0 : fila.implicitWidth + (modelData.sub ? 52 : 24)
                        opacity: modelData.apagado ? 0.45 : 1
                        width: lista.anchoMax; height: sep ? 9 : 34
                        Toque { pulsado: !op.sep && z.pressed; hundir: 0.98 }   // el toque de Aunori: se hunde y sube con un rebote medido (04 §1.8)
                        Rectangle { visible: op.sep; anchors.centerIn: parent; width: parent.width - 16; height: 1; color: Tema.alfa(Tema.tinte, 0.14) }
                        Rectangle {
                            visible: !op.sep
                            anchors.fill: parent; radius: 10
                            color: op.marcada ? Tema.alfa(op.modelData.peligro ? Tema.error : Tema.acento, 0.22) : "transparent"
                            Behavior on color { MovColor { clave: "hover" } }
                        }
                        Row {
                            id: fila
                            visible: !op.sep
                            x: 12; anchors.verticalCenter: parent.verticalCenter; spacing: 10
                            Icono { visible: !!op.modelData.icono; nombre: op.modelData.icono || ""; lado: 15; anchors.verticalCenter: parent.verticalCenter
                                    color: op.modelData.peligro ? Tema.error : "transparent" }
                            IconoImagen { visible: !!op.modelData.imagen; source: op.modelData.imagen || ""; implicitSize: 16; anchors.verticalCenter: parent.verticalCenter }
                            Texto { text: op.modelData.texto || ""; estilo: "control"; anchors.verticalCenter: parent.verticalCenter
                                    color: op.modelData.peligro ? Tema.error : Tema.textoFuerte }
                        }
                        Icono { visible: !!op.modelData.sub; nombre: "adelante"; lado: 12; opacity: 0.7
                                anchors { right: parent.right; rightMargin: 12; verticalCenter: parent.verticalCenter } }
                        MouseArea { id: z; anchors.fill: parent; enabled: !op.sep && !op.modelData.apagado; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                    onEntered: v.marcada = op.index
                                    onClicked: v.hacer(op.modelData) }
                    }
                }
            }
        }
    }
}
