// SPDX-License-Identifier: GPL-3.0-or-later
// Cambiador de ventanas (05 §15, Alt + Tab): una tira centrada con cada ventana en vivo, su ícono y
// su título; primero las del grupo actual. Lo maneja Hyprland (submapa): Tab avanza, Shift+Tab
// retrocede, al soltar Alt se entra. Aquí solo se marca la elegida; un clic también entra.
import QtQuick
import Quickshell
import Quickshell.Hyprland
import Quickshell.Wayland
import Quickshell.Widgets
import qs.comun

PanelWindow {
    id: v
    required property var modelData
    screen: modelData
    readonly property bool abierto: Estado.ventanas === modelData.name
    visible: abierto || tira.visible || velo.opacity > 0.01
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.namespace: "aunori-ventanas"
    exclusionMode: ExclusionMode.Ignore
    anchors { top: true; bottom: true; left: true; right: true }
    color: "transparent"
    mask: v.abierto ? null : sinPuntero
    Region { id: sinPuntero }

    function plano(d) { return String(d || "").replace(/^0x/, "") }
    readonly property var lista: {
        const ts = Hyprland.toplevels.values
        return Estado.ventanasLista.map(d => ts.find(t => v.plano(t.address) === v.plano(d))).filter(t => t)
    }
    readonly property real ancho: 220
    function cerrar() { Estado.ventanas = "" }   // su modo del teclado lo suelta Ordenes
    function entrar(t) {
        const addr = Estado.ventanasLista.find(d => v.plano(d) === v.plano(t.address)) || v.plano(t.address)
        cerrar()
        Estado.hypr("AUNORI.escritorios.ir_a_ventana(" + JSON.stringify(addr) + "); hl.dispatch(hl.dsp.window.bring_to_top({ window = " + JSON.stringify("address:" + addr) + " }))")
    }
    function asegurarVisible() {
        const idx = lista.findIndex(t => v.plano(Estado.ventanaElegida) === v.plano(t.address))
        if (idx < 0 || fl.width <= 0) return
        const ix = idx * (v.ancho + 12), fin = ix + v.ancho + 16
        if (ix < fl.contentX) fl.contentX = ix
        else if (fin > fl.contentX + fl.width) fl.contentX = Math.max(0, Math.min(fl.contentWidth - fl.width, fin - fl.width))
    }
    Connections { target: Estado; function onVentanaElegidaChanged() { if (v.abierto) v.asegurarVisible() } }
    onAbiertoChanged: if (abierto) { Abiertas.alDia(); Qt.callLater(asegurarVisible) }

    Rectangle {
        id: velo
        anchors.fill: parent
        color: Tema.velo
        opacity: v.abierto ? 0.35 : 0
        Behavior on opacity { Mov { clave: "paneles"; curvaNombre: v.abierto ? "entra" : "sale" } }
        MouseArea { anchors.fill: parent; enabled: v.abierto; onClicked: v.cerrar() }
    }

    Emergente {
        id: tira
        abierto: v.abierto
        familia: "centrada"
        anchors.centerIn: parent
        width: Math.min(v.width - 80, fila.implicitWidth + 32); height: fila.implicitHeight + 32

        Vidrio {
            anchors.fill: parent
            elevado: true; flotante: true; radio: 26
            MouseArea { anchors.fill: parent }
            Flickable {
                id: fl
                anchors { fill: parent; margins: 8 }      // la marcada crece un poco: que no se corte
                contentWidth: fila.implicitWidth + 16
                clip: true
                boundsBehavior: Flickable.StopAtBounds
                Behavior on contentX { Mov { clave: "hover"; curvaNombre: "entra" } }
                Row {
                    id: fila
                    x: 8; y: 8
                    spacing: 12
                    Repeater {
                        model: v.lista
                        Item {
                            id: c
                            required property var modelData
                            readonly property var o: modelData.lastIpcObject || {}
                            readonly property bool marcada: v.plano(Estado.ventanaElegida) === v.plano(modelData.address)
                            readonly property var entrada: Estado.entrada(o.class || "")
                            width: v.ancho; height: v.ancho * 0.62 + 34
                            scale: c.marcada ? 1.04 : (z.containsMouse ? 1.02 : 1)
                            Behavior on scale { Mov { clave: "hover"; curvaNombre: "rebote" } }
                            Rectangle {
                                anchors.fill: parent; radius: 18
                                color: Tema.alfa(Tema.tinte, c.marcada ? 0.18 : (z.containsMouse ? 0.09 : 0))
                                border.width: c.marcada ? 2 : 0; border.color: Tema.acento2
                                Behavior on color { MovColor { clave: "hover" } }
                                Behavior on border.color { MovColor { clave: "hover" } }
                            }
                            Rectangle {
                                id: vista
                                x: 8; y: 8; width: parent.width - 16; height: v.ancho * 0.62 - 8
                                radius: 12; clip: true
                                color: Tema.alfa(Tema.fondo, 0.6)
                                ScreencopyView {
                                    anchors.centerIn: parent
                                    readonly property var tam: c.o.size || [16, 10]
                                    readonly property real k: Math.min(parent.width / Math.max(1, tam[0]), parent.height / Math.max(1, tam[1]))
                                    width: tam[0] * k; height: tam[1] * k
                                    captureSource: v.abierto ? c.modelData.wayland : null
                                    live: v.abierto
                                }
                            }
                            Row {
                                anchors { left: parent.left; leftMargin: 12; right: parent.right; rightMargin: 12; bottom: parent.bottom; bottomMargin: 8 }
                                spacing: 6
                                IconoImagen { width: 18; height: 18; anchors.verticalCenter: parent.verticalCenter
                                            source: Quickshell.iconPath(c.entrada ? c.entrada.icon : (c.o.class || ""), "application-x-executable") }
                                Texto { width: parent.width - 24; elide: Text.ElideRight; anchors.verticalCenter: parent.verticalCenter
                                        text: c.modelData.title || c.o.class || ""; estilo: "meta"; color: Tema.textoFuerte }
                            }
                            MouseArea { id: z; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                        onClicked: v.entrar(c.modelData) }
                        }
                    }
                }
            }
        }
    }
}
