// SPDX-License-Identifier: GPL-3.0-or-later
// Promedios (09 §2.4): en el Inicio del entorno, el general y el de cada elemento con calificaciones; en el de un elemento,
// el suyo, sus calificaciones y la fila para agregar una. Leen elementos.json.
import QtQuick
import qs.comun
import qs.controles

Column {
    id: w
    property string tipo            // promedio · promedios
    property int entorno: 1
    property var elemento: null     // el del Inicio de un elemento; null en el del entorno
    spacing: 8
    readonly property var modelo: Estado.modelo(Estado.entorno(entorno).plantilla)
    readonly property var suyos: elemento ? [elemento] : Estado.elementosDe(entorno)
    readonly property real escalaMax: {
        const todas = suyos.reduce((acc, el) => acc.concat(el.calificaciones || []), [])
        return todas.some(c => c.valor > 10) ? 100 : 10
    }
    // ── Promedios ──
    function promedio(x) {
        const c = (x && x.calificaciones) || []
        return c.length ? c.reduce((s, y) => s + y.valor, 0) / c.length : -1
    }
    function texto(p) { return p < 0 ? "—" : (Math.round(p * 10) / 10).toString() }

    // ── Promedio de un elemento: el número grande y sus calificaciones ──
    Row {
        visible: w.tipo === "promedio" && !!w.elemento
        spacing: 16
        Texto { text: w.texto(w.promedio(w.elemento)); estilo: "saludo"; color: Tema.textoVivo; tabular: true }
        Column {
            anchors.verticalCenter: parent.verticalCenter
            Repeater {
                model: w.elemento ? (w.elemento.calificaciones || []).slice(-6) : []
                Row {
                    required property var modelData
                    spacing: 6
                    Texto { text: modelData.nombre; estilo: "meta"; color: Tema.texto }
                    Texto { text: modelData.valor.toString(); estilo: "meta"; font.weight: 700; tabular: true; color: Tema.textoFuerte }
                    Texto { text: "×"; estilo: "meta"; color: Tema.textoTenue
                            MouseArea { anchors.fill: parent; anchors.margins: -4; cursorShape: Qt.PointingHandCursor
                                        onClicked: Estado.ordenes([["elemento", "descalificar", w.elemento.id, modelData.id]], true) } }
                }
            }
            Texto { visible: w.elemento && !(w.elemento.calificaciones || []).length; text: Idioma.t("Sin calificaciones todavía.")
                    estilo: "meta"; color: Tema.textoSecundario }
        }
    }
    // ── Promedios del entorno: el general y uno por elemento que ya tenga calificaciones, con su barra ──
    readonly property var conNota: tipo === "promedios" ? suyos.filter(x => (x.calificaciones || []).length) : []
    readonly property int sinNota: tipo === "promedios" ? suyos.length - conNota.length : 0
    Row {
        visible: w.conNota.length > 1
        spacing: 12
        Texto { id: general; text: w.texto(w.conNota.reduce((s, x) => s + w.promedio(x), 0) / Math.max(1, w.conNota.length)); estilo: "saludo"; tabular: true; color: Tema.textoVivo }
        Texto { anchors.verticalCenter: general.verticalCenter; text: Idioma.t("promedio general"); estilo: "base"; color: Tema.textoSecundario }
    }
    Repeater {
        model: w.conNota
        Item {
            id: filaProm
            required property var modelData
            readonly property real p: w.promedio(modelData)
            width: w.width; height: 26
            Texto { id: n; width: Math.round(parent.width * 0.4); elide: Text.ElideRight; anchors.verticalCenter: parent.verticalCenter
                    text: modelData.nombre; estilo: "control"; color: Tema.textoFuerte }
            Rectangle {
                x: n.width + 8; anchors.verticalCenter: parent.verticalCenter
                width: parent.width - x - 44; height: 8; radius: 4; color: Tema.alfa(Tema.textoFuerte, 0.1)
                Rectangle { width: parent.width * Math.max(0, Math.min(1, filaProm.p / w.escalaMax)); height: parent.height; radius: 4
                            color: Tema.elemento(filaProm.modelData.color) }
            }
            Texto { anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter
                    text: w.texto(filaProm.p); estilo: "control"; font.weight: 700; tabular: true; color: Tema.textoFuerte }
        }
    }
    Texto {
        visible: w.tipo === "promedios" && (w.sinNota > 0 || !w.suyos.length)
        width: w.width; wrapMode: Text.WordWrap; estilo: w.conNota.length ? "meta" : "base"; color: Tema.textoSecundario
        text: w.conNota.length ? Idioma.n(w.sinNota, "Falta 1 sin calificaciones.", "Faltan {n} sin calificaciones.")
                               : Idioma.t("Sin calificaciones todavía. Se agregan en el Inicio de cada {elemento}.", { elemento: w.modelo.elemento })
    }

    // ── Agregar, solo en el Inicio de un elemento ──
    Row {
        visible: !!w.elemento && w.tipo === "promedio"
        spacing: 8
        Campo { id: que; width: w.width - dato.width - 8; pista: Idioma.t("+ Calificación")
                onTextoChanged: if (error) error = ""
                onAceptado: w.agregar() }
        Campo { id: dato; width: Tema.ancho(100); pista: Idioma.t("Nota")
                onTextoChanged: if (error) error = ""
                onAceptado: w.agregar() }
    }
    function agregar() {
        const t = que.texto.trim(), d = dato.texto.trim()
        if (!t || !w.elemento) return
        if (!d) { dato.enfocar(); return }
        Estado.ordenLuego(["elemento", "calificar", w.elemento.id, t, d], (ok, msg) => {
            if (ok) { que.texto = ""; dato.texto = ""; que.error = ""; dato.error = "" }
            else dato.error = msg
        })
    }
}
