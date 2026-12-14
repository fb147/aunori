// SPDX-License-Identifier: GPL-3.0-or-later
// Pestaña Widgets del editor (09 §2.3): a la izquierda, los que ya están en Inicio
// (ordenar, tamaño y quitar, también con el teclado); a la derecha, la galería para agregar.
import QtQuick
import qs.comun

Row {
    required property var ed   // el Editor: catálogo, entorno, modelo y a quién vuelve el foco
    spacing: 12
    // los que ya están en Inicio: ordenar, tamaño y quitar, también con el teclado
    Column {
        visible: (ed.ent.inicio || []).length > 0
        spacing: 6
        Texto { text: Idioma.t("En tu Inicio · Ctrl + ←/→ ordena, Espacio cambia el tamaño, Supr lo quita"); estilo: "meta"; color: Tema.textoSecundario }
        Row {
            spacing: 6
            Repeater {
                id: rw
                model: ed.ent.inicio || []
                Ficha {
                    required property string modelData
                    required property int index
                    readonly property string tipo: modelData.split(":")[0]
                    readonly property string tam: modelData.split(":")[1] || ""
                    readonly property var d: ed.datosWidget(tipo)
                    texto: tipo === "elementos" ? ed.nombreElementos : d[1]
                    icono: tipo === "elementos" && ed.ent.plantilla === "juegos" ? "mando" : d[2]
                    detalle: ed.nombresTam[tam] || Idioma.t("Automático")
                    primero: index === 0; ultimo: index === rw.count - 1
                    quiereFoco: ed.recordar === "w:" + tipo
                    onTomoFoco: Qt.callLater(() => ed.recordar = "")
                    onQuitar: {
                        const l = ed.ent.inicio || [], otro = l[index + 1] || l[index - 1]
                        ed.recordar = otro ? "w:" + otro.split(":")[0] : ""
                        Estado.cambiar(["entorno", "widget", ed.ent.id, "quitar", tipo])
                    }
                    onMover: dd => { ed.recordar = "w:" + tipo; Estado.cambiar(["entorno", "widget", ed.ent.id, "mover", tipo, dd < 0 ? "antes" : "despues"]) }
                    onTamano: { ed.recordar = "w:" + tipo
                                const c = ["", "p", "m", "g"]; Estado.cambiar(["entorno", "widget", ed.ent.id, "tamaño", tipo, c[(c.indexOf(tam) + 1) % 4] || "auto"]) }
                }
            }
        }
    }
    Rectangle { visible: (ed.ent.inicio || []).length > 0; width: 1; height: parent.height - 20; anchors.verticalCenter: parent.verticalCenter; color: Tema.alfa(Tema.tinte, 0.16) }
    // la galería: primero lo de este entorno, luego lo que sirve en cualquiera; lo de
    // otros entornos (exámenes en Juegos…) solo al pedir «Ver todos»
    property bool todos: false
    readonly property string plantilla: ed.ent.plantilla
    readonly property var galeria: {
        const suyo = ed.catalogo.filter(x => x[4].indexOf(plantilla) >= 0)
        const comun = ed.catalogo.filter(x => x[4].length === 0)
        const otros = ed.catalogo.filter(x => x[4].length > 0 && x[4].indexOf(plantilla) < 0)
        return suyo.concat(comun).concat(todos ? otros : [])
    }
    readonly property int ocultos: ed.catalogo.filter(x => x[4].length > 0 && x[4].indexOf(plantilla) < 0).length
    Repeater {
        model: parent.galeria
        Tarjetita {
            required property var modelData
            readonly property bool esta: ed.enInicio.indexOf(modelData[0]) >= 0
            icono: modelData[0] === "elementos" && ed.ent.plantilla === "juegos" ? "mando" : modelData[2]
            // con las palabras de este entorno: en Personal «Pendientes», en Trabajo «Tareas»
            titulo: modelData[0] === "elementos" ? ed.nombreElementos
                  : modelData[0] === "entregas" && modelData[4].indexOf(ed.ent.plantilla) >= 0 ? tareaTitulo : modelData[1]
            readonly property string tareaTitulo: ({ pendiente: Idioma.t("Pendientes"), entrega: Idioma.t("Entregas"), tarea: Idioma.t("Tareas"), "misión": Idioma.t("Misiones") })[Estado.modelo(ed.ent.plantilla).tarea] || Idioma.t("Pendientes")
            detalle: modelData[3]
            nota: modelData[4].indexOf(ed.ent.plantilla) >= 0 ? Idioma.t("Para {entorno}", { entorno: ed.ent.nombre }) : modelData[4].length ? Idioma.t("De otros entornos") : Idioma.t("Para cualquiera")
            hecho: esta
            accion: esta ? Idioma.t("✓ En Inicio") : Idioma.t("+ Agregar")
            onPulsado: if (!esta) Estado.cambiar(["entorno", "widget", ed.ent.id, "agregar", modelData[0]])
        }
    }
    Tarjetita {
        visible: parent.ocultos > 0
        icono: parent.todos ? "menos" : "mas"
        titulo: parent.todos ? Idioma.t("Ver menos") : Idioma.t("Ver todos")
        detalle: parent.todos ? Idioma.t("Solo lo de {entorno} y lo que sirve en cualquiera", { entorno: ed.ent.nombre }) : Idioma.n(parent.ocultos, "1 widget pensado para otros entornos", "{n} widgets pensados para otros entornos")
        accion: parent.todos ? Idioma.t("Ocultar") : Idioma.t("Mostrar")
        onPulsado: parent.todos = !parent.todos
    }
}
