// SPDX-License-Identifier: GPL-3.0-or-later
// Widget Clima (09 §2.4): temperatura grande, el cielo y máxima/mínima del día. Lo actualiza
// aunori-sesion cada hora (área clima). Sin ciudad, explica y lleva a elegirla.
import QtQuick
import qs.comun
import qs.controles

Column {
    id: c
    spacing: 8
    readonly property var d: Estado.clima
    readonly property bool hay: d.temperatura !== undefined && d.temperatura !== null
    readonly property var cielo: ({ despejado: Idioma.t("Despejado"), nublado: Idioma.t("Nublado"), lluvia: Idioma.t("Lluvia"), tormenta: Idioma.t("Tormenta") })

    Row {
        visible: c.hay; spacing: 14
        Icono { nombre: c.d.clima === "despejado" ? (Tema.sol > 0 && Tema.sol < 100 ? "sol" : "luna") : "hoja"; lado: 40; resplandor: true
                anchors.verticalCenter: parent.verticalCenter }
        Column {
            Texto { text: Math.round(c.d.temperatura || 0) + "°"; estilo: "saludo"; color: Tema.textoFuerte; tabular: true }
            Texto { text: (c.cielo[c.d.clima] || "—") + " · " + (c.d.lugar || ""); estilo: "base"; color: Tema.texto }
        }
    }
    Texto {
        visible: c.hay && c.d.maxima !== undefined && c.d.maxima !== null
        text: Idioma.t("Máx {max}° · Mín {min}°", { max: Math.round(c.d.maxima || 0), min: Math.round(c.d.minima || 0) })
        estilo: "meta"; color: Tema.textoSecundario; tabular: true
    }
    Texto {
        visible: !c.hay; width: parent.width; wrapMode: Text.WordWrap; estilo: "base"; color: Tema.textoSecundario
        text: Idioma.t("Sin ciudad todavía. Elígela y el fondo seguirá también el clima.")
    }
    Boton { visible: !c.hay; mini: true; tipo: "secundario"; texto: Idioma.t("Elegir ciudad")
            onPulsado: Estado.formulario = { tipo: "ciudad", pantalla: Estado.pantallaFoco } }
}
