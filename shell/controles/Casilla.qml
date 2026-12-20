// SPDX-License-Identifier: GPL-3.0-or-later
// Casilla para marcar (03 §8.3): cuadro de 18 px con su texto; marcada, el cuadro toma el
// degradado principal y muestra la palomita. Se marca con clic en el cuadro o en el texto, o con Espacio.
import QtQuick
import qs.comun

Item {
    id: c
    property bool marcada: false
    property string texto: ""
    signal cambiada(bool valor)
    implicitWidth: fila.implicitWidth; implicitHeight: Math.max(22, fila.implicitHeight)
    activeFocusOnTab: true
    opacity: enabled ? 1 : 0.45
    function alternar() {
        marcada = !marcada
        if (marcada && Tema.conEfectos && !Tema.reducido) { chispasC.rafaga(25, 25, 9, "punta"); ondaC.restart() }
        cambiada(marcada)
    }
    Keys.onSpacePressed: alternar()

    Row {
        id: fila
        anchors.verticalCenter: parent.verticalCenter
        spacing: 8
        Item {
            width: 18; height: 18
            anchors.verticalCenter: parent.verticalCenter
            scale: zona.pressed ? 0.90 : 1
            Behavior on scale { Mov { clave: "pulsar" } }
            Rectangle {
                id: aroC
                anchors.centerIn: parent; width: 18; height: 18; radius: 6
                color: "transparent"; border.width: 1.5; border.color: Tema.brilloFin
                opacity: 0; visible: opacity > 0.01
            }
            ParallelAnimation {
                id: ondaC
                NumberAnimation { target: aroC; property: "scale"; from: 0.85; to: 2.15; duration: Tema.tiempo("onda"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
                NumberAnimation { target: aroC; property: "opacity"; from: 0.88; to: 0; duration: Tema.tiempo("onda"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
            }
            Particulas { id: chispasC; x: -16; y: -16; width: 50; height: 50; z: 10 }
            Rectangle {
                anchors.fill: parent; radius: 5
                color: Tema.alfa(Tema.tinte, zona.containsMouse ? 0.16 : 0.10)
                border.width: 1; border.color: Tema.alfa(Tema.bordeVidrio, zona.containsMouse ? 0.40 : 0.26)
                Behavior on color { MovColor { clave: "hover" } }
                Behavior on border.color { MovColor { clave: "hover" } }
            }
            Relleno {
                anchors.fill: parent; radio: 5
                desde: Tema.acento; hasta: Tema.acento2
                borde: Tema.alfa(Tema.tinte, 0.30); grosor: 1
                opacity: c.marcada ? 1 : 0
                Behavior on opacity { Mov { clave: "interruptor"; curvaNombre: "entra" } }
            }
            Icono {
                anchors.centerIn: parent; nombre: "hecho"; lado: 14; color: Tema.sobreAcento
                opacity: c.marcada ? 1 : 0
                scale: c.marcada ? 1 : 0.6
                Behavior on opacity { Mov { clave: "interruptor"; curvaNombre: "entra" } }
                Behavior on scale { Mov { clave: "interruptor"; curvaNombre: "entra" } }
            }
            AnilloFoco { radio: 7; mostrar: c.activeFocus }
        }
        Texto { text: c.texto; estilo: "meta"; color: Tema.textoSecundario; anchors.verticalCenter: parent.verticalCenter }
    }
    MouseArea { id: zona; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: c.alternar() }
}
