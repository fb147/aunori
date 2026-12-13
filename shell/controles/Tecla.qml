// SPDX-License-Identifier: GPL-3.0-or-later
// Tecla dibujada (03 §8.8): 10.5 px peso 600, separación 2 × 6, radio 6, degradado vertical
// tinte 0.20 → 0.07, borde tinte 0.22 y sombra 0 2 0. «grande» (captura de combinaciones): 14 px, radio 9.
import QtQuick
import qs.comun

Item {
    id: t
    property string texto
    property bool grande: false
    readonly property real radio: grande ? 9 : 6
    implicitWidth: Math.max(implicitHeight, et.implicitWidth + (grande ? 20 : 12))
    implicitHeight: et.implicitHeight + (grande ? 10 : 4)
    Rectangle { anchors.fill: parent; anchors.topMargin: 2; anchors.bottomMargin: -2; radius: t.radio; color: Tema.alfa(Tema.sombra, 0.55) }
    Rectangle {
        anchors.fill: parent
        radius: t.radio
        border.width: 1; border.color: Tema.alfa(Tema.tinte, 0.22)
        gradient: Gradient {
            GradientStop { position: 0; color: Tema.mezcla(Tema.ventana, Tema.tinte, 0.20) }
            GradientStop { position: 1; color: Tema.mezcla(Tema.ventana, Tema.tinte, 0.07) }
        }
    }
    Texto {
        id: et
        anchors.centerIn: parent
        text: t.texto
        estilo: t.grande ? "control" : "tecla"
        font.weight: 600
        color: Tema.textoFuerte
    }
}
