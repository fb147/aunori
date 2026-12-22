// SPDX-License-Identifier: GPL-3.0-or-later
// Miniatura en vivo de un escritorio (05 §15): la pantalla a escala, con cada ventana capturada en
// su lugar (ScreencopyView). Solo captura mientras la vista está abierta.
import QtQuick
import Quickshell
import Quickshell.Hyprland
import Quickshell.Wayland
import qs.comun

Rectangle {
    id: m
    property int idEscritorio
    property var pantalla                 // ShellScreen
    property bool vivo: false
    property bool actual: false
    readonly property var ws: Hyprland.workspaces.values.find(w => w.id === idEscritorio) || null
    // a escala de la pantalla donde está ese escritorio (Libre es uno para todas: sus ventanas pueden estar
    // en la otra pantalla y quedaban fuera de la miniatura)
    readonly property var mon: (ws && ws.monitor) || (pantalla ? Hyprland.monitors.values.find(x => x.name === pantalla.name) : null) || null
    readonly property int tr: mon && mon.lastIpcObject ? (mon.lastIpcObject.transform || 0) : 0
    readonly property bool rotado: tr % 2 === 1
    readonly property real refX: mon ? mon.x : (pantalla ? pantalla.x : 0)
    readonly property real refY: mon ? mon.y : (pantalla ? pantalla.y : 0)
    readonly property real logW: mon ? (rotado ? mon.height : mon.width) / (mon.scale || 1) : (pantalla ? pantalla.width : 1920)
    readonly property real logH: mon ? (rotado ? mon.width : mon.height) / (mon.scale || 1) : (pantalla ? pantalla.height : 1080)
    readonly property real escala: width / Math.max(1, logW)
    height: width * logH / Math.max(1, logW)
    radius: 10
    clip: true
    color: Tema.alfa(Tema.fondo, 0.55)
    border.width: actual ? 2 : 1
    border.color: actual ? Tema.acento2 : Tema.alfa(Tema.blanco, 0.16)
    scale: actual ? 1.03 : 1
    Behavior on scale { Mov { clave: "hover"; curvaNombre: "entra" } }
    Behavior on border.color { MovColor { clave: "hover" } }

    Repeater {
        model: m.ws ? m.ws.toplevels.values : []
        Item {
            required property var modelData
            readonly property var o: modelData.lastIpcObject || {}
            readonly property var at: o.at || [0, 0]
            readonly property var size: o.size || [0, 0]
            x: (at[0] - m.refX) * m.escala
            y: (at[1] - m.refY) * m.escala
            width: size[0] * m.escala; height: size[1] * m.escala
            Rectangle { anchors.fill: parent; radius: 4; color: Tema.alfa(Tema.ventana, 0.9) }
            ScreencopyView {
                anchors.fill: parent
                captureSource: m.vivo ? parent.modelData.wayland : null
                live: m.vivo
            }
            Image {   // de qué app es: tan chicas, muchas ventanas se parecen
                readonly property var entrada: Estado.entrada(parent.o.class || "")
                readonly property real lado: Math.min(22, parent.width * 0.4, parent.height * 0.5)
                visible: lado >= 10
                anchors { right: parent.right; bottom: parent.bottom; margins: 5 }
                width: lado; height: lado; sourceSize: Qt.size(44, 44); mipmap: true
                source: visible ? Quickshell.iconPath(entrada ? entrada.icon : (parent.o.class || "").toLowerCase(), "application-x-executable") : ""
            }
        }
    }
}
