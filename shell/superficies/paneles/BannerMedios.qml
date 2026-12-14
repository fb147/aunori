// SPDX-License-Identifier: GPL-3.0-or-later
// Banner de medios (05 §3): carátula de 160 con un reflejo de su color detrás; título, artista y
// álbum; barra de progreso que se arrastra, con tiempo transcurrido y total; anterior,
// reproducir/pausar y siguiente; aleatorio y repetir si el reproductor los ofrece; volumen de la app;
// chips para elegir reproductor si hay varios; «Ir a la ventana». La posición la calcula MPRIS
// desde la última señal: el temporizador solo la vuelve a pintar mientras suena.
import QtQuick
import QtQuick.Effects
import Quickshell.Services.Mpris
import qs.comun
import qs.controles

Column {
    id: b
    readonly property var p: Medios.activo
    readonly property bool hay: Medios.hay
    spacing: 14

    Timer { interval: 1000; repeat: true; running: b.visible && Medios.sonando; onTriggered: if (b.p) b.p.positionChanged() }

    Texto { visible: !b.hay; text: Idioma.t("No hay nada reproduciéndose."); estilo: "base"; color: Tema.textoSecundario }

    Item {
        visible: b.hay
        width: b.width; height: 170
        Image {   // el reflejo: la misma carátula, grande y desenfocada
            id: reflejo
            anchors.centerIn: caratula; width: 220; height: 220
            source: b.p ? b.p.trackArtUrl : ""; fillMode: Image.PreserveAspectCrop; asynchronous: true
            opacity: 0.55; visible: false
        }
        MultiEffect { anchors.fill: reflejo; source: reflejo; blurEnabled: true; blur: 1; blurMax: 64; opacity: 0.6 * Tema.luz + 0.2 }
        Rectangle {
            id: caratula
            anchors.horizontalCenter: parent.horizontalCenter
            width: 160; height: 160; radius: 16; clip: true
            color: Tema.alfa(Tema.acento, 0.3)
            scale: b.p && b.p.isPlaying ? 1 : 0.93
            Behavior on scale { Mov { clave: "paneles"; curvaNombre: "entra" } }
            Image { anchors.fill: parent; source: b.p ? b.p.trackArtUrl : ""; fillMode: Image.PreserveAspectCrop; asynchronous: true }
            Icono { anchors.centerIn: parent; visible: !b.p || !b.p.trackArtUrl; nombre: "musica"; lado: 48 }
            Rectangle {
                x: 12; y: 1; width: parent.width - 24; height: 1
                gradient: Gradient { orientation: Gradient.Horizontal
                    GradientStop { position: 0; color: "transparent" }
                    GradientStop { position: 0.5; color: Tema.alfa(Tema.especular, 0.45 * Tema.luz) }
                    GradientStop { position: 1; color: "transparent" } }
            }
        }
    }

    Column {
        visible: b.hay
        width: b.width; spacing: 2
        Texto { width: parent.width; horizontalAlignment: Text.AlignHCenter; elide: Text.ElideRight
                text: b.p ? (b.p.trackTitle || Medios.nombre(b.p)) : ""; estilo: "titulo_panel"; color: Tema.textoFuerte }
        Texto { width: parent.width; horizontalAlignment: Text.AlignHCenter; elide: Text.ElideRight
                text: b.p ? [b.p.trackArtist, b.p.trackAlbum].filter(x => x).join(" · ") : ""; estilo: "base"; color: Tema.textoSecundario }
    }

    // Progreso: pista de 8 px con relleno en degradado; se arrastra si el reproductor lo permite
    Column {
        visible: b.hay && b.p.lengthSupported && b.p.length > 0
        width: b.width; spacing: 4
        Item {
            width: parent.width; height: 16
            Rectangle {
                id: pista
                anchors.verticalCenter: parent.verticalCenter
                width: parent.width; height: 8; radius: 4
                color: Tema.alfa(Tema.tinte, 0.10)
                Rectangle {
                    id: progresoRelleno
                    width: b.p && b.p.length > 0 ? pista.width * Math.min(1, (arrastre.pressed ? arrastre.valor : b.p.position) / b.p.length) : 0
                    Behavior on width { enabled: !arrastre.pressed; Mov { clave: "hover" } }
                    height: parent.height; radius: 4
                    gradient: Gradient { orientation: Gradient.Horizontal
                        GradientStop { position: 0; color: Tema.acento } GradientStop { position: 1; color: Tema.acento2 } }
                }
            }
            Rectangle {
                x: Math.max(0, Math.min(parent.width - width, progresoRelleno.width - width / 2))
                anchors.verticalCenter: parent.verticalCenter
                width: 12; height: 12; radius: 6; color: Tema.sobreAcento
                border.width: 2; border.color: Tema.acento2
                scale: arrastre.pressed || (arrastre.containsMouse && arrastre.enabled) ? 1 : 0
                Behavior on scale { Mov { clave: "hover"; curvaNombre: "entra" } }
            }
            MouseArea {
                id: arrastre
                property real valor: 0
                anchors.fill: parent
                hoverEnabled: true
                enabled: !!b.p && b.p.canSeek
                cursorShape: enabled ? Qt.PointingHandCursor : Qt.ArrowCursor
                function aValor(x) { return Math.max(0, Math.min(1, x / width)) * b.p.length }
                onPressed: ev => valor = aValor(ev.x)
                onPositionChanged: ev => { if (pressed) valor = aValor(ev.x) }
                onReleased: b.p.position = valor
            }
        }
        Item {
            width: parent.width; height: 16
            Texto { text: Medios.tiempo(b.p ? (arrastre.pressed ? arrastre.valor : b.p.position) : 0); estilo: "meta"; tabular: true; color: Tema.textoSecundario }
            Texto { anchors.right: parent.right; text: Medios.tiempo(b.p ? b.p.length : 0); estilo: "meta"; tabular: true; color: Tema.textoSecundario }
        }
    }

    Row {
        visible: b.hay
        anchors.horizontalCenter: parent.horizontalCenter
        spacing: 8
        BotonBarraPanel { icono: "aleatorio"; visible: b.p && b.p.shuffleSupported; opacity: b.p && b.p.shuffle ? 1 : 0.45
                          onPulsado: b.p.shuffle = !b.p.shuffle }
        BotonBarraPanel { icono: "anterior"; opacity: b.p && b.p.canGoPrevious ? 1 : 0.35; onPulsado: if (b.p.canGoPrevious) b.p.previous() }
        Item {
            width: 52; height: 52
            Rectangle {
                anchors.centerIn: parent; width: 62; height: 62; radius: 31
                color: Tema.alfa(Tema.acento, (zp.containsMouse || (b.p && b.p.isPlaying)) && Tema.conEfectos ? 0.22 : 0)
                Behavior on color { MovColor { clave: "hover" } }
            }
            Rectangle {
                anchors.fill: parent; radius: 26
                gradient: Gradient { GradientStop { position: 0; color: Tema.acento } GradientStop { position: 1; color: Tema.acento2 } }
                scale: zp.pressed ? 0.94 : (zp.containsMouse ? 1.05 : 1)
                Behavior on scale { Mov { clave: zp.pressed ? "pulsar" : "hover"; curvaNombre: "entra" } }
                Icono { anchors.centerIn: parent; nombre: b.p && b.p.isPlaying ? "pausa" : "reproducir"; lado: 22; color: Tema.sobreAcento }
                MouseArea { id: zp; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                            onClicked: if (b.p && b.p.canTogglePlaying) b.p.togglePlaying() }
            }
        }
        BotonBarraPanel { icono: "siguiente"; opacity: b.p && b.p.canGoNext ? 1 : 0.35; onPulsado: if (b.p.canGoNext) b.p.next() }
        Item {
            visible: b.p && b.p.loopSupported
            width: btnRep.width; height: btnRep.height
            BotonBarraPanel { id: btnRep; icono: "repetir"
                              opacity: b.p && b.p.loopState === MprisLoopState.None ? 0.45 : 1
                              onPulsado: b.p.loopState = b.p.loopState === MprisLoopState.None ? MprisLoopState.Playlist
                                                       : b.p.loopState === MprisLoopState.Playlist ? MprisLoopState.Track : MprisLoopState.None }
            Rectangle {
                visible: b.p && b.p.loopState === MprisLoopState.Track
                x: parent.width - 13; y: 1; width: 13; height: 13; radius: 6.5
                color: Tema.acento
                Texto { anchors.centerIn: parent; text: "1"; estilo: "tecla"; font.weight: 700; color: Tema.sobreAcento }
            }
        }
    }

    Deslizador {
        visible: b.hay && b.p.volumeSupported
        width: b.width; tipo: "volumen"
        valor: b.p ? b.p.volume * 100 : 0
        formato: v => Medios.nombre(b.p) + " · " + Math.round(v) + " %"
        onCambiado: v => { if (b.p) b.p.volume = v / 100 }
    }

    Flow {
        visible: Medios.lista.length > 1
        width: b.width; spacing: 6
        Repeater {
            model: Medios.lista
            Chip { required property var modelData; texto: Medios.nombre(modelData); elegido: modelData === b.p
                   onPulsado: Medios.elegido = modelData }
        }
    }

    Boton { visible: b.hay; anchors.horizontalCenter: parent.horizontalCenter; tipo: "secundario"; icono: "ventana"; texto: Idioma.t("Ir a la ventana")
            onPulsado: { Medios.irVentana(b.p); Estado.panel = null } }
}
