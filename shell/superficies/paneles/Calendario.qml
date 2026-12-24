// SPDX-License-Identifier: GPL-3.0-or-later
// Calendario (05 §9): nace del centro de la barra, 420 px. Mes (las semanas que toca) o Semana, con ‹ ›, «Hoy»
// y el segmentado; puntos de color por día (clases, eventos, pendientes); abajo, lo del día elegido (los pendientes se
// marcan ahí, los eventos y las clases se abren para cambiarlos) y «+ Evento» en línea. En la cabecera del mes, un adorno
// estático de la temporada. Al pie, cuándo se sincronizó con Google.
import QtQuick
import Quickshell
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
    onAgregandoChanged: if (!agregando && formulario) formulario.evento = null
    onVisibleChanged: if (visible) hoy = new Date()
    // una fecha copiada que la isla ofreció agendar: su día y el formulario ya lleno
    function tomar() {
        const x = Copiado.agendar
        if (!x) return
        const d = new Date(x.dato + "T12:00:00")
        elegido = d; base = new Date(d.getFullYear(), d.getMonth(), 1)
        conForma().nuevo(x.titulo, x.hora)
        Copiado.agendar = null
    }
    // el día que se tocó en el widget Mes
    function mostrar() {
        if (!Fechas.abrir) return
        elegido = Fechas.abrir; base = new Date(elegido.getFullYear(), elegido.getMonth(), 1)
        const ev = Fechas.editar ? Estado.eventos.find(x => x.id === Fechas.editar) : null
        Fechas.abrir = null; Fechas.editar = ""
        if (ev) conForma().editar(ev); else if (agregando) formulario.cerrar()
    }
    Connections { target: Fechas; function onAbrirChanged() { c.mostrar() } }
    Component.onCompleted: { mostrar(); tomar() }
    Connections { target: Copiado; function onAgendarChanged() { c.tomar() } }

    // Las celdas: las semanas del mes (4 a 6), o los 7 días de la elegida
    readonly property var celdas: {
        return vista === 0 ? Fechas.delMes(base, true) : Fechas.seguidos(Fechas.inicioSemana(elegido), 7)
    }
    function mover(n) {
        if (vista === 0) base = new Date(base.getFullYear(), base.getMonth() + n, 1)
        else { const d = new Date(elegido); d.setDate(d.getDate() + 7 * n); elegido = d; base = new Date(d.getFullYear(), d.getMonth(), 1) }
    }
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
                model: Fechas.iniciales
                Texto { required property string modelData; width: rejilla.lado; horizontalAlignment: Text.AlignHCenter
                        text: modelData; estilo: "meta"; color: Tema.textoTenue; bottomPadding: 4 }
            }
            Repeater {
                model: c.celdas
                Rectangle {
                    id: celda
                    required property var modelData
                    readonly property bool esHoy: Fechas.mismo(modelData, c.hoy)
                    readonly property bool sel: Fechas.mismo(modelData, c.elegido)
                    readonly property bool fuera: c.vista === 0 && modelData.getMonth() !== c.base.getMonth()
                    readonly property var cosas: Fechas.marcadas(modelData)
                    width: rejilla.lado; height: c.vista === 0 ? 46 : 64; radius: 12
                    Toque { pulsado: z.pressed; hundir: 0.93 }   // el toque de Aunori: se hunde y sube con un rebote medido (04 §1.8)
                    // el elegido, un fondo suave; hoy, su número en un círculo lleno del acento
                    color: sel && !esHoy ? Tema.alfa(Tema.acento, 0.18) : (z.containsMouse ? Tema.alfa(Tema.tinte, 0.08) : "transparent")
                    Behavior on color { MovColor { clave: "hover" } }
                    Loader {   // solo el de hoy: es un degradado curvo, y son hasta 42 días
                        active: celda.esHoy
                        anchors.horizontalCenter: parent.horizontalCenter; y: 3
                        sourceComponent: Item {
                            width: 28; height: 28
                            Rectangle { visible: Tema.conEfectos; anchors.centerIn: parent; width: 34; height: 34; radius: 17
                                        color: Tema.alfa(Tema.acento, 0.24 * Tema.luz) }
                            Relleno { anchors.fill: parent; radio: 14; desde: Tema.acento; hasta: Tema.acento2 }
                        }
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
        Texto { anchors.verticalCenter: parent.verticalCenter; width: parent.width - (c.agregando ? guardar.width : mas.width) - 10; elide: Text.ElideRight
                estilo: "control"; font.weight: 700; color: Tema.textoFuerte
                text: { const t = Idioma.fechaLarga(c.elegido); return t ? t.charAt(0).toUpperCase() + t.slice(1) : "" } }
        Boton { id: mas; anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; mini: true; icono: "mas"; texto: Idioma.t("Evento")
                visible: !c.agregando; onPulsado: c.conForma().nuevo("", "") }
        Row {
            id: guardar
            visible: c.agregando
            anchors { right: parent.right; verticalCenter: parent.verticalCenter }
            spacing: 6
            Boton { mini: true; tipo: "secundario"; texto: Idioma.t("Cancelar"); onPulsado: c.formulario.cerrar() }
            Boton { mini: true; enabled: !!c.formulario && c.formulario.puede; onPulsado: c.formulario.guardar()
                    texto: !c.formulario ? "" : c.formulario.movido ? Idioma.t("Mover aquí") : c.formulario.evento ? Idioma.t("Guardar") : Idioma.t("Agregar") }
        }
    }
    readonly property var delElegido: Fechas.cosasDe(c.elegido)
    Repeater {
        model: ScriptModel { values: c.delElegido.map((x, i) => x.tipo + x.id + x.hora + i) }
        FilaDia {
            required property int index
            visible: !c.agregando
            width: c.width; cosa: c.delElegido[index] || ({})
            onAbrir: {
                if (cosa.tipo === "clase") { Estado.abrirPanel(""); Estado.formulario = { tipo: "horario", elemento: cosa.id, pantalla: Estado.pantallaFoco } }
                else c.conForma().editar(cosa.evento)
            }
        }
    }
    Texto { visible: c.delElegido.length === 0 && !c.agregando; text: Idioma.t("Nada este día."); estilo: "base"; color: Tema.textoSecundario }

    // «+ Evento», o el que se tocó: toma el lugar de la lista, junto al mes, y tocar otro día lo mueve. Se crea la primera vez
    // que hace falta: era un tercio de lo que tardaba en abrir el calendario
    readonly property var formulario: hueco.item
    function conForma() { hueco.active = true; return hueco.item }
    Loader {
        id: hueco
        active: false; visible: c.agregando; width: c.width
        sourceComponent: FormEvento { dia: c.elegido; onListo: c.agregando = false; onAbierto: c.agregando = true }
    }
    Texto {   // lo demás de ese día, para no encimarlo
        visible: c.agregando && text !== ""
        width: c.width; elide: Text.ElideRight; maximumLineCount: 2; wrapMode: Text.WordWrap; estilo: "meta"; color: Tema.textoTenue
        text: { const e = c.formulario && c.formulario.evento, l = c.delElegido.filter(x => x.hora && !(e && e.id === x.id))
                return l.length ? Idioma.t("Ese día: {lista}", { lista: l.map(x => Tema.horaDe(x.hora) + " " + x.titulo).join(" · ") }) : "" }
    }

    // Al pie: cuándo se sincronizó, y hacerlo ya; sin Google, dónde se conecta
    Pedido { id: sincroniza; onRespuesta: (ok, m) => { if (!ok) Estado.pildora(m) } }
    Item {
        width: c.width; height: Math.max(pie.implicitHeight, accion.height)
        Texto { id: pie; width: parent.width - accion.width - 10; wrapMode: Text.WordWrap; anchors.verticalCenter: parent.verticalCenter; estilo: "meta"; color: Tema.textoTenue
                text: { const m = Tema.minuto
                        return !Estado.googleCalendario ? Idioma.t("Solo en este equipo. Con Google conectado llega también al teléfono.")
                             : sincroniza.ocupado ? Idioma.t("Sincronizando con Google…")
                             : Estado.googleUltima ? Idioma.t("Sincronizado con Google {cuando}.", { cuando: Fechas.hace(Date.parse(Estado.googleUltima) / 1000) })
                                                   : Idioma.t("Se sincroniza con tu Google Calendar: lo ves igual en el teléfono.") } }
        Boton { id: accion; anchors { right: parent.right; verticalCenter: parent.verticalCenter }
                mini: true; tipo: "secundario"; enabled: !sincroniza.ocupado
                texto: Estado.googleCalendario ? Idioma.t("Sincronizar") : Idioma.t("Conectar…")
                onPulsado: { if (Estado.googleCalendario) sincroniza.pedir(["cuentas", "sincronizar"]); else Estado.abrirAjustes("cuentas") } }
    }
}
