// SPDX-License-Identifier: GPL-3.0-or-later
// Calendario (05 §9): nace del centro de la barra, 420 px. Mes (42 celdas) o Semana, con ‹ ›, «Hoy»
// y el segmentado; puntos de color por día (clases, eventos); abajo, lo del día elegido, y «+ Evento»
// en línea. En la cabecera del mes, un adorno estático de la temporada. Al pie, el estado de
// sincronización (Google llega con Cuentas).
import QtQuick
import qs.comun
import qs.controles

Column {
    id: c
    spacing: 12
    property date hoy: new Date()
    property date elegido: new Date()
    property date base: new Date(hoy.getFullYear(), hoy.getMonth(), 1)
    property int vista: 0                       // 0 mes · 1 semana
    property bool agregando: false
    onVisibleChanged: if (visible) hoy = new Date()
    // una fecha copiada que la isla ofreció agendar: su día y el formulario ya lleno
    function tomar() {
        const x = Copiado.agendar
        if (!x) return
        const d = new Date(x.dato + "T12:00:00")
        elegido = d; base = new Date(d.getFullYear(), d.getMonth(), 1)
        titulo.texto = x.titulo; hora.texto = x.hora; fin.texto = ""; agregando = true
        Copiado.agendar = null; enfoca.start()
    }
    Component.onCompleted: tomar()
    Connections { target: Copiado; function onAgendarChanged() { c.tomar() } }
    Timer { id: enfoca; interval: 80; onTriggered: (titulo.texto === "" ? titulo : hora.texto === "" ? hora : titulo).enfocar() }

    readonly property bool empiezaDomingo: ((Estado.ajustes.fecha || {}).semana || "lunes") === "domingo"
    readonly property var dias: {
        const d = Idioma.meta("dias_inicial")
        return empiezaDomingo ? [d[6], d[0], d[1], d[2], d[3], d[4], d[5]] : d
    }
    function mismo(a, b) { return a.getFullYear() === b.getFullYear() && a.getMonth() === b.getMonth() && a.getDate() === b.getDate() }
    function inicioSemana(d) { const x = new Date(d); x.setDate(x.getDate() - (c.empiezaDomingo ? x.getDay() : (x.getDay() + 6) % 7)); return x }
    // Pre-indexa eventos y clases una sola vez (no 42 veces por render)
    readonly property var indiceDia: {
        const porFecha = {}, porDia = { 1: [], 2: [], 3: [], 4: [], 5: [], 6: [], 7: [] }, cols = {}
        Estado.elementos.forEach(el => {
            cols[el.id] = el.color || ""
            ;(el.horario || []).forEach(h => {
                if (porDia[h.dia]) porDia[h.dia].push({ tipo: "clase", id: el.id, elemento: el.id, titulo: el.nombre, hora: h.inicio, fin: h.fin, color: el.color || "" })
            })
        })
        Estado.eventos.forEach(ev => {
            if (!porFecha[ev.fecha]) porFecha[ev.fecha] = []
            porFecha[ev.fecha].push({ tipo: "evento", id: ev.id, elemento: ev.elemento || "", titulo: ev.titulo, hora: ev.hora || "", fin: ev.fin || "",
                                     color: ev.elemento ? (cols[ev.elemento] || "") : "" })
        })
        return { porFecha: porFecha, porDia: porDia }
    }
    function cosasDe(d) {
        const f = Qt.formatDate(d, "yyyy-MM-dd"), dia = (d.getDay() + 6) % 7 + 1
        return (indiceDia.porFecha[f] || []).concat(indiceDia.porDia[dia] || [])
            .sort((a, b) => (a.hora || "") < (b.hora || "") ? -1 : ((a.hora || "") > (b.hora || "") ? 1 : 0))
    }
    // Las celdas: 42 del mes o 7 de la semana elegida
    readonly property var celdas: {
        const ini = vista === 0 ? inicioSemana(base) : inicioSemana(elegido), l = []
        for (let i = 0; i < (vista === 0 ? 42 : 7); i++) { const d = new Date(ini); d.setDate(ini.getDate() + i); l.push(d) }
        return l
    }
    function mover(n) {
        if (vista === 0) base = new Date(base.getFullYear(), base.getMonth() + n, 1)
        else { const d = new Date(elegido); d.setDate(d.getDate() + 7 * n); elegido = d; base = new Date(d.getFullYear(), d.getMonth(), 1) }
    }
    // Rutinas: una serie que se repite casi todos los días (desayuno, cena, dormir) llenaba cada
    // día de puntos iguales; no se marca en la rejilla (sí sale en la lista del día). Serie: el id de Google
    // antes de «_»; sin Google, título y hora.
    readonly property var rutinas: Rutinas.ids   // la rutina diaria no se marca en la rejilla
    // Temporada (05 §9): hojas en otoño, gotas en lluvias, flores en primavera, estrellas en diciembre
    readonly property string adorno: { const m = base.getMonth(); return m === 11 ? "estrella" : m >= 2 && m <= 4 ? "hoja" : m >= 5 && m <= 8 ? "sol" : "hoja" }

    // ── Cabecera ──
    Item {
        width: c.width; height: 34
        Row {
            anchors.verticalCenter: parent.verticalCenter; spacing: 8
            Texto { text: Idioma.mesAnio(c.base); estilo: "titulo_panel"; color: Tema.textoFuerte }
            Icono { nombre: c.adorno; lado: 16; anchors.verticalCenter: parent.verticalCenter; opacity: 0.8 }
        }
        Row {
            anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; spacing: 4
            BotonBarraPanel { icono: "atras"; onPulsado: c.mover(-1) }
            Boton { anchors.verticalCenter: parent.verticalCenter; mini: true; tipo: "secundario"; texto: Idioma.t("Hoy"); onPulsado: { c.elegido = c.hoy; c.base = new Date(c.hoy.getFullYear(), c.hoy.getMonth(), 1) } }
            BotonBarraPanel { icono: "adelante"; onPulsado: c.mover(1) }
        }
    }
    Segmentado { width: c.width; opciones: [Idioma.t("Mes"), Idioma.t("Semana")]; actual: c.vista; onElegido: i => c.vista = i }

    // ── Rejilla (su alto se anima al cambiar de vista, 04 §5.3) ──
    Item {
        width: c.width
        height: rejilla.implicitHeight
        Behavior on height { NumberAnimation { duration: Tema.tiempo("paneles"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") } }
        clip: true
        Grid {
            id: rejilla
            columns: 7; columnSpacing: 2; rowSpacing: 2
            readonly property real lado: (c.width - 12) / 7
            Repeater {
                model: c.dias
                Texto { required property string modelData; width: rejilla.lado; horizontalAlignment: Text.AlignHCenter
                        text: modelData; estilo: "meta"; color: Tema.textoTenue; bottomPadding: 4 }
            }
            Repeater {
                model: c.celdas
                Rectangle {
                    id: celda
                    required property var modelData
                    readonly property bool esHoy: c.mismo(modelData, c.hoy)
                    readonly property bool sel: c.mismo(modelData, c.elegido)
                    readonly property bool fuera: c.vista === 0 && modelData.getMonth() !== c.base.getMonth()
                    readonly property var cosas: c.cosasDe(modelData).filter(x => x.tipo !== "evento" || !c.rutinas[x.id])
                    width: rejilla.lado; height: c.vista === 0 ? 46 : 64; radius: 12
                    Toque { pulsado: z.pressed; hundir: 0.93 }   // el toque de Aunori: se hunde y sube con un rebote medido (04 §1.8)
                    // el elegido, un fondo suave; hoy, su número en un círculo lleno del acento
                    color: sel && !esHoy ? Tema.alfa(Tema.acento, 0.18) : (z.containsMouse ? Tema.alfa(Tema.tinte, 0.08) : "transparent")
                    Behavior on color { MovColor { clave: "hover" } }
                    Rectangle {
                        visible: celda.esHoy && Tema.conEfectos
                        anchors.centerIn: hoyPill; width: 34; height: 34; radius: 17
                        color: Tema.alfa(Tema.acento, 0.24 * Tema.luz)
                    }
                    Relleno {
                        id: hoyPill
                        visible: celda.esHoy
                        anchors.horizontalCenter: parent.horizontalCenter; y: 3
                        width: 28; height: 28; radio: 14
                        desde: Tema.acento; hasta: Tema.acento2
                    }
                    Texto { anchors.horizontalCenter: parent.horizontalCenter; y: 6; text: celda.modelData.getDate(); tabular: true
                            estilo: "control"; font.weight: celda.esHoy || celda.sel ? 700 : 500
                            color: celda.esHoy ? Tema.sobreAcento : celda.fuera ? Tema.textoTenue : Tema.textoFuerte }
                    Row {
                        anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: 7 }
                        spacing: 3
                        Repeater {
                            model: celda.cosas.slice(0, 4)
                            Rectangle { required property var modelData; width: 5; height: 5; radius: 2.5
                                        color: modelData.color ? Tema.elemento(modelData.color) : Tema.acento2 }
                        }
                    }
                    MouseArea { id: z; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                onClicked: c.elegido = celda.modelData }
                }
            }
        }
    }

    // ── Lo del día elegido ──
    Rectangle { width: c.width; height: 1; color: Tema.alfa(Tema.textoFuerte, 0.10) }
    Item {
        width: c.width; height: 30
        Texto { anchors.verticalCenter: parent.verticalCenter; estilo: "control"; font.weight: 700; color: Tema.textoFuerte
                text: { const t = Idioma.fechaLarga(c.elegido); return t ? t.charAt(0).toUpperCase() + t.slice(1) : "" } }
        Boton { anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; mini: true; icono: "mas"; texto: Idioma.t("Evento")
                visible: !c.agregando; onPulsado: { c.agregando = true; titulo.enfocar() } }
    }
    readonly property var delElegido: c.cosasDe(c.elegido)
    Repeater {
        model: c.delElegido
        Item {
            id: fila
            required property var modelData
            width: c.width; height: 40
            Rectangle { width: 4; height: 30; radius: 2; anchors.verticalCenter: parent.verticalCenter
                        color: fila.modelData.color ? Tema.elemento(fila.modelData.color) : Tema.acento2 }
            Column {
                anchors { left: parent.left; leftMargin: 14; right: btnBorrar.visible ? btnBorrar.left : parent.right; rightMargin: 8; verticalCenter: parent.verticalCenter }
                Texto { width: parent.width; elide: Text.ElideRight; text: fila.modelData.titulo; estilo: "control"; color: Tema.textoFuerte }
                Texto { width: parent.width; elide: Text.ElideRight; estilo: "meta"; color: Tema.textoSecundario
                        text: { const h = fila.modelData.hora ? fila.modelData.hora + (fila.modelData.fin ? " – " + fila.modelData.fin : "") : Idioma.t("Todo el día")
                                return fila.modelData.tipo === "clase" ? Idioma.t("{hora} · clase", { hora: h }) : h } }
            }
            BotonBarraPanel {
                id: btnBorrar
                visible: fila.modelData.tipo === "evento"
                anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter
                icono: "basura"; onPulsado: Estado.ordenes([["agenda", "borrar", fila.modelData.id]], true)
            }
        }
    }
    Texto { visible: c.delElegido.length === 0 && !c.agregando; text: Idioma.t("Nada este día."); estilo: "base"; color: Tema.textoSecundario }

    // «+ Evento» en línea (en dos filas para que quepan horas y botones sin desbordar)
    function normHora(s) { return s.trim().replace(/^(\d):/, "0$1:") }
    function cancelarAgregar() { c.agregando = false; titulo.error = "" }
    Column {
        id: nuevoEvento
        visible: c.agregando
        width: c.width; spacing: 8
        readonly property string hNorm: c.normHora(hora.texto)
        readonly property string fNorm: c.normHora(fin.texto)
        readonly property bool hOk: !hora.texto.trim() || /^([01]?\d|2[0-3]):[0-5]\d$/.test(hora.texto.trim())
        readonly property bool fFmtOk: !fin.texto.trim() || /^([01]?\d|2[0-3]):[0-5]\d$/.test(fin.texto.trim())
        readonly property bool fOrdenOk: !fin.texto.trim() || (!!hora.texto.trim() && hOk && fFmtOk && fNorm > hNorm)
        Campo { id: titulo; width: parent.width; pista: Idioma.t("Título del evento")
                onTextoChanged: if (error) error = ""
                onAceptado: if (guardar.enabled) guardar.pulsado()
                alTeclear: ev => { if (ev.key === Qt.Key_Escape) { c.cancelarAgregar(); ev.accepted = true } } }
        Row {
            width: parent.width; spacing: 8
            Campo { id: hora; width: (parent.width - 8) / 2; pista: Idioma.t("Hora (HH:MM)")
                    error: !nuevoEvento.hOk ? Idioma.t("Así: 18:30") : ""
                    onAceptado: if (guardar.enabled) guardar.pulsado()
                    alTeclear: ev => { if (ev.key === Qt.Key_Escape) { c.cancelarAgregar(); ev.accepted = true } } }
            Campo { id: fin; width: (parent.width - 8) / 2; pista: Idioma.t("Fin (opcional)")
                    error: !nuevoEvento.fFmtOk ? Idioma.t("Así: 19:30") : (fin.texto.trim() && !hora.texto.trim()) ? Idioma.t("Pon la hora inicial") : !nuevoEvento.fOrdenOk ? Idioma.t("Debe ser después") : ""
                    onAceptado: if (guardar.enabled) guardar.pulsado()
                    alTeclear: ev => { if (ev.key === Qt.Key_Escape) { c.cancelarAgregar(); ev.accepted = true } } }
        }
        Row {
            anchors.right: parent.right; spacing: 8
            Boton { mini: true; tipo: "secundario"; texto: Idioma.t("Cancelar"); onPulsado: c.cancelarAgregar() }
            Boton { id: guardar; property bool enviando: false; mini: true
                    texto: enviando ? Idioma.t("Agregando…") : Idioma.t("Agregar")
                    enabled: !enviando && titulo.texto.trim() !== "" && !hora.error && !fin.error
                    onPulsado: { enviando = true
                                 Estado.ordenLuego(["agenda", "agregar", titulo.texto.trim(), Qt.formatDate(c.elegido, "yyyy-MM-dd"),
                                                    c.normHora(hora.texto), c.normHora(fin.texto)],
                                     (ok, m) => { guardar.enviando = false
                                                  if (ok) { titulo.texto = ""; hora.texto = ""; fin.texto = ""; titulo.error = ""; c.agregando = false }
                                                  else titulo.error = m }) } }
        }
    }

    Texto { width: c.width; wrapMode: Text.WordWrap; estilo: "meta"; color: Tema.textoTenue
            text: Estado.googleCalendario ? Idioma.t("Se sincroniza con tu Google Calendar: lo ves igual en el teléfono.")
                                          : Idioma.t("Solo en este equipo. Con Google conectado (Cuentas) llegará también al teléfono.") }
}
