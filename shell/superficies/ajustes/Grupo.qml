// SPDX-License-Identifier: GPL-3.0-or-later
// Un grupo de filas con su título, sobre un vidrio tenue (03 §8).
import QtQuick
import qs.comun

Column {
    id: g
    property string titulo
    default property alias filas: cuerpo.data
    width: parent ? parent.width : 600
    spacing: 6
    Texto { visible: g.titulo !== ""; text: g.titulo; estilo: "meta"; font.weight: 700; color: Tema.textoSecundario; leftPadding: 6 }
    Rectangle {
        width: parent.width; height: cuerpo.implicitHeight + 8; radius: 18
        color: Tema.alfa(Tema.tinte, Tema.contraste ? 0.12 : 0.06)
        border.width: 1; border.color: Tema.alfa(Tema.contraste ? Tema.textoFuerte : Tema.tinte, Tema.contraste ? 0.35 : 0.10)
        Column { id: cuerpo; x: 0; y: 4; width: parent.width }
    }
}
