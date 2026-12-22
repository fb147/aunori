// SPDX-License-Identifier: GPL-3.0-or-later
// Pestaña Atajos del editor (09 §2.3): cuántos hay, abrir la lista o agregar uno, y los que más sirven en este entorno.
import QtQuick
import qs.comun
import qs.controles

Row {
    required property var ed   // el Editor: el entorno que se edita
    spacing: 20
    Column {
        width: 460; spacing: 8
        Texto { text: Idioma.n(Estado.atajos.length, "1 atajo", "{n} atajos") + " · " + Idioma.n(Estado.atajos.filter(a => a.origen === "propio").length, "1 propio", "{n} propios")
                estilo: "control"; font.weight: 700; color: Tema.textoFuerte }
        Texto { width: parent.width; wrapMode: Text.WordWrap; estilo: "base"; color: Tema.texto
                text: Idioma.t("Asigna una tecla a una app, una carpeta, una página o una acción de Aunori. Funciona al instante.") }
        Row {
            spacing: 8
            Boton { mini: true; tipo: "secundario"; texto: Idioma.t("Abrir Atajos"); onPulsado: { Estado.salirEditor(); Estado.abrirPanel("atajos") } }
            Boton { mini: true; texto: Idioma.t("+ Agregar uno"); onPulsado: { Estado.salirEditor(); Estado.atajosAgregar = true; Estado.abrirPanel("atajos") } }
        }
    }
    Column {   // los que más sirven en este entorno, con sus teclas
        spacing: 7
        Texto { text: Idioma.t("Los que más sirven en {entorno}", { entorno: ed.ent.nombre }); estilo: "control"; font.weight: 700; color: Tema.textoFuerte }
        Grid { columns: 2; columnSpacing: 20; rowSpacing: 8
        Repeater {
            // de la lista real (con las teclas que la persona eligió), sin aclaraciones
            model: ["apps", "inicio", "anterior", ed.ent.plantilla === "juegos" ? "misiones" : "a-libre", "editar-inicio"]
                .map(id => Estado.atajos.find(a => a.id === id)).filter(a => a && a.activo && a.teclas)
                .map(a => [a.teclas.split(" · ")[0].replace(/ \(.*\)/, ""), Idioma.t(a.nombre.split(/[;(]/)[0].trim())])
            Row { id: filaAtajo; required property var modelData; spacing: 10
                Row { spacing: 4
                      Repeater { model: filaAtajo.modelData[0].split(" + "); Tecla { required property string modelData; texto: modelData } } }
                Texto { text: modelData[1]; estilo: "base"; color: Tema.texto; anchors.verticalCenter: parent.verticalCenter }
            }
        } }
    }
}
