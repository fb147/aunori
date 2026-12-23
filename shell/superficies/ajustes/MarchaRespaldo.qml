// SPDX-License-Identifier: GPL-3.0-or-later
// Ajustes › Respaldo: cómo va lo que está en marcha (copiar o recuperar), y detenerlo. Sale en el grupo que lo pidió.
import QtQuick
import qs.comun
import qs.controles

Column {
    id: m
    property var pag                      // PagRespaldo
    readonly property bool medido: pag.va.total > 0 && !!pag.va.parte
    x: 14; width: parent.width - 28; spacing: 8; bottomPadding: 12
    Item {
        width: parent.width; height: Math.max(tFase.implicitHeight, bDetener.height)
        Texto { id: tFase; width: parent.width - bDetener.width - 12; anchors.verticalCenter: parent.verticalCenter
                wrapMode: Text.WordWrap; estilo: "control"; tabular: true; color: Tema.textoFuerte; text: m.pag.fase }
        Boton { id: bDetener; mini: true; tipo: "secundario"; texto: Idioma.t("Detener"); enabled: !m.pag.parando
                anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter
                onPulsado: m.pag.parar() }
    }
    BarraDatos { width: parent.width; barre: false; visible: m.medido; valor: Math.min(1, m.pag.va.parte || 0) }
    Texto { visible: m.medido; width: parent.width; wrapMode: Text.WordWrap; estilo: "meta"; tabular: true; color: Tema.textoSecundario
            text: Idioma.t("{hechos} de {total}", { hechos: m.pag.tam(m.pag.va.hechos), total: m.pag.tam(m.pag.va.total) })
                  + (m.pag.va.faltan > 0 ? " · " + Idioma.t("faltan {tiempo}", { tiempo: m.pag.falta(m.pag.va.faltan) }) : "") }
    Texto { width: parent.width; wrapMode: Text.WordWrap; estilo: "meta"; color: Tema.textoTenue; text: Idioma.t("Puedes cerrar esta ventana: sigue hasta terminar.") }
}
