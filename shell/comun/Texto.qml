// SPDX-License-Identifier: GPL-3.0-or-later
// Texto con la escala fija de 03 §4 (ocho tamaños; ningún componente inventa otro).
import QtQuick

Text {
    property string estilo: "base"      // reloj · reloj_bloqueo · saludo · titulo_vacio · titulo_panel · control · base · meta · tecla
    property bool tabular: false        // cifras tabulares en relojes, porcentajes y contadores
    readonly property var _l: (Tema.letra || {})[estilo] || ({ px: 14.7, peso: 400 })
    font.family: Tema.letra.familia || "Nunito"
    font.pointSize: _l.px * 0.75 * Tema.escalaTexto        // admite 14.7 y 10.5 px (pixelSize solo enteros)
    font.weight: _l.peso
    font.features: tabular ? { "tnum": 1 } : {}
    color: Tema.texto
    textFormat: Text.PlainText          // nombres de apps, avisos y archivos nunca se leen como HTML; quien quiera formato lo pide
    renderType: Text.NativeRendering
}
