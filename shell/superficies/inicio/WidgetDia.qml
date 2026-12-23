// SPDX-License-Identifier: GPL-3.0-or-later
// Lo de hoy en Inicio (09 §2.4): la agenda (eventos y clases) y la próxima clase, que si hoy ya no hay dice la del día
// que sigue. Un toque en un evento abre su día en el calendario; en una clase, el escritorio de su elemento. Sin horario,
// el botón que lo pone.
import QtQuick
import qs.comun
import qs.controles

Column {
    id: w
    property string tipo                    // agenda · hoy · proxima-clase
    property int entorno: 1
    property string pantalla
    property var elemento: null             // en el Inicio de un elemento: solo lo suyo
    readonly property var ent: Estado.entorno(entorno)
    readonly property var modelo: Estado.modelo(ent.plantilla)
    readonly property var elementos: elemento ? [elemento] : Estado.elementosDe(entorno)
    readonly property bool deClase: tipo === "proxima-clase"
    spacing: 10

    readonly property date _hoy: { const m = Tema.minuto; return new Date() }
    readonly property var delDia: Fechas.cosasDe(_hoy).filter(x => x.tipo !== "tarea" && (!elemento || x.elemento === elemento.id))
    readonly property var quedan: delDia.filter(x => Fechas.queda(x, Semana.hora))
    // fuera de Personal, la rutina diaria (Cena, Baño…) se junta en una línea y no tapa lo del día
    readonly property bool juntar: ent.plantilla !== "personal"
    readonly property var lista: quedan.filter(x => !juntar || !Rutinas.es(x))
    readonly property var proxima: deClase ? Semana.siguiente(elementos) : null
    readonly property string vuelta: conHorario ? Semana.descansa(ent.id, Semana.fecha) : ""      // de vacaciones
    readonly property bool conHorario: elementos.some(x => (x.horario || []).length)

    Repeater {
        model: w.deClase ? (w.proxima ? [{ tipo: "clase", id: w.proxima.el.id, titulo: w.proxima.el.nombre, hora: w.proxima.inicio, fin: w.proxima.fin, color: w.proxima.el.color }] : [])
                         : w.lista.slice(0, 5)
        Item {
            id: fila
            required property var modelData
            width: w.width; height: 38
            Rectangle { anchors { fill: parent; leftMargin: -6; rightMargin: -6 } radius: 12; color: Tema.alfa(Tema.tinte, z.containsMouse ? 0.08 : 0)
                        Behavior on color { MovColor { clave: "hover" } } }
            Rectangle { width: 4; height: 34; radius: 2; anchors.verticalCenter: parent.verticalCenter
                        color: fila.modelData.color ? Tema.elemento(fila.modelData.color) : Tema.acento }
            Column {
                x: 14; width: parent.width - 14; anchors.verticalCenter: parent.verticalCenter
                Texto { width: parent.width; elide: Text.ElideRight; text: fila.modelData.titulo; estilo: "control"; font.weight: 600; color: Tema.textoFuerte }
                Texto { width: parent.width; elide: Text.ElideRight; estilo: "meta"; color: Tema.textoSecundario; tabular: true
                        text: Fechas.cuando(fila.modelData) + (w.deClase ? " · " + Semana.falta(w.proxima) : "") }
            }
            MouseArea { id: z; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                        onClicked: { if (fila.modelData.tipo === "clase") Estado.orden(["grupo", "ir", fila.modelData.id])
                                     else { Fechas.abrir = w._hoy; Estado.abrirPanel("calendario") } } }
        }
    }
    Texto {   // lo que no cupo: abre el calendario
        visible: !w.deClase && w.lista.length > 5
        text: Idioma.n(w.lista.length - 5, "y 1 más", "y {n} más"); estilo: "meta"; color: Tema.textoSecundario
        MouseArea { anchors { fill: parent; margins: -4 } cursorShape: Qt.PointingHandCursor; onClicked: { Fechas.abrir = w._hoy; Estado.abrirPanel("calendario") } }
    }
    Texto {
        visible: w.deClase ? !w.proxima : !w.lista.length
        width: parent.width; wrapMode: Text.WordWrap; estilo: "base"; color: Tema.textoSecundario
        text: w.deClase ? (w.vuelta ? Semana.vuelven(w.vuelta) + "." : w.elementos.length ? Idioma.t("Sin horario todavía.") : Idioma.t("Aquí sale tu próxima clase cuando agregues un {elemento} y su horario.", { elemento: Idioma.t(w.modelo.elemento || "elemento") }))
            : w.delDia.length ? (w.elemento ? Idioma.t("Nada más de {nombre} hoy.", { nombre: w.elemento.nombre }) : Idioma.t("Nada más hoy."))
            : w.elemento ? Idioma.t("Nada de {nombre} hoy. Los eventos ligados a {nombre} aparecen aquí.", { nombre: w.elemento.nombre })
            : Idioma.t("Nada hoy. Tus eventos del calendario y los horarios de cada {elemento} aparecen aquí.", { elemento: Idioma.t(w.modelo.elemento || "elemento") })
    }
    Boton {
        visible: w.deClase && !w.conHorario && w.elementos.length > 0
        mini: true; tipo: "secundario"; icono: "calendario"; texto: Idioma.t("Poner horario")
        onPulsado: Estado.formulario = { tipo: "horario", entorno: w.entorno, elemento: w.elemento ? w.elemento.id : "", pantalla: w.pantalla }
    }
    // la rutina que queda hoy, en una línea tenue: «Rutina · Cena 18:20 · Baño 19:00 · Dormir 20:00»
    Texto {
        visible: !w.deClase && w.juntar && text !== ""
        width: parent.width; wrapMode: Text.WordWrap; estilo: "meta"; color: Tema.textoTenue
        text: { const l = w.quedan.filter(x => Rutinas.es(x)); return l.length ? Idioma.t("Rutina · {lista}", { lista: l.map(x => x.titulo + (x.hora ? " " + Tema.horaDe(x.hora) : "")).join(" · ") }) : "" }
    }
}
