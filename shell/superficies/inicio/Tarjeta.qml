// SPDX-License-Identifier: GPL-3.0-or-later
// Un widget de Inicio (05 §10): vidrio de 340 px con su título y su contenido.
import QtQuick
import qs.comun

Vidrio {
    id: t
    property string titulo
    property string icono
    default property alias contenido: cuerpo.data
    width: 340
    height: cuerpo.childrenRect.height + 62
    radio: 22
    flotante: true

    Row {
        x: 18; y: 16; spacing: 8
        Icono { visible: t.icono !== ""; nombre: t.icono; lado: 16; anchors.verticalCenter: parent.verticalCenter }
        Texto { text: t.titulo; estilo: "control"; font.weight: 700; color: Tema.textoFuerte; anchors.verticalCenter: parent.verticalCenter }
    }
    Item {
        id: cuerpo
        x: 18; y: 46
        width: t.width - 36
        height: childrenRect.height
    }
}
