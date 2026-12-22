// SPDX-License-Identifier: GPL-3.0-or-later
// Miniatura de un estilo de la pantalla de bloqueo (05 §17): la de verdad, con el fondo y la hora de ahora, quieta y a
// escala. Se elige tocándola.
import QtQuick
import Quickshell.Widgets
import qs.comun
import qs.superficies.bloqueo

Item {
    id: m
    property string forma: "clasico"
    property string nombre: ""
    property string detalle: ""
    property bool elegido: false
    signal pulsado()
    activeFocusOnTab: true
    Keys.onReturnPressed: m.pulsado()
    Keys.onEnterPressed: m.pulsado()
    Keys.onSpacePressed: m.pulsado()
    implicitWidth: 200
    implicitHeight: tarjeta.height + 8 + textos.implicitHeight + 2
    height: implicitHeight

    QtObject {   // nunca llega a PAM: solo da forma a la tarjeta
        id: quieta
        property string texto: ""
        property string estado: m.forma === "minimo" ? "" : "quieta"
        property string mensaje: ""
        property string pantalla: ""
        property bool dormida: false
        readonly property bool recien: false
        signal fallo()
        function despertar() { }
        function enviar() { }
    }
    Item {
        id: tarjeta
        width: parent.width; height: Math.round(width * 0.625)
        scale: z.pressed ? 0.96 : (z.containsMouse ? 1.03 : 1)
        Behavior on scale { Mov { clave: z.pressed ? "pulsar" : "hover"; curvaNombre: z.pressed ? "calma" : "rebote" } }
        ClippingRectangle {
            anchors.fill: parent; radius: 16
            color: Tema.fondo
            Bloqueo { width: 1280; height: 800; scale: tarjeta.width / 1280; transformOrigin: Item.TopLeft; clave: quieta; pantalla: ""; muestra: true; formaFija: m.forma }
        }
        Rectangle {
            anchors.fill: parent; radius: 16; color: "transparent"
            border.width: m.elegido ? 2 : 1
            border.color: m.elegido ? Tema.acento : Tema.alfa(Tema.bordeVidrio, z.containsMouse ? 0.35 : 0.16)
            Behavior on border.color { MovColor { clave: "hover" } }
        }
        AnilloFoco { radio: 14; mostrar: m.activeFocus; anchors.margins: 2 }
    }
    Column {
        id: textos
        anchors { top: tarjeta.bottom; topMargin: 8 }
        width: parent.width; spacing: 2
        Texto { width: parent.width; elide: Text.ElideRight; text: (m.elegido ? "● " : "") + m.nombre; estilo: "control"; font.weight: 700; color: Tema.textoFuerte }
        Texto { width: parent.width; wrapMode: Text.WordWrap; maximumLineCount: 2; elide: Text.ElideRight; text: m.detalle; estilo: "meta"; color: Tema.textoSecundario }
    }
    MouseArea { id: z; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: m.pulsado() }
}
