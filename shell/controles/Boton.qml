// SPDX-License-Identifier: GPL-3.0-or-later
// Botones (03 §8.1): principal (acento → acento2 a 135°), secundario (tinte a 0.06) y
// peligro (error → error con 60 % de blanco). Desactivado: 0.45 de opacidad y sin sombra.
import QtQuick
import qs.comun
import QtQuick.Effects

Item {
    id: b
    property string texto
    property string icono
    property string tipo: "principal"      // principal · secundario · peligro
    property bool mini: false
    property bool simEncima: false
    property bool simPulsado: false
    property bool simFoco: false
    signal pulsado()

    readonly property bool encima: (zona.containsMouse || simEncima) && enabled
    readonly property bool abajo: (zona.pressed || simPulsado) && enabled
    readonly property bool lleno: tipo !== "secundario"
    readonly property color base: tipo === "peligro" ? Tema.error : Tema.acento
    readonly property color fin: tipo === "peligro" ? Tema.mezcla(Tema.error, Tema.blanco, 0.6) : Tema.acento2

    activeFocusOnTab: true
    implicitHeight: mini ? Tema.datos.botones.alto_mini : Tema.datos.botones.alto
    implicitWidth: Math.max(implicitHeight * 2, fila.implicitWidth + (mini ? 24 : 36))
    opacity: enabled ? 1 : 0.45
    scale: abajo ? (Tema.modoSereno ? 0.94 : 0.96) : (encima ? (Tema.modoSereno ? 1.03 : 1.015) : 1)
    Behavior on scale { Mov { clave: b.abajo ? "pulsar" : "hover"; curvaNombre: b.abajo ? "calma" : (Tema.modoSereno ? "suave" : "calma") } }

    Loader {   // sombra 0 4 16 de acento a 0.38 (solo en los llenos: los secundarios no la crean)
        anchors.fill: fondo
        active: b.lleno && b.enabled && Tema.conEfectos
        sourceComponent: MultiEffect {
            source: fondo
            shadowEnabled: true
            shadowColor: Tema.alfa(b.base, (b.encima ? 0.55 : 0.38) * Tema.luz)
            Behavior on shadowColor { MovColor { clave: "hover" } }
            shadowBlur: 0.5
            shadowVerticalOffset: 4
            shadowHorizontalOffset: 0
        }
    }
    Relleno {
        id: fondo
        anchors.fill: parent
        visible: b.lleno
        desde: b.base
        hasta: b.fin
        borde: Tema.alfa(Tema.tinte, 0.30)
        grosor: 1
    }
    Rectangle {   // brillo con el puntero, sobre el degradado
        anchors.fill: parent
        radius: height / 2
        visible: b.lleno
        color: Tema.alfa(Tema.tinte, b.abajo ? 0.04 : (b.encima ? 0.12 : 0))
        Behavior on color { MovColor { clave: "hover" } }
    }
    Rectangle {   // secundario
        anchors.fill: parent
        radius: height / 2
        visible: !b.lleno
        color: Tema.alfa(Tema.tinte, b.encima ? 0.12 : 0.06)
        border.width: 1
        border.color: Tema.alfa(Tema.tinte, b.encima ? 0.24 : 0.13)
        Behavior on color { MovColor { clave: "hover" } }
        Behavior on border.color { MovColor { clave: "hover" } }
    }
    Rectangle {   // filo interior blanco a 0.30
        visible: b.lleno
        x: height * 0.45; y: 1
        width: parent.width - 2 * x; height: 1
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop { position: 0; color: "transparent" }
            GradientStop { position: 0.5; color: Tema.alfa(Tema.blanco, 0.30) }
            GradientStop { position: 1; color: "transparent" }
        }
    }
    Row {
        id: fila
        anchors.centerIn: parent
        spacing: 8
        Icono {
            visible: b.icono !== ""
            anchors.verticalCenter: parent.verticalCenter
            nombre: b.icono
            lado: b.mini ? 14 : 16
            color: b.lleno ? Tema.sobreAcento : Tema.textoFuerte
        }
        Texto {
            visible: b.texto !== ""
            anchors.verticalCenter: parent.verticalCenter
            text: b.texto
            estilo: "control"
            font.weight: 600
            color: b.lleno ? Tema.sobreAcento : Tema.textoFuerte
        }
    }
    Onda {
        id: onda
        radio: b.height / 2
        color: b.lleno ? Tema.blanco : Tema.brilloFin
        fuerza: b.lleno ? 0.24 : 0.20
    }
    AnilloFoco { mostrar: b.activeFocus || b.simFoco }
    MouseArea {
        id: zona
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onClicked: ev => { onda.lanzar(ev.x, ev.y); b.pulsado() }
    }
    Keys.onReturnPressed: { onda.lanzar(); b.pulsado() }
    Keys.onSpacePressed: { onda.lanzar(); b.pulsado() }
}
