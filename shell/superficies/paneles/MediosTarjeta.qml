// SPDX-License-Identifier: GPL-3.0-or-later
// Tarjeta compacta del reproductor activo (05 §4): carátula, título y artista, anterior,
// reproducir/pausar y siguiente. Clic en la carátula: ir a la ventana del reproductor.
import QtQuick
import Quickshell.Widgets
import qs.comun

Rectangle {
    id: t
    readonly property var p: Medios.activo
    height: 72; radius: 18
    color: Tema.alfa(Tema.tinte, t.p && t.p.isPlaying ? 0.11 : 0.07)
    Behavior on color { MovColor { clave: "hover" } }
    border.width: 1; border.color: Tema.alfa(Tema.blanco, 0.08)

    ClippingRectangle {
        id: caratula
        x: 10; anchors.verticalCenter: parent.verticalCenter
        width: 52; height: 52; radius: 12
        color: Tema.alfa(Tema.acento, 0.25)
        scale: zCar.pressed ? 0.96 : (zCar.containsMouse ? 1.03 : 1)   // una carátula se acerca apenas, como una tarjeta
        Behavior on scale { Mov { clave: zCar.pressed ? "pulsar" : "hover"; curvaNombre: zCar.pressed ? "calma" : "rebote" } }
        Image { anchors.fill: parent; source: t.p ? t.p.trackArtUrl : ""; fillMode: Image.PreserveAspectCrop; asynchronous: true }
        Icono { anchors.centerIn: parent; visible: !t.p || !t.p.trackArtUrl; nombre: "musica"; lado: 22 }
        MouseArea { id: zCar; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                    onClicked: { Medios.irVentana(t.p); Estado.panel = null } }
    }
    Column {
        anchors { left: caratula.right; leftMargin: 12; right: botones.left; rightMargin: 8; verticalCenter: parent.verticalCenter }
        Texto { width: parent.width; elide: Text.ElideRight; text: t.p ? (t.p.trackTitle || Medios.nombre(t.p)) : ""; estilo: "control"; font.weight: 600; color: Tema.textoFuerte }
        Texto { width: parent.width; elide: Text.ElideRight; text: t.p ? (t.p.trackArtist || Medios.nombre(t.p)) : ""; estilo: "meta"; color: Tema.textoSecundario }
    }
    Row {
        id: botones
        anchors { right: parent.right; rightMargin: 8; verticalCenter: parent.verticalCenter }
        spacing: 2
        Repeater {
            model: [{ i: "anterior", f: "previous", ok: "canGoPrevious" },
                    { i: "reproducir", f: "togglePlaying", ok: "canTogglePlaying" },
                    { i: "siguiente", f: "next", ok: "canGoNext" }]
            BotonBarraPanel {
                required property var modelData
                icono: modelData.i === "reproducir" && t.p && t.p.isPlaying ? "pausa" : modelData.i
                opacity: t.p && t.p[modelData.ok] ? 1 : 0.35
                onPulsado: if (t.p && t.p[modelData.ok]) t.p[modelData.f]()
            }
        }
    }
}
