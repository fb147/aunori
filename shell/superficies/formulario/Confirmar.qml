// SPDX-License-Identifier: GPL-3.0-or-later
// Confirmar un borrado (06 §6.3): nombra lo que se va, dice que queda 30 días en la papelera y
// pregunta aparte por las carpetas (no se tocan salvo que se marque). Ofrece Deshacer al terminar.
import QtQuick
import qs.comun
import qs.controles

Column {
    id: f
    property var pedido                     // { tipo: "borrar-entorno" | "quitar-elemento" | "cerrar-grupo", id }
    signal listo()
    spacing: 14

    readonly property bool esCerrar: pedido.tipo === "cerrar-grupo"
    readonly property bool esEntorno: pedido.tipo === "borrar-entorno"
    readonly property var ent: esEntorno ? Estado.entornos.find(x => x.id === pedido.id) : null
    readonly property var ele: pedido.tipo === "quitar-elemento" ? Estado.elementos.find(x => x.id === pedido.id) : null
    readonly property var suyos: ent ? Estado.elementosDe(ent.numero) : []
    readonly property bool ultimo: esEntorno && Estado.activos.length < 2 && ent && ent.estado === "activo"
    property bool carpetas: false

    Texto { text: f.esCerrar
                ? (f.pedido.nombre ? Idioma.t("¿Cerrar {nombre} y sus ventanas?", { nombre: f.pedido.nombre }) : Idioma.t("¿Cerrar este grupo y sus ventanas?"))
                : f.esEntorno ? Idioma.t("¿Borrar {nombre}?", { nombre: f.ent ? f.ent.nombre : "" })
                : Idioma.t("¿Quitar {nombre} del entorno?", { nombre: f.ele ? f.ele.nombre : "" })
            estilo: "titulo_panel"; color: Tema.textoFuerte }
    Texto {
        width: 440; wrapMode: Text.WordWrap; estilo: "base"; color: Tema.texto
        text: f.esCerrar ? Idioma.t("Se cerrarán las ventanas abiertas en este grupo y volverás a Inicio.")
            : f.ultimo ? Idioma.t("Es el único entorno activo: crea o reactiva otro antes de borrarlo.")
            : f.esEntorno
              ? (f.suyos.length
                  ? Idioma.n(f.suyos.length,
                      "Se van el entorno, su Inicio, su muelle y 1 elemento ({lista}). Sus datos quedan 30 días en la papelera.",
                      "Se van el entorno, su Inicio, su muelle y {n} elementos ({lista}). Sus datos quedan 30 días en la papelera.",
                      { lista: f.suyos.map(x => x.nombre).join(", ") })
                  : Idioma.t("Se van el entorno, su Inicio, su muelle y ningún elemento. Sus datos quedan 30 días en la papelera."))
              : Idioma.t("Se van su ficha y sus datos; quedan 30 días en la papelera. Sus ventanas abiertas no se cierran.")
    }
    Row {
        visible: !f.esCerrar && !f.ultimo && (f.esEntorno ? f.suyos.length > 0 : !!(f.ele && f.ele.carpeta))
        spacing: 10
        Interruptor { id: sw; encendido: f.carpetas; onCambiado: v => f.carpetas = v }
        Texto { anchors.verticalCenter: parent.verticalCenter; estilo: "control"; color: Tema.texto
                text: f.esEntorno ? Idioma.t("También sus carpetas (a la papelera)") : Idioma.t("También su carpeta (a la papelera)") }
    }
    Row {
        spacing: 10
        Boton {
            visible: !f.ultimo
            texto: f.esCerrar ? Idioma.t("Cerrar grupo") : (f.esEntorno ? Idioma.t("Borrar") : Idioma.t("Quitar")); tipo: "peligro"
            onPulsado: {
                if (f.esCerrar) { Estado.orden(["grupo", "cerrar", f.pedido.id]); f.listo(); return }
                const a = f.esEntorno ? ["entorno", "borrar", f.pedido.id] : ["elemento", "quitar", f.pedido.id]
                if (f.carpetas) a.push(f.esEntorno ? "--carpetas" : "--carpeta")
                Estado.ordenes([a], true)
                f.listo()
            }
        }
        Boton { texto: Idioma.t("Cancelar"); tipo: "secundario"; onPulsado: f.listo() }
    }
}
