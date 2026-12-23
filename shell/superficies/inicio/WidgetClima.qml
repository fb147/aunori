// SPDX-License-Identifier: GPL-3.0-or-later
// Widget Clima (09 §2.4): temperatura grande, el cielo y máxima/mínima; las próximas horas con su lluvia, si va a llover
// y mañana (en grande, los próximos días). Lo actualiza aunori-sesion cada hora. Sin ciudad, explica y lleva a elegirla.
import QtQuick
import qs.comun
import qs.controles

Column {
    id: c
    spacing: 12
    readonly property var d: Clima.d
    readonly property bool conCiudad: !!Estado.ajustes.ubicacion
    readonly property bool grande: width >= Tema.ancho(400)
    readonly property int columnas: Math.max(3, Math.min(8, Math.floor(width / Tema.ancho(50))))
    readonly property var horas: Clima.horas.filter((h, i) => i % 2 === 0).slice(0, columnas)
    readonly property bool llueve: horas.some(h => h.lluvia >= 20)
    function dia(fecha) { return Idioma.meta("dias_cortos")[(new Date(fecha + "T12:00:00").getDay() + 6) % 7] }

    Item {
        visible: Clima.hay
        width: c.width; height: ahora.height
        Row {
            id: ahora
            spacing: 14
            Icono { nombre: Clima.icono; lado: 40; resplandor: true; anchors.verticalCenter: parent.verticalCenter }
            Column {
                Texto { text: Clima.temperatura + "°"; estilo: "saludo"; color: Tema.textoFuerte; tabular: true }
                Texto { text: [Clima.nombre, (c.d.lugar || "").split(",")[0], Clima.deCuando].filter(x => x).join(" · "); estilo: "base"; color: Tema.texto
                        width: Math.min(implicitWidth, c.width - 54); elide: Text.ElideRight }
            }
        }
        Column {
            visible: c.d.maxima !== undefined && c.d.maxima !== null
            anchors.right: parent.right; y: 4
            Repeater {
                model: [{ t: Idioma.t("Máx"), v: c.d.maxima }, { t: Idioma.t("Mín"), v: c.d.minima }]
                Row {
                    required property var modelData
                    anchors.right: parent.right; spacing: 6
                    Texto { text: modelData.t; estilo: "meta"; color: Tema.textoTenue }
                    Texto { text: Clima.grados(modelData.v || 0) + "°"; estilo: "meta"; tabular: true; font.weight: 600; color: Tema.textoFuerte }
                }
            }
        }
    }
    // ── Las próximas horas, de dos en dos ──
    Row {
        visible: c.horas.length > 0
        Repeater {
            model: c.horas
            Column {
                required property var modelData
                width: c.width / c.horas.length; spacing: 4
                Texto { anchors.horizontalCenter: parent.horizontalCenter; estilo: "meta"; tabular: true; color: Tema.textoSecundario
                        text: { const h = new Date(Date.parse(modelData.hora)); return Tema.reloj24 ? Qt.formatTime(h, "HH") + " h" : Qt.formatTime(h, "h ap") } }
                Icono { anchors.horizontalCenter: parent.horizontalCenter; nombre: Clima.iconoDe(modelData.cielo, !modelData.dia); lado: 18 }
                Texto { anchors.horizontalCenter: parent.horizontalCenter; estilo: "control"; tabular: true; color: Tema.textoFuerte
                        text: Clima.grados(modelData.temperatura) + "°" }
                Texto { anchors.horizontalCenter: parent.horizontalCenter; estilo: "meta"; tabular: true; color: Tema.acento2
                        visible: c.llueve; opacity: modelData.lluvia >= 20 ? 1 : 0; text: Idioma.pct(modelData.lluvia) }
            }
        }
    }
    Texto {
        visible: !!Clima.lluvia
        width: c.width; wrapMode: Text.WordWrap; estilo: "base"; color: Tema.texto
        text: Clima.lluvia ? Idioma.t("Lluvia probable a las {hora} ({n} %).", { hora: Tema.hora(new Date(Date.parse(Clima.lluvia.hora))), n: Clima.lluvia.lluvia }) : ""
    }
    // ── Mañana, o en grande los próximos días ──
    Repeater {
        model: c.grande ? Clima.dias.slice(0, 4) : Clima.dias.slice(0, 1)
        Item {
            id: f
            required property var modelData
            required property int index
            width: c.width; height: 24
            Texto { anchors.verticalCenter: parent.verticalCenter; estilo: "control"; color: Tema.textoFuerte
                    text: f.index === 0 ? Idioma.t("Mañana") : c.dia(f.modelData.fecha) }
            Row {
                anchors { right: parent.right; verticalCenter: parent.verticalCenter }
                spacing: 10
                Texto { visible: f.modelData.lluvia >= 20; anchors.verticalCenter: parent.verticalCenter; text: Idioma.pct(f.modelData.lluvia); estilo: "meta"; tabular: true; color: Tema.acento2 }
                Icono { nombre: Clima.iconoDe(f.modelData.cielo, false); lado: 18; anchors.verticalCenter: parent.verticalCenter }
                Texto { anchors.verticalCenter: parent.verticalCenter; estilo: "control"; tabular: true; color: Tema.textoFuerte
                        text: Clima.grados(f.modelData.maxima) + "°" }
                Texto { anchors.verticalCenter: parent.verticalCenter; estilo: "control"; tabular: true; color: Tema.textoTenue
                        text: Clima.grados(f.modelData.minima) + "°" }
            }
        }
    }
    Texto {
        visible: !Clima.hay; width: parent.width; wrapMode: Text.WordWrap; estilo: "base"; color: Tema.textoSecundario
        text: c.conCiudad ? Idioma.t("Sin noticias del clima: hace falta internet. Se vuelve a pedir cada hora.")
                          : Idioma.t("Sin ciudad todavía. Elígela y el fondo seguirá también el clima.")
    }
    Boton { visible: !c.conCiudad; mini: true; tipo: "secundario"; texto: Idioma.t("Elegir ciudad")
            onPulsado: Estado.formulario = { tipo: "ciudad", pantalla: Estado.pantallaFoco } }
}
