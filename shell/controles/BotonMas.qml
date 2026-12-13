// SPDX-License-Identifier: GPL-3.0-or-later
// El (+) transparente (03 §8.2): caja de 46, radio 27 %. Con el puntero se enciende: fondo más
// denso, anillo de acento2 y resplandor de 18 px de acento. Etiqueta con el puntero o fija.
import QtQuick
import qs.comun
import QtQuick.Effects

Item {
    id: m
    property string etiqueta
    property bool etiquetaFija: false
    property bool simEncima: false
    signal pulsado()
    readonly property bool encima: zona.containsMouse || simEncima
    readonly property real lado: Tema.datos.mas ? Tema.datos.mas.caja : 46
    implicitWidth: Math.max(lado, etiqueta ? etq.implicitWidth : 0)
    implicitHeight: lado + (etiqueta ? 22 : 0)
    activeFocusOnTab: true

    Item {
        id: caja
        width: m.lado; height: m.lado
        anchors.horizontalCenter: parent.horizontalCenter
        opacity: m.encima ? 1 : 0.62
        scale: zona.pressed ? 0.94 : (m.encima ? 1.04 : 1)
        Behavior on opacity { Mov { clave: "hover" } }
        Behavior on scale { Mov { clave: "pulsar" } }
        readonly property real radio: m.lado * (Tema.datos.mas ? Tema.datos.mas.radio_pct : 27) / 100
        Loader {   // resplandor de acento con el puntero: solo existe mientras se ve
            anchors.fill: fondo
            active: m.encima && Tema.conEfectos
            sourceComponent: MultiEffect {
                source: fondo
                shadowEnabled: true
                shadowColor: Tema.alfa(Tema.acento, 0.45 * Tema.luz)
                shadowBlur: 0.56
                shadowVerticalOffset: 0
                shadowHorizontalOffset: 0
            }
        }
        Rectangle {
            id: fondo
            anchors.fill: parent
            radius: caja.radio
            color: Tema.alfa(Tema.tinte, m.encima ? 0.14 : 0.06)
            border.width: m.encima ? 1.5 : 1
            border.color: m.encima ? Tema.alfa(Tema.acento2, 0.45) : Tema.alfa(Tema.tinte, 0.20)
            Behavior on color { MovColor { clave: "hover" } }
            Behavior on border.color { MovColor { clave: "hover" } }
        }
        Icono { anchors.centerIn: parent; nombre: "mas"; lado: 22
                rotation: m.encima && !Tema.reducido ? 90 : 0   // el (+) gira un cuarto con el puntero
                Behavior on rotation { Mov { clave: "paneles"; curvaNombre: "entra" } } }
        AnilloFoco { radio: caja.radio; mostrar: m.activeFocus }
    }
    Texto {
        id: etq
        visible: m.etiqueta !== ""
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.top: caja.bottom
        anchors.topMargin: 6
        text: m.etiqueta
        estilo: "meta"
        color: Tema.textoSecundario
        opacity: m.etiquetaFija || m.encima ? 1 : 0
        Behavior on opacity { Mov { clave: "hover" } }
    }
    MouseArea { id: zona; anchors.fill: caja; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: m.pulsado() }
    Keys.onReturnPressed: m.pulsado()
}
