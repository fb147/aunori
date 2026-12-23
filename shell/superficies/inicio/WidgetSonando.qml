// SPDX-License-Identifier: GPL-3.0-or-later
// Widget Sonando (09 §2.4): lo que suena, venga de donde venga (Medios.qml): carátula, título, avance y controles. Clic en
// la carátula: ir a su ventana. El avance solo se vuelve a pintar mientras suena y se ve.
import QtQuick
import Quickshell.Widgets
import qs.comun
import qs.controles

Column {
    id: s
    readonly property var p: Medios.activo
    spacing: 12
    Timer { interval: 1000; repeat: true; running: s.visible && Medios.sonando && !Latido.bloqueada; onTriggered: if (s.p) s.p.positionChanged() }

    Item {
        visible: Medios.hay
        width: s.width; height: 84
        ClippingRectangle {
            id: caratula
            width: 84; height: 84; radius: 16; color: Tema.alfa(Tema.acento, 0.25)
            scale: zc.pressed ? 0.96 : zc.containsMouse ? 1.03 : 1
            Behavior on scale { Mov { clave: zc.pressed ? "pulsar" : "hover"; curvaNombre: zc.pressed ? "calma" : "rebote" } }
            Image { anchors.fill: parent; source: s.p ? s.p.trackArtUrl : ""; fillMode: Image.PreserveAspectCrop; asynchronous: true; sourceSize: Qt.size(168, 168) }
            Icono { anchors.centerIn: parent; visible: !s.p || !s.p.trackArtUrl; nombre: "musica"; lado: 30 }
            MouseArea { id: zc; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: Medios.irVentana(s.p) }
        }
        Column {
            anchors { left: caratula.right; leftMargin: 14; right: parent.right; verticalCenter: parent.verticalCenter }
            spacing: 8
            Column {
                width: parent.width
                Texto { width: parent.width; elide: Text.ElideRight; text: s.p ? (s.p.trackTitle || Medios.nombre(s.p)) : ""; estilo: "control"; font.weight: 700; color: Tema.textoFuerte }
                Texto { width: parent.width; elide: Text.ElideRight; text: s.p ? (s.p.trackArtist || Medios.nombre(s.p)) : ""; estilo: "meta"; color: Tema.textoSecundario }
            }
            Row {
                spacing: 6
                BotonIcono { icono: "anterior"; enabled: !!s.p && s.p.canGoPrevious; opacity: enabled ? 1 : 0.35; onPulsado: s.p.previous() }
                BotonIcono { icono: Medios.sonando ? "pausa" : "reproducir"; enabled: !!s.p && s.p.canTogglePlaying; opacity: enabled ? 1 : 0.35; onPulsado: s.p.togglePlaying() }
                BotonIcono { icono: "siguiente"; enabled: !!s.p && s.p.canGoNext; opacity: enabled ? 1 : 0.35; onPulsado: s.p.next() }
            }
        }
    }
    Item {
        visible: Medios.hay && !!s.p && s.p.lengthSupported && s.p.length > 0
        width: s.width; height: 26
        BarraDatos { width: parent.width; barre: false; valor: s.p && s.p.length > 0 ? Math.max(0, Math.min(1, s.p.position / s.p.length)) : 0 }
        Texto { anchors.bottom: parent.bottom; text: Medios.tiempo(s.p ? s.p.position : 0); estilo: "meta"; tabular: true; color: Tema.textoSecundario }
        Texto { anchors { right: parent.right; bottom: parent.bottom } text: Medios.tiempo(s.p ? s.p.length : 0); estilo: "meta"; tabular: true; color: Tema.textoSecundario }
    }
    Texto {
        visible: !Medios.hay
        width: s.width; wrapMode: Text.WordWrap; estilo: "base"; color: Tema.textoSecundario
        text: Idioma.t("Nada suena ahora. Pon música o un video en cualquier app y lo manejas desde aquí.")
    }
}
