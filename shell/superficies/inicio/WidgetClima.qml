// SPDX-License-Identifier: GPL-3.0-or-later
// Widget Clima (09 §2.4): temperatura grande, el cielo y máxima/mínima del día. Lo actualiza
// aunori-sesion cada hora (área clima). Sin ciudad, explica y lleva a elegirla.
import QtQuick
import qs.comun
import qs.controles

Column {
    id: c
    spacing: 8
    readonly property var d: Clima.d
    readonly property bool conCiudad: !!Estado.ajustes.ubicacion

    Row {
        visible: Clima.hay; spacing: 14
        Icono { nombre: Clima.icono; lado: 40; resplandor: true
                anchors.verticalCenter: parent.verticalCenter }
        Column {
            Texto { text: Clima.temperatura + "°"; estilo: "saludo"; color: Tema.textoFuerte; tabular: true }
            Texto { text: [Clima.nombre, (c.d.lugar || "").split(",")[0], Clima.deCuando].filter(x => x).join(" · "); estilo: "base"; color: Tema.texto
                    width: Math.min(implicitWidth, c.width - 54); elide: Text.ElideRight }
        }
    }
    Texto {
        visible: Clima.hay && c.d.maxima !== undefined && c.d.maxima !== null
        text: Idioma.t("Máx {max}° · Mín {min}°", { max: Math.round(c.d.maxima || 0), min: Math.round(c.d.minima || 0) })
        estilo: "meta"; color: Tema.textoSecundario; tabular: true
    }
    Texto {
        visible: !Clima.hay; width: parent.width; wrapMode: Text.WordWrap; estilo: "base"; color: Tema.textoSecundario
        text: c.conCiudad ? Idioma.t("Sin noticias del clima: hace falta internet. Se vuelve a pedir cada hora.")
                          : Idioma.t("Sin ciudad todavía. Elígela y el fondo seguirá también el clima.")
    }
    Boton { visible: !c.conCiudad; mini: true; tipo: "secundario"; texto: Idioma.t("Elegir ciudad")
            onPulsado: Estado.formulario = { tipo: "ciudad", pantalla: Estado.pantallaFoco } }
}
