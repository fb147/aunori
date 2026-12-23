// SPDX-License-Identifier: GPL-3.0-or-later
// Widgets con datos de cada elemento: entregas (y pendientes), exámenes y promedio(s).
// En el Inicio del entorno son lo general (de todos sus elementos, con su sigla); en el Inicio de un
// elemento, solo lo suyo y con una fila para agregar. Leen tareas.json, agenda.json y elementos.json.
import QtQuick
import qs.comun
import qs.controles

Column {
    id: w
    property string tipo            // entregas · pendientes · examenes · promedio · promedios
    property int entorno: 1
    property var elemento: null     // el del Inicio de un elemento; null en el del entorno
    spacing: 8
    readonly property var modelo: Estado.modelo(Estado.entorno(entorno).plantilla)
    readonly property var _nadaAbajo: ({
        pendiente: Idioma.t("Nada pendiente. Agrega un pendiente abajo."),
        entrega: Idioma.t("Nada pendiente. Agrega una entrega abajo."),
        tarea: Idioma.t("Nada pendiente. Agrega una tarea abajo."),
        "misión": Idioma.t("Nada pendiente. Agrega una misión abajo.")
    })

    readonly property var suyos: elemento ? [elemento] : Estado.elementosDe(entorno)
    readonly property var ids: suyos.map(x => x.id)
    function de(id) { return suyos.find(x => x.id === id) || null }
    property date _ahora: new Date()
    onVisibleChanged: if (visible) _ahora = new Date()
    Timer { interval: 60000; repeat: true; running: w.visible; onTriggered: w._ahora = new Date() }
    readonly property string hoy: Qt.formatDate(_ahora, "yyyy-MM-dd")
    readonly property real escalaMax: {
        const todas = suyos.reduce((acc, el) => acc.concat(el.calificaciones || []), [])
        return todas.some(c => c.valor > 10) ? 100 : 10
    }
    function dias(f) { return Math.round((Date.parse(f + "T12:00:00") - Date.parse(hoy + "T12:00:00")) / 86400000) }
    function cuando(f) {
        if (!f) return Idioma.t("sin fecha")
        const d = dias(f)
        return d < 0 ? Idioma.t("venció") : d === 0 ? Idioma.t("hoy") : d === 1 ? Idioma.t("mañana")
             : d < 7 ? Idioma.n(d, "en 1 día", "en {n} días") : Idioma.fechaCorta(f)
    }
    function urgente(f) { return f && dias(f) <= 2 }

    // ── Entregas y pendientes: las tareas sin hacer, las más próximas primero ──
    readonly property bool deTareas: tipo === "entregas" || tipo === "pendientes"
    readonly property var tareas: !deTareas ? [] : Estado.tareas
        .filter(t => !t.hecha && (elemento ? t.elemento === elemento.id : (tipo === "pendientes" || ids.indexOf(t.elemento) >= 0)))
        .sort((a, b) => (a.fecha || "9999") < (b.fecha || "9999") ? -1 : ((a.fecha || "9999") > (b.fecha || "9999") ? 1 : 0)).slice(0, 6)
    // ── Exámenes: los eventos de la agenda que lo dicen en su título, desde hoy ──
    readonly property var examenes: tipo !== "examenes" ? [] : Estado.eventos
        .filter(e => e.fecha >= hoy && /exam|parcial|quiz|prueba|final|test|prova|экзам|контрольн/i.test(e.titulo) && (elemento ? e.elemento === elemento.id : ids.indexOf(e.elemento) >= 0))
        .sort((a, b) => { const ka = (a.fecha || "") + (a.hora || ""), kb = (b.fecha || "") + (b.hora || ""); return ka < kb ? -1 : (ka > kb ? 1 : 0) }).slice(0, 5)
    // ── Promedios ──
    function promedio(x) {
        const c = (x && x.calificaciones) || []
        return c.length ? c.reduce((s, y) => s + y.valor, 0) / c.length : -1
    }
    function texto(p) { return p < 0 ? "—" : (Math.round(p * 10) / 10).toString() }
    readonly property var lista: tipo === "entregas" || tipo === "pendientes" ? tareas : tipo === "examenes" ? examenes : []

    Repeater {
        model: w.lista
        Item {
            id: f
            required property var modelData
            readonly property var el: w.de(modelData.elemento)
            readonly property string fecha: modelData.fecha || ""
            width: w.width; height: 34
            Rectangle {   // casilla (tareas) o barra del color del elemento (exámenes)
                id: casilla
                anchors.verticalCenter: parent.verticalCenter
                width: w.deTareas ? 20 : 4; height: w.deTareas ? 20 : 28; radius: w.deTareas ? 6 : 2
                color: w.deTareas ? "transparent" : Tema.elemento(f.el ? f.el.color : "")
                border.width: w.deTareas ? 1.5 : 0; border.color: Tema.alfa(Tema.textoFuerte, 0.4)
                Onda { id: luzT; radio: 6; color: Tema.brilloFin; fuerza: 0.45 }
                Toque { id: toqueT; pulsado: false }
                MouseArea {
                    anchors.fill: parent; anchors.margins: -6; enabled: w.deTareas; cursorShape: Qt.PointingHandCursor
                    onClicked: {
                        luzT.lanzar(); toqueT.latir(2)   // hecha: se enciende y late una vez, sin chispas
                        Avisos.sonar("task-complete")
                        Estado.ordenes([["tareas", "hecha", f.modelData.id, "sí"]], true)
                    }
                }
            }
            Texto {
                x: casilla.width + 10; anchors.verticalCenter: parent.verticalCenter
                width: parent.width - x - fe.width - 8; elide: Text.ElideRight
                text: (f.el && !w.elemento ? f.el.sigla + " · " : "") + (f.modelData.texto || f.modelData.titulo)
                estilo: "control"; color: Tema.textoFuerte
            }
            Texto {
                id: fe
                anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter
                text: w.cuando(f.fecha) + (f.modelData.hora ? " · " + Tema.horaDe(f.modelData.hora) : "")
                estilo: "meta"; tabular: true; font.weight: w.urgente(f.fecha) ? 700 : 400
                color: w.urgente(f.fecha) ? Tema.acento : Tema.textoSecundario
            }
        }
    }
    Texto {
        visible: (w.deTareas || w.tipo === "examenes") && w.lista.length === 0
        width: w.width; wrapMode: Text.WordWrap; estilo: "base"; color: Tema.textoSecundario
        text: w.tipo === "examenes"
            ? (w.elemento ? Idioma.t("Sin exámenes próximos. Agrégalos abajo y aparecerán con cuánto falta.")
                          : Idioma.t("Sin exámenes próximos en tus {elementos}.", { elementos: w.modelo.elementos.toLowerCase() }))
            : w.elemento ? (w._nadaAbajo[w.modelo.tarea] || Idioma.t("Nada pendiente. Agrega un pendiente abajo."))
                         : Idioma.t("Nada pendiente. Se agregan en el Inicio de cada {elemento}.", { elemento: w.modelo.elemento })
    }

    // ── Promedio de un elemento: el número grande y sus calificaciones ──
    Row {
        visible: w.tipo === "promedio" && !!w.elemento
        spacing: 16
        Texto { text: w.texto(w.promedio(w.elemento)); estilo: "saludo"; color: Tema.textoVivo; tabular: true }
        Column {
            anchors.verticalCenter: parent.verticalCenter
            Repeater {
                model: w.elemento ? (w.elemento.calificaciones || []).slice(-4) : []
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
        visible: !!w.elemento && (w.deTareas || w.tipo === "examenes" || w.tipo === "promedio")
        spacing: 8
        Campo { id: que; width: w.width - 108
                pista: w.tipo === "promedio" ? Idioma.t("+ Calificación") : w.tipo === "examenes" ? Idioma.t("+ Examen") : Idioma.t("+ {tarea}", { tarea: w.modelo.unaTarea })
                onTextoChanged: if (error) error = ""
                onAceptado: w.agregar() }
        Campo { id: dato; width: 100; pista: w.tipo === "promedio" ? Idioma.t("Nota") : Idioma.t("Fecha")
                onTextoChanged: if (error) error = ""
                onAceptado: w.agregar() }
    }
    function agregar() {
        const t = que.texto.trim(), d = dato.texto.trim()
        if (!t || !w.elemento) return
        if ((w.tipo === "promedio" || w.tipo === "examenes") && !d) { dato.enfocar(); return }
        const cmd = w.tipo === "promedio" ? ["elemento", "calificar", w.elemento.id, t, d]
                  : w.tipo === "examenes" ? ["agenda", "agregar", /exam|parcial|quiz|prueba|final|test|prova|экзам|контрольн/i.test(t) ? t : Idioma.t("Examen: {titulo}", { titulo: t }), d, "", "", w.elemento.id]
                  : ["tareas", "agregar", t, d || "-", w.elemento.id]
        Estado.ordenLuego(cmd, (ok, msg) => {
            if (ok) { que.texto = ""; dato.texto = ""; que.error = ""; dato.error = "" }
            else dato.error = msg
        })
    }
}
