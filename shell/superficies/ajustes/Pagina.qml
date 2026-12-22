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
    // cómo se llama un módulo para la persona, y si está puesto (motor/aunori/modulos.py)
    function modulo(id) { return (est.modulos || []).find(m => m.id === id) || null }
    function falta(id) { const m = modulo(id); return m && !m.puesto ? id : "" }     // «» si ya está: lo que falle es otra cosa
    function moduloNombre(id) { const m = modulo(id); return m ? "«" + m.nombre + "»" : id }
    function hacer(args, fila, cuenta) { if (aj) aj.hacer(args, fila, cuenta) }
    spacing: 16
    Column {
        width: parent.width; spacing: 4
        Texto { text: p.titulo; estilo: "titulo_vacio"; color: Tema.textoFuerte }
        Texto { visible: p.explica !== ""; width: parent.width; wrapMode: Text.WordWrap; text: p.explica; estilo: "base"; color: Tema.textoSecundario }
    }
}
