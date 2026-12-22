// SPDX-License-Identifier: GPL-3.0-or-later
// Lo que suena, en el bloqueo: carátula, título y artista, y pausar o cambiar de canción sin entrar.
import QtQuick
import QtQuick.Effects
import qs.comun
import qs.superficies.paneles

Item {
    id: r
    readonly property var p: Medios.activo
    implicitHeight: 72

    Item {
        id: caratula
        x: 12; anchors.verticalCenter: parent.verticalCenter
        width: 48; height: 48
        Rectangle { id: forma; anchors.fill: parent; radius: 14; visible: false; layer.enabled: true }
        Rectangle { anchors.fill: parent; radius: 14; color: Tema.alfa(Tema.acento, 0.24) }
        Icono { anchors.centerIn: parent; nombre: "musica"; lado: 22; visible: arte.status !== Image.Ready }
        Image { id: arte; anchors.fill: parent; source: r.p ? r.p.trackArtUrl : ""; sourceSize: Qt.size(128, 128)
                fillMode: Image.PreserveAspectCrop; asynchronous: true; visible: false }
        MultiEffect { anchors.fill: parent; source: arte; visible: arte.status === Image.Ready
                      maskEnabled: true; maskSource: forma; maskThresholdMin: 0.5; maskSpreadAtMin: 1 }
    }
    Column {
        anchors { left: caratula.right; leftMargin: 14; right: botones.left; rightMargin: 10; verticalCenter: parent.verticalCenter }
        spacing: 1
        Texto { width: parent.width; elide: Text.ElideRight; text: r.p ? (r.p.trackTitle || Medios.nombre(r.p)) : ""; estilo: "control"; font.weight: 700; color: Tema.textoFuerte }
        Texto { width: parent.width; elide: Text.ElideRight; visible: text !== ""; text: r.p ? r.p.trackArtist || "" : ""; estilo: "meta"; color: Tema.texto }
    }
    Row {
        id: botones
        anchors { right: parent.right; rightMargin: 14; verticalCenter: parent.verticalCenter }
        spacing: 4
        BotonBarraPanel { icono: "anterior"; visible: !!r.p && r.p.canGoPrevious; onPulsado: r.p.previous() }
        BotonBarraPanel { icono: Medios.sonando ? "pausa" : "reproducir"; visible: !!r.p && r.p.canTogglePlaying; onPulsado: r.p.togglePlaying() }
        BotonBarraPanel { icono: "siguiente"; visible: !!r.p && r.p.canGoNext; onPulsado: r.p.next() }
    }
}
