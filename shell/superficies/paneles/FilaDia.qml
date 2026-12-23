// SPDX-License-Identifier: GPL-3.0-or-later
// Una cosa del día en el calendario (05 §9): un evento, una clase o un pendiente. Un toque abre el evento o el horario;
// el pendiente se marca aquí. Lo de un calendario de solo lectura dice de cuál es y no se toca.
import QtQuick
import qs.comun
import qs.controles

Item {
    id: f
    property var cosa: ({})                 // de Fechas.cosasDe
    signal abrir()
    readonly property bool tarea: cosa.tipo === "tarea"
    readonly property bool seToca: !tarea && !cosa.ajeno
    height: 40
    Rectangle {
        anchors { fill: parent; leftMargin: -6; rightMargin: -6 }
        radius: 12
        color: Tema.alfa(Tema.tinte, f.seToca && z.containsMouse ? 0.08 : 0)
        Behavior on color { MovColor { clave: "hover" } }
    }
    MouseArea { id: z; anchors.fill: parent; hoverEnabled: true; enabled: f.seToca; cursorShape: Qt.PointingHandCursor; onClicked: f.abrir() }
    Rectangle { visible: !f.tarea; width: 4; height: 30; radius: 2; anchors.verticalCenter: parent.verticalCenter
                color: f.cosa.color ? Tema.elemento(f.cosa.color) : Tema.acento2 }
    Casilla { id: casilla; visible: f.tarea; anchors.verticalCenter: parent.verticalCenter; marcada: false
              onCambiada: { Avisos.sonar("task-complete"); Estado.ordenes([["tareas", "hecha", f.cosa.id, "sí"]], true) } }
    Column {
        anchors { left: parent.left; leftMargin: f.tarea ? 34 : 14; right: basura.visible ? basura.left : parent.right; rightMargin: 8; verticalCenter: parent.verticalCenter }
        Texto { width: parent.width; elide: Text.ElideRight; text: f.cosa.titulo || ""; estilo: "control"; color: Tema.textoFuerte }
        Texto {
            width: parent.width; elide: Text.ElideRight; estilo: "meta"; color: Tema.textoSecundario
            readonly property string de: { const el = f.cosa.elemento && f.cosa.tipo !== "clase" ? Estado.elementos.find(x => x.id === f.cosa.elemento) : null; return el ? el.nombre : f.cosa.ajeno || "" }
            text: (f.tarea ? Idioma.t("Para este día") : f.cosa.tipo === "clase" ? Idioma.t("{hora} · clase", { hora: Fechas.cuando(f.cosa) }) : Fechas.cuando(f.cosa)) + (de ? " · " + de : "")
        }
    }
    BotonBarraPanel {
        id: basura
        visible: f.cosa.tipo === "evento" && !f.cosa.ajeno
        anchors { right: parent.right; verticalCenter: parent.verticalCenter }
        icono: "basura"; onPulsado: Estado.ordenes([["agenda", "borrar", f.cosa.id]], true)
    }
}
