// SPDX-License-Identifier: GPL-3.0-or-later
// Base de cada página de Ajustes: título, una línea que la explica y sus grupos.
import QtQuick
import qs.comun

Column {
    id: p
    property var aj: null
    property string titulo
    property string explica
    readonly property var est: aj ? aj.est : ({})
    function hacer(args, fila, cuenta) { if (aj) aj.hacer(args, fila, cuenta) }
    spacing: 16
    Column {
        width: parent.width; spacing: 4
        Texto { text: p.titulo; estilo: "titulo_vacio"; color: Tema.textoFuerte }
        Texto { visible: p.explica !== ""; width: parent.width; wrapMode: Text.WordWrap; text: p.explica; estilo: "base"; color: Tema.textoSecundario }
    }
}
