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
    // al abrir, el estado aparece ya en su sitio; solo se anima lo que cambia después (04 §1.8)
    property bool _asentado: false
    Timer { running: !c._asentado; interval: Tema.espera("asentar"); onTriggered: c._asentado = true }
    function alternar() {
        marcada = !marcada
        if (marcada && Tema.conEfectos && !Tema.reducido) chispasC.rafaga(25, 25, 9, "punta")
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
            Toque { id: toque; pulsado: zona.pressed; hundir: 0.90 }   // el toque de Aunori: se hunde y sube con un rebote medido (04 §1.8)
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
                Behavior on opacity { enabled: c._asentado; Mov { clave: "interruptor"; curvaNombre: "entra" } }
            }
            Icono {
                anchors.centerIn: parent; nombre: "hecho"; lado: 14; color: Tema.sobreAcento
                opacity: c.marcada ? 1 : 0
                scale: c.marcada ? 1 : 0.8
                Behavior on opacity { enabled: c._asentado; Mov { clave: "interruptor"; curvaNombre: "entra" } }
                Behavior on scale { enabled: c._asentado; Mov { clave: "interruptor"; curvaNombre: "rebote" } }
            }
            AnilloFoco { radio: 7; mostrar: c.activeFocus }
        }
        Texto { text: c.texto; estilo: "meta"; color: Tema.textoSecundario; anchors.verticalCenter: parent.verticalCenter }
    }
    MouseArea { id: zona; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: c.alternar() }
}
