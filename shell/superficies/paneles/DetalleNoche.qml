// SPDX-License-Identifier: GPL-3.0-or-later
// Detalle de Luz nocturna y No molestar en el Centro de control: lo que antes solo estaba
// en Ajustes, a un toque: qué tan cálida y «un rato» para la luz; cuánto tiempo y su horario para No
// molestar. El círculo del mosaico sigue encendiendo y apagando; el resto del mosaico abre esto.
import QtQuick
import qs.comun
import qs.controles

Column {
    id: d
    property string tipo                     // luz · nm
    property bool encendida: false           // la luz, como la lee el Centro
    signal pedir(string clave, var args)
    spacing: 12
    readonly property var noche: Object.assign({ intensidad: 53, horario: "manual", desde: "21:00", hasta: "07:00", apagar: "" },
                                               (Estado.ajustes.pantalla || {}).noche || {})
    readonly property string horarioNm: (Estado.ajustes.avisos || {}).horario || ""
    property string _ratoLuz: ""
    property string _ratoNm: ""
    onEncendidaChanged: if (!encendida) _ratoLuz = ""

    // ── Luz nocturna ──
    Column {
        visible: d.tipo === "luz"; width: d.width; spacing: 10
        Texto { text: !d.encendida ? Idioma.t("Apagada") : d.noche.apagar ? Idioma.t("Se apaga sola a las {hora}", { hora: Tema.horaDe(d.noche.apagar.slice(11, 16)) }) : Idioma.t("Encendida")
                estilo: "meta"; color: Tema.textoSecundario }
        Deslizador { width: d.width; tipo: "brillo"; icono: "sol"; minimo: 10; maximo: 100; paso: 1
                     valor: d.noche.intensidad
                     formato: v => Idioma.t("{n} % más cálida", { n: Math.round(v) })
                     onCambiado: v => Estado.ordenArrastre(["pantalla", "luz-intensidad", String(Math.round(v))])
                     onSoltado: (v, a) => d.pedir("luz", ["pantalla", "luz-intensidad", String(Math.round(v)), "--antes=" + Math.round(a)]) }
        Texto { text: Idioma.t("Encender un rato"); estilo: "meta"; color: Tema.textoSecundario }
        Flow { width: d.width; spacing: 6
            Repeater { model: [["30min", Idioma.t("30 min")], ["1h", Idioma.t("1 hora")], ["2h", Idioma.t("2 horas")], ["mañana", Idioma.t("Hasta mañana")]]
                Chip { required property var modelData; texto: modelData[1]; icono: "luna"
                       elegido: d.encendida && !!d.noche.apagar && d._ratoLuz === modelData[0]
                       onPulsado: { d._ratoLuz = modelData[0]; d.pedir("luz", ["pantalla", "luz-nocturna", "hasta", modelData[0]]) } } } }
        Texto { width: d.width; wrapMode: Text.WordWrap; estilo: "meta"; color: Tema.textoSecundario
                text: d.noche.horario === "sol" ? Idioma.t("Se enciende sola al ponerse el sol.") : d.noche.horario === "fijo" ? Idioma.t("Se enciende sola de {desde} a {hasta}.", { desde: Tema.horaDe(d.noche.desde), hasta: Tema.horaDe(d.noche.hasta) }) : Idioma.t("Solo se enciende cuando tú la enciendes.") }
    }

    // ── No molestar ──
    Column {
        visible: d.tipo === "nm"; width: d.width; spacing: 10
        Texto { text: !Avisos.noMolestar ? Idioma.t("Los avisos llegan normalmente") : Avisos.noMolestarHasta ? Idioma.t("Activado hasta las {hora}", { hora: Avisos.noMolestarHasta }) : Idioma.t("Activado hasta que lo apagues")
                estilo: "meta"; color: Tema.textoSecundario }
        Flow { width: d.width; spacing: 6
            Repeater { model: [["hasta", "1h", Idioma.t("1 hora")], ["hasta", "mañana", Idioma.t("Hasta mañana")], ["sí", "", Idioma.t("Sin límite")]]
                Chip { required property var modelData; texto: modelData[2]; icono: "luna"
                       elegido: Avisos.noMolestar && ((modelData[0] === "sí" && !Avisos.noMolestarHasta) || (!!Avisos.noMolestarHasta && d._ratoNm === modelData[1]))
                       onPulsado: { d._ratoNm = modelData[1]; d.pedir("nm", ["avisos", "no-molestar"].concat(modelData[1] ? [modelData[0], modelData[1]] : [modelData[0]])) } } } }
        Texto { text: Idioma.t("Cada día"); estilo: "meta"; color: Tema.textoSecundario }
        Flow { width: d.width; spacing: 6
            Repeater { model: { const l = ["no", "22:00-07:00", "23:00-07:00", "00:00-08:00"]; return d.horarioNm && l.indexOf(d.horarioNm) < 0 ? l.concat([d.horarioNm]) : l }
                Chip { required property string modelData; texto: modelData === "no" ? Idioma.t("A mano") : Idioma.t("{desde} a {hasta}", { desde: Tema.horaDe(modelData.split("-")[0]), hasta: Tema.horaDe(modelData.split("-")[1]) })
                       elegido: (d.horarioNm || "no") === modelData
                       onPulsado: d.pedir("nm", ["avisos", "no-molestar-horario", modelData]) } } }
    }
    Boton { mini: true; tipo: "secundario"; texto: Idioma.t("Más en Ajustes")
            onPulsado: Estado.abrirAjustes(d.tipo === "luz" ? "pantallas" : "avisos", d.tipo === "luz" ? "luz" : "nm") }
}
