// SPDX-License-Identifier: GPL-3.0-or-later
import QtQuick
import QtQuick.Layouts
import qs.comun

Vidrio {
    id: s
    property string titulo
    property string nota
    default property alias cuerpo: col.data
    radio: Tema.radios.panel
    implicitHeight: cab.implicitHeight + col.implicitHeight + 52
    Column {
        id: cab
        x: 22; y: 18
        spacing: 2
        Texto { text: s.titulo; estilo: "titulo_panel"; color: Tema.textoFuerte }
        Texto { visible: s.nota !== ""; text: s.nota; estilo: "meta"; color: Tema.textoSecundario }
    }
    ColumnLayout {
        id: col
        x: 22; y: cab.y + cab.implicitHeight + 14
        width: s.width - 44
        spacing: 14
    }
}
