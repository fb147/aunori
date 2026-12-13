// SPDX-License-Identifier: GPL-3.0-or-later
// Panel de la galería: paisaje, variante, hora, efectos y movimiento reducido.
import QtQuick
import QtQuick.Layouts
import qs.comun
import qs.controles

Vidrio {
    id: p
    elevado: true
    flotante: true
    readonly property var orden: Tema.indice.orden || []
    readonly property var info: (Tema.indice.paisajes || {})[Tema.paisaje] || ({ nombre: "", lema: "", variantes: [] })
    function hora(m) { return Math.floor(m / 60) + ":" + String(m % 60).padStart(2, "0") }

    ColumnLayout {
        x: 22; y: 22
        width: p.width - 44
        spacing: 12
        Texto { text: "Galería de Aunori"; estilo: "saludo"; color: Tema.textoVivo }
        Texto { Layout.fillWidth: true; text: p.info.lema; wrapMode: Text.WordWrap; color: Tema.textoSecundario }

        Texto { text: "Paisaje"; estilo: "meta"; color: Tema.textoTenue; Layout.topMargin: 6 }
        Flow {
            Layout.fillWidth: true
            spacing: 6
            Repeater {
                model: p.orden
                Chip {
                    required property string modelData
                    texto: Tema.indice.paisajes[modelData].nombre
                    elegido: Tema.paisaje === modelData
                    onPulsado: Tema.paisaje = modelData
                }
            }
        }
        Texto { text: "Variante de acento"; estilo: "meta"; color: Tema.textoTenue }
        Segmentado {
            opciones: p.info.variantes
            actual: Tema.variante
            onElegido: i => Tema.variante = i
        }
        Texto { text: "Hora del día"; estilo: "meta"; color: Tema.textoTenue }
        Deslizador {
            id: hora
            Layout.fillWidth: true
            tipo: "brillo"
            icono: Tema.noche > 0.5 ? "luna" : "brillo"
            valor: Tema.minuto / 14.4
            etiqueta: p.hora(Tema.minuto)
            onCambiado: v => Tema.minutoFijo = Math.round(v * 14.4 / 15) * 15
        }
        RowLayout {
            Layout.fillWidth: true
            Texto { Layout.fillWidth: true; text: "sol " + Tema.sol.toFixed(0) + "° · crepúsculo " + Math.round(Tema.crepusculo * 100) + " % · noche " + Math.round(Tema.noche * 100) + " %"; estilo: "meta"; color: Tema.textoSecundario; tabular: true }
            Boton { mini: true; tipo: "secundario"; texto: "Ahora"; onPulsado: Tema.minutoFijo = -1 }
        }
        Flow {
            Layout.fillWidth: true
            spacing: 6
            Repeater {
                model: [["7:00", 420], ["13:00", 780], ["18:40", 1120], ["19:00", 1140], ["23:00", 1380]]
                Chip { required property var modelData; filtro: true; texto: modelData[0]; elegido: Tema.minuto === modelData[1]; onPulsado: Tema.minutoFijo = modelData[1] }
            }
        }
        Texto { text: "Luz y movimiento"; estilo: "meta"; color: Tema.textoTenue; Layout.topMargin: 6 }
        Segmentado {
            readonly property var niveles: ["fuerte", "equilibrado", "suave", "ninguno"]
            opciones: ["Fuerte", "Equilibrado", "Suave", "Ninguno"]
            actual: niveles.indexOf(Tema.nivel)
            onElegido: i => Tema.nivel = niveles[i]
        }
        RowLayout {
            Layout.fillWidth: true
            Texto { Layout.fillWidth: true; text: "Movimiento reducido" }
            Interruptor { encendido: Tema.reducido; onCambiado: v => Tema.reducido = v }
        }
        RowLayout {
            Layout.fillWidth: true
            Texto { Layout.fillWidth: true; text: "Los colores siguen la hora" }
            Interruptor { encendido: Tema.sigueHora; onCambiado: v => Tema.sigueHora = v }
        }
    }
}
