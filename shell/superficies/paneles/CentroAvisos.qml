// SPDX-License-Identifier: GPL-3.0-or-later
// Centro de avisos (05 §5): No molestar arriba con «hasta…», los avisos agrupados por app con los
// más nuevos arriba, y «Borrar todo» con Deshacer. Al abrirlo, la campana vuelve a cero.
import QtQuick
import qs.comun
import qs.controles
import qs.superficies.avisos

Column {
    id: c
    spacing: 12
    Component.onCompleted: Avisos.visto()

    readonly property var grupos: {
        const g = [], vistos = {}
        Avisos.lista.forEach(x => {
            if (!(x.app in vistos)) { vistos[x.app] = g.length; g.push({ app: x.app, avisos: [] }) }
            g[vistos[x.app]].avisos.push(x)
        })
        return g
    }

    Row {
        width: parent.width
        Texto { text: Idioma.t("Avisos"); estilo: "titulo_panel"; color: Tema.textoFuerte; width: parent.width - (borrar.visible ? borrar.width + 8 : 0) }
        Boton { id: borrar; visible: Avisos.lista.length > 0; mini: true; tipo: "secundario"; texto: Idioma.t("Borrar todo")
                onPulsado: Avisos.borrarTodo() }
    }

    // No molestar: interruptor y «hasta…»
    Rectangle {
        width: parent.width; height: nm.implicitHeight + 24; radius: 18
        color: Tema.alfa(Tema.tinte, Avisos.noMolestar ? 0.16 : 0.07)
        Behavior on color { MovColor { clave: "hover" } }
        border.width: 1; border.color: Tema.alfa(Avisos.noMolestar ? Tema.acento : Tema.bordeVidrio, Avisos.noMolestar ? 0.35 : 0.14)
        Behavior on border.color { MovColor { clave: "hover" } }
        Column {
            id: nm
            x: 14; y: 12; width: parent.width - 28; spacing: 10
            Row {
                width: parent.width; spacing: 10
                Icono { nombre: "luna"; lado: 18; anchors.verticalCenter: parent.verticalCenter }
                Column {
                    width: parent.width - 28 - sw.width - 20
                    anchors.verticalCenter: parent.verticalCenter
                    Texto { text: Idioma.t("No molestar"); estilo: "control"; font.weight: 600; color: Tema.textoFuerte }
                    Texto { text: Avisos.noMolestar ? (Avisos.noMolestarHasta ? Idioma.t("Hasta las {hora}", { hora: Avisos.noMolestarHasta }) : Idioma.t("Hasta que lo apagues"))
                                                    : Idioma.t("Los avisos llegan con su banner")
                            estilo: "meta"; color: Tema.textoSecundario }
                }
                Interruptor { id: sw; encendido: Avisos.noMolestar; anchors.verticalCenter: parent.verticalCenter
                              onCambiado: v => Estado.orden(["avisos", "no-molestar", v ? "sí" : "no"]) }
            }
            Row {
                spacing: 6
                Chip { texto: Idioma.t("1 hora"); onPulsado: Estado.orden(["avisos", "no-molestar", "hasta", "1h"]) }
                Chip { texto: Idioma.t("Hasta mañana"); onPulsado: Estado.orden(["avisos", "no-molestar", "hasta", "mañana"]) }
                Chip { texto: Idioma.t("Sin límite"); onPulsado: Estado.orden(["avisos", "no-molestar", "sí"]) }
            }
        }
    }

    EstadoVacio {
        visible: Avisos.lista.length === 0
        width: parent.width
        titulo: Idioma.t("Todo al día")
        explica: Idioma.t("Aquí quedan los avisos con botones, para responder después.")
        icono: "campana"
    }

    Repeater {
        model: c.grupos
        Column {
            required property var modelData
            width: c.width; spacing: 8
            Texto { text: modelData.app; estilo: "meta"; font.weight: 700; color: Tema.textoSecundario; leftPadding: 6 }
            Repeater {
                model: modelData.avisos
                Banner { required property var modelData; aviso: modelData; enCentro: true; width: c.width }
            }
        }
    }
}
