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
    // el error de lo que no pasa por la cola (elegir un archivo, que espera a la persona): en su fila, como los demás
    function ponerError(fila, texto) {
        if (!aj) return
        const er = Object.assign({}, aj.errores)
        if (texto) er[fila] = texto; else delete er[fila]
        aj.errores = er
    }
    // «hoy a las 14:32», «ayer a las 9:10», «12 dic 2026 · 14:32»
    function hace(iso) {
        if (!iso) return Idioma.t("nunca")
        const d = new Date(iso)
        if (isNaN(d.getTime())) return iso
        const m = Math.round((Date.now() - d.getTime()) / 60000), ayer = new Date()
        if (m >= 0 && m < 1) return Idioma.t("hace un momento")
        if (m >= 0 && m < 60) return Idioma.t("hace {n} min", { n: m })
        if (d.toDateString() === ayer.toDateString()) return Idioma.t("hoy a las {hora}", { hora: Tema.hora(d) })
        ayer.setDate(ayer.getDate() - 1)
        if (d.toDateString() === ayer.toDateString()) return Idioma.t("ayer a las {hora}", { hora: Tema.hora(d) })
        return Idioma.locale.toString(d, "d MMM yyyy") + " · " + Tema.hora(d)
    }
    function tam(b) {
        b = Number(b || 0)
        if (b < 1024) return b + " B"
        if (b < 1048576) return Math.round(b / 1024) + " KB"
        if (b < 1073741824) return Idioma.num(b / 1048576, b < 10485760 ? 1 : 0) + " MB"
        return Idioma.num(b / 1073741824, b < 10737418240 ? 1 : 0) + " GB"
    }
    spacing: 16
    Column {
        width: parent.width; spacing: 4
        Texto { text: p.titulo; estilo: "titulo_vacio"; color: Tema.textoFuerte }
        Texto { visible: p.explica !== ""; width: parent.width; wrapMode: Text.WordWrap; text: p.explica; estilo: "base"; color: Tema.textoSecundario }
    }
}
