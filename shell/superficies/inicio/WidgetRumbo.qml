// SPDX-License-Identifier: GPL-3.0-or-later
// Hacia dónde va un proyecto (12 §11.3): qué va a existir cuando termine, la meta de ahora y con qué se sigue.
// Solo se ve: las metas se cambian en Aunori web, y un toque la abre ahí.
import QtQuick
import qs.comun
import qs.controles

Column {
    id: w
    property var elemento: null
    readonly property var p: Rumbo.deProyecto(elemento) || ({})
    readonly property var meta: p.meta || null
    spacing: 12

    Texto { visible: !!w.p.objetivo; width: w.width; wrapMode: Text.WordWrap; maximumLineCount: 4; elide: Text.ElideRight
            text: w.p.objetivo || ""; estilo: "base"; color: Tema.textoFuerte }

    Column {
        visible: (w.p.total || 0) > 0
        width: w.width; spacing: 8
        Row {   // un tramo por meta: las cumplidas, llenas; la de ahora, a la mitad de luz
            width: parent.width; spacing: 5
            Repeater {
                model: Math.min(12, w.p.total || 0)
                Rectangle {
                    required property int index
                    readonly property bool ya: index < (w.p.hechas || 0)
                    width: (w.width - 5 * (Math.min(12, w.p.total) - 1)) / Math.min(12, w.p.total); height: 6; radius: 3
                    color: ya ? Tema.acento : index === w.p.hechas ? Tema.alfa(Tema.acento, 0.42) : Tema.alfa(Tema.tinte, 0.12)
                    Behavior on color { MovColor { clave: "hover" } }
                }
            }
        }
        Texto { visible: !w.meta; width: parent.width; wrapMode: Text.WordWrap; estilo: "base"; color: Tema.texto; text: Idioma.t("Cumpliste todas sus metas.") }
        Column {
            visible: !!w.meta
            width: parent.width; spacing: 2
            Texto { text: w.meta ? Idioma.t("Meta {n} de {total}", { n: (w.p.hechas || 0) + 1, total: w.p.total }) + (w.meta.fecha ? " · " + Rumbo.cuando(w.meta.fecha) : "") : ""; estilo: "meta"; color: Tema.textoSecundario }
            Texto { width: parent.width; wrapMode: Text.WordWrap; maximumLineCount: 3; elide: Text.ElideRight; text: w.meta ? w.meta.texto : ""; estilo: "control"; font.weight: 700; color: Tema.textoVivo }
        }
    }

    Column {
        visible: !!w.p.sigue
        width: w.width; spacing: 2
        Texto { text: Idioma.t("Sigue"); estilo: "meta"; color: Tema.textoSecundario }
        Texto { width: parent.width; wrapMode: Text.WordWrap; maximumLineCount: 3; elide: Text.ElideRight; text: w.p.sigue || ""; estilo: "control"; color: Tema.textoFuerte }
    }
    Boton { mini: true; tipo: "secundario"; texto: Idioma.t("Abrir en Aunori web"); onPulsado: Rumbo.abrir("proyecto", w.p.ficha) }
}
