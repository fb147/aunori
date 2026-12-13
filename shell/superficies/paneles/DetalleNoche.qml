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
        Texto { text: !d.encendida ? "Apagada" : d.noche.apagar ? "Se apaga sola a las " + d.noche.apagar.slice(11, 16) : "Encendida"
                estilo: "meta"; color: Tema.textoSecundario }
        Deslizador { width: d.width; tipo: "brillo"; icono: "sol"; minimo: 10; maximo: 100; paso: 1
                     valor: d.noche.intensidad
                     formato: v => Math.round(v) + " % más cálida"
                     onCambiado: v => Estado.ordenArrastre(["pantalla", "luz-intensidad", String(Math.round(v))])
                     onSoltado: v => d.pedir("luz", ["pantalla", "luz-intensidad", String(Math.round(v))]) }
        Texto { text: "Encender un rato"; estilo: "meta"; color: Tema.textoSecundario }
        Flow { width: d.width; spacing: 6
            Repeater { model: [["30min", "30 min"], ["1h", "1 hora"], ["2h", "2 horas"], ["mañana", "Hasta mañana"]]
                Chip { required property var modelData; texto: modelData[1]; icono: "luna"
                       elegido: d.encendida && !!d.noche.apagar && d._ratoLuz === modelData[0]
                       onPulsado: { d._ratoLuz = modelData[0]; d.pedir("luz", ["pantalla", "luz-nocturna", "hasta", modelData[0]]) } } } }
        Texto { width: d.width; wrapMode: Text.WordWrap; estilo: "meta"; color: Tema.textoSecundario
                text: d.noche.horario === "sol" ? "Se enciende sola al ponerse el sol." : d.noche.horario === "fijo" ? "Se enciende sola de " + d.noche.desde + " a " + d.noche.hasta + "." : "Solo se enciende cuando tú la enciendes." }
    }

    // ── No molestar ──
    Column {
        visible: d.tipo === "nm"; width: d.width; spacing: 10
        Texto { text: !Avisos.noMolestar ? "Los avisos llegan normalmente" : Avisos.noMolestarHasta ? "Activado hasta las " + Avisos.noMolestarHasta : "Activado hasta que lo apagues"
                estilo: "meta"; color: Tema.textoSecundario }
        Flow { width: d.width; spacing: 6
            Repeater { model: [["hasta", "1h", "1 hora"], ["hasta", "mañana", "Hasta mañana"], ["sí", "", "Sin límite"]]
                Chip { required property var modelData; texto: modelData[2]; icono: "luna"
                       elegido: Avisos.noMolestar && ((modelData[0] === "sí" && !Avisos.noMolestarHasta) || (!!Avisos.noMolestarHasta && d._ratoNm === modelData[1]))
                       onPulsado: { d._ratoNm = modelData[1]; d.pedir("nm", ["avisos", "no-molestar"].concat(modelData[1] ? [modelData[0], modelData[1]] : [modelData[0]])) } } } }
        Texto { text: "Cada día"; estilo: "meta"; color: Tema.textoSecundario }
        Flow { width: d.width; spacing: 6
            Repeater { model: ["no", "22:00-07:00", "23:00-07:00", "00:00-08:00"]
                Chip { required property string modelData; texto: modelData === "no" ? "A mano" : modelData.replace("-", " a ")
                       elegido: (d.horarioNm || "no") === modelData
                       onPulsado: d.pedir("nm", ["avisos", "no-molestar-horario", modelData]) } } }
    }
    Boton { mini: true; tipo: "secundario"; texto: "Más en Ajustes"
            onPulsado: Estado.abrirAjustes(d.tipo === "luz" ? "pantallas" : "avisos", d.tipo === "luz" ? "Luz nocturna" : "No molestar") }
}
