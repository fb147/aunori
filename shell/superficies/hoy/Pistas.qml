// SPDX-License-Identifier: GPL-3.0-or-later
// Abajo en «¿Qué haremos hoy?» (05 §19): las teclas, al centro, y en la esquina «Sesión de respaldo», que la
// abre; sin ella, «Plasma» si está instalado (cierra la sesión y se elige en la pantalla de entrada).
import QtQuick
import qs.comun
import qs.controles

Item {
    id: p
    property var hoy: null
    anchors.fill: parent
    readonly property bool menu: Llegada.fase === "submenu"
    property real a: 0
    opacity: a
    SequentialAnimation {
        id: an
        PropertyAction { target: p; property: "a"; value: 0 }
        PauseAnimation { duration: Llegada.ms("meta_pausa") }
        NumberAnimation { target: p; property: "a"; to: 1; duration: Llegada.ms("pistas"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
    }
    Connections { target: p.hoy; function onArranco() { an.restart() } }
    Component.onCompleted: if (Llegada.fase === "llegada") an.restart(); else a = 1

    Row {
        anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: 28 }
        spacing: 16
        Row { spacing: 4
            Tecla { texto: "←" } Tecla { texto: "→" }
            Texto { anchors.verticalCenter: parent.verticalCenter; leftPadding: 2; estilo: "meta"; color: Tema.textoTenue; text: Idioma.t("elegir") } }
        Row { spacing: 4
            Tecla { texto: "Enter" }
            Texto { anchors.verticalCenter: parent.verticalCenter; leftPadding: 2; estilo: "meta"; color: Tema.textoTenue; text: p.menu ? Idioma.t("entrar") : Idioma.t("abrir") } }
        Row { spacing: 4; visible: !p.menu && !!p.hoy && p.hoy.lista.length > 1
            Tecla { texto: "1" }
            Texto { anchors.verticalCenter: parent.verticalCenter; estilo: "meta"; color: Tema.textoTenue; text: "–" }
            Tecla { texto: String(Math.min(9, p.hoy ? p.hoy.lista.length : 1)) }
            Texto { anchors.verticalCenter: parent.verticalCenter; leftPadding: 2; estilo: "meta"; color: Tema.textoTenue; text: Idioma.t("directo") } }
        Row { spacing: 4; visible: p.menu
            Tecla { texto: "Esc" }
            Texto { anchors.verticalCenter: parent.verticalCenter; leftPadding: 2; estilo: "meta"; color: Tema.textoTenue; text: Idioma.t("volver") } }
    }

    Rectangle {
        visible: Llegada.hayRespaldo || Llegada.hayPlasma
        anchors { right: parent.right; bottom: parent.bottom; rightMargin: 24; bottomMargin: 22 }
        width: otra.implicitWidth + 26; height: otra.implicitHeight + 14; radius: height / 2
        color: Tema.alfa(Tema.tinte, zona.containsMouse ? 0.06 : 0)
        border.width: 1; border.color: Tema.alfa(Tema.bordeVidrio, zona.containsMouse ? 0.4 : 0)
        Behavior on color { ColorAnimation { duration: Tema.tiempo("hover") } }
        Row {
            id: otra
            anchors.centerIn: parent
            spacing: 8
            Icono { anchors.verticalCenter: parent.verticalCenter; nombre: "salir"; lado: 15; color: zona.containsMouse ? Tema.texto : Tema.textoTenue }
            Texto { anchors.verticalCenter: parent.verticalCenter; estilo: "meta"; color: zona.containsMouse ? Tema.texto : Tema.textoTenue; text: Llegada.hayRespaldo ? Idioma.t("Sesión de respaldo") : "Plasma" }
        }
        MouseArea { id: zona; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: Llegada.aOtra() }
    }
}
