// SPDX-License-Identifier: GPL-3.0-or-later
// Pestañas (03 §8.4): alto 32, radio 16, ícono en degradado. La elegida: acento 0.28 →
// acento2 0.18 con anillo interior de acento2 a 0.35. Una sola píldora se desliza de una pestaña a
// otra; el texto cambia de color con calma y la pestaña se hunde al pulsar.
import QtQuick
import qs.comun

Item {   // un Item con la fila dentro: el anillo de foco no puede ir dentro de una Row (la rompía)
    id: p
    property var opciones: []      // [{ texto, icono }]
    property int actual: 0
    activeFocusOnTab: true
    Keys.onLeftPressed: if (p.actual > 0) p.elegido(p.actual - 1)
    Keys.onRightPressed: if (p.actual < p.opciones.length - 1) p.elegido(p.actual + 1)
    AnilloFoco { radio: 12; mostrar: p.activeFocus; z: 10 }
    signal elegido(int i)
    implicitWidth: filaP.implicitWidth; implicitHeight: 32
    // al abrir, el estado aparece ya en su sitio; solo se anima lo que cambia después (04 §1.8)
    property bool _asentado: false
    Timer { running: !p._asentado; interval: Tema.espera("asentar"); onTriggered: p._asentado = true }
    width: implicitWidth; height: implicitHeight
    Relleno {   // la píldora de la elegida: se desliza entre pestañas
        readonly property Item el: rp.count > p.actual && p.actual >= 0 ? rp.itemAt(p.actual) : null
        visible: el !== null
        x: el ? el.x : 0; width: el ? el.width : 0; height: 32
        radio: 16
        angulo: 90
        desde: Tema.alfa(Tema.acento, 0.28); hasta: Tema.alfa(Tema.acento2, 0.18)
        borde: Tema.alfa(Tema.acento2, 0.35); grosor: 1
        Behavior on x { enabled: p._asentado; Mov { clave: "interruptor"; curvaNombre: "entra" } }
        Behavior on width { enabled: p._asentado; Mov { clave: "interruptor"; curvaNombre: "entra" } }
    }
    Row {
    id: filaP
    spacing: 4
    Repeater {
        id: rp
        model: p.opciones
        Item {
            id: pe
            required property var modelData
            required property int index
            readonly property bool sel: index === p.actual
            width: fila.implicitWidth + 28; height: 32
            Toque { pulsado: z.pressed }   // el toque de Aunori: se hunde y sube con un rebote medido (04 §1.8)
            Rectangle {
                anchors.fill: parent; radius: 16
                color: Tema.alfa(Tema.tinte, z.containsMouse && !pe.sel ? 0.07 : 0)
                Behavior on color { MovColor { clave: "hover" } }
            }
            Row {
                id: fila
                anchors.centerIn: parent
                spacing: 7
                Icono { visible: !!pe.modelData.icono; nombre: pe.modelData.icono || ""; lado: 16; anchors.verticalCenter: parent.verticalCenter }
                Texto { text: pe.modelData.texto; estilo: "control"; font.weight: 600; anchors.verticalCenter: parent.verticalCenter
                        color: pe.sel ? Tema.textoFuerte : Tema.textoSecundario
                        Behavior on color { MovColor { clave: "hover" } } }
            }
            Onda { id: ondaP; radio: 16; color: Tema.brilloFin; fuerza: 0.22 }
            MouseArea { id: z; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                        onClicked: ev => { ondaP.lanzar(ev.x, ev.y); p.actual = pe.index; p.elegido(pe.index) } }
        }
    }
}
}
