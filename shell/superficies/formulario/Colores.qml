// SPDX-License-Identifier: GPL-3.0-or-later
// Elegir un color de elemento o de entorno (03 §3.5): las 12 muestras con nombre. La elegida
// lleva un anillo de acento2; con Tab se llega a cada una e Intro la elige.
import QtQuick
import qs.comun

Flow {
    id: c
    property string elegido
    property var ocupados: []          // los que ya usan otros elementos del entorno: se atenúan
    signal elige(string nombre)
    spacing: 6

    Repeater {
        model: Estado.modelos.colores || []
        Item {
            id: m
            required property string modelData
            width: 28; height: 28
            activeFocusOnTab: true
            Keys.onReturnPressed: c.elige(modelData)
            Keys.onSpacePressed: c.elige(modelData)
            readonly property color base: Tema.elemento(modelData)
            Rectangle {
                anchors.fill: parent; radius: 14
                opacity: c.ocupados.indexOf(m.modelData) >= 0 && c.elegido !== m.modelData ? 0.45 : 1
                gradient: Gradient {
                    GradientStop { position: 0; color: Tema.mezcla(m.base, Tema.blanco, 0.30 * Tema.luz) }
                    GradientStop { position: 1; color: Tema.mezcla(m.base, Tema.fondo, 0.25) }
                }
                border.width: c.elegido === m.modelData ? 2 : 1
                border.color: c.elegido === m.modelData ? Tema.acento2 : Tema.alfa(Tema.blanco, 0.25)
                scale: zona.pressed ? 0.92 : (zona.containsMouse ? 1.08 : 1)
                Behavior on scale { Mov { clave: zona.pressed ? "pulsar" : "hover"; curvaNombre: zona.pressed ? "calma" : "rebote" } }
            }
            AnilloFoco { mostrar: m.activeFocus; radio: 14 }
            MouseArea { id: zona; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                        onClicked: c.elige(m.modelData) }
        }
    }
}
