// SPDX-License-Identifier: GPL-3.0-or-later
// Estado vacío (03 §8.9): nunca texto suelto. Tarjeta de vidrio con ícono en degradado (caja de
// 64, radio 20), título de 21 px, una línea que explica y de 1 a 3 botones (el primero, principal).
import QtQuick
import qs.comun
import QtQuick.Layouts

Vidrio {
    id: v
    property string icono: "estrella"
    property string titulo
    property string explica
    property var botones: []          // textos; el primero es el principal
    signal pulsado(int i)
    elevado: true
    implicitWidth: 340
    implicitHeight: col.implicitHeight + 56

    ColumnLayout {
        id: col
        anchors.centerIn: parent
        width: parent.width - 56
        spacing: 12
        Item {
            Layout.alignment: Qt.AlignHCenter
            implicitWidth: 64; implicitHeight: 64
            Relleno { anchors.fill: parent; radio: 20; desde: Tema.alfa(Tema.acento, 0.28); hasta: Tema.alfa(Tema.acento2, 0.14); borde: Tema.alfa(Tema.tinte, 0.16); grosor: 1 }
            Icono { anchors.centerIn: parent; nombre: v.icono; lado: 30; resplandor: true }
        }
        Texto { Layout.alignment: Qt.AlignHCenter; text: v.titulo; estilo: "titulo_vacio"; color: Tema.textoFuerte }
        Texto {
            Layout.fillWidth: true
            text: v.explica
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            color: Tema.textoSecundario
        }
        Row {
            Layout.alignment: Qt.AlignHCenter
            Layout.topMargin: 4
            spacing: 8
            Repeater {
                model: v.botones
                Boton { required property string modelData; required property int index
                        texto: modelData; tipo: index === 0 ? "principal" : "secundario"; onPulsado: v.pulsado(index) }
            }
        }
    }
}
