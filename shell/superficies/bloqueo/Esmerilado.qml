// SPDX-License-Identifier: GPL-3.0-or-later
// Vidrio esmerilado dentro de una sola ventana (03 §5.1): en el escritorio lo de atrás lo desenfoca Hyprland, pero
// aquí el paisaje y la tarjeta son la misma superficie. Toma el trozo de paisaje que tapa, a un cuarto de tamaño, y
// lo desenfoca con la forma de la tarjeta; encima, el Vidrio de siempre.
import QtQuick
import QtQuick.Effects
import qs.comun

Item {
    id: e
    required property Item paisaje
    property real escala: 1                      // la del lienzo donde está, respecto al paisaje
    property real radio: Tema.radios.panel
    default property alias contenido: vidrio.contenido

    ShaderEffectSource {
        id: copia
        anchors.fill: parent
        visible: false
        sourceItem: Tema.conEfectos && e.visible ? e.paisaje : null
        // su lugar en el paisaje, sumando el de cada pieza que lo contiene: así se vuelve a medir si cualquiera se
        // mueve (mapToItem no avisa) y no cuenta el pequeño viaje de la entrada
        sourceRect: {
            let x = 0, y = 0
            for (let p = e; p && p !== e.paisaje.parent; p = p.parent) { x += p.x; y += p.y }
            return Qt.rect(x * e.escala, y * e.escala, e.width * e.escala, e.height * e.escala)
        }
        textureSize: Qt.size(Math.max(1, Math.round(width / 4)), Math.max(1, Math.round(height / 4)))
    }
    Rectangle { id: forma; anchors.fill: parent; radius: e.radio; visible: false; layer.enabled: true }
    MultiEffect {
        anchors.fill: parent
        visible: Tema.conEfectos
        source: copia
        autoPaddingEnabled: false
        blurEnabled: true; blur: 1; blurMax: 16; saturation: 0.15
        maskEnabled: true; maskSource: forma; maskThresholdMin: 0.5; maskSpreadAtMin: 1
    }
    // detrás solo hay paisaje, nunca letras: puede dejar pasar más luz que un panel sobre ventanas
    Vidrio { id: vidrio; anchors.fill: parent; radio: e.radio; elevado: true; flotante: true; conHalo: false; traslucido: true
             alfa: Tema.conEfectos && !Tema.contraste ? 0.46 : -1 }
}
