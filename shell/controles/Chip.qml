// SPDX-License-Identifier: GPL-3.0-or-later
// Chip (03 §8.4): alto 32 (filtro 26), borde borde_vidrio; elegido, relleno de acento a 0.26.
// Sobre el fondo de Inicio usa chip_tablero a 0.47 (0.67 con el puntero; 03 §5.4).
import QtQuick
import Quickshell.Widgets
import qs.comun

Item {
    id: c
    property string texto
    property string icono
    property string imagen                 // el ícono de una app (ruta o nombre del tema), en vez de uno de Aunori
    property bool elegido: false
    property bool filtro: false
    property bool sobreFondo: false
    property bool simEncima: false
    signal pulsado()
    activeFocusOnTab: true
    Keys.onReturnPressed: { toque.tocar(); onda.lanzar(); c.pulsado() }
    Keys.onSpacePressed: { toque.tocar(); onda.lanzar(); c.pulsado() }
    AnilloFoco { radio: height / 2; mostrar: c.activeFocus; z: 10 }
    readonly property bool encima: zona.containsMouse || simEncima
    implicitHeight: filtro ? 26 : 32
    implicitWidth: fila.implicitWidth + (filtro ? 20 : 28)
    Toque { id: toque; pulsado: zona.pressed }   // el toque de Aunori: se hunde y sube con un rebote medido (04 §1.8)

    Rectangle {
        anchors.fill: parent
        radius: height / 2
        // elegido: relleno del acento (no un anillo, que se confunde con el foco)
        color: c.elegido ? Tema.alfa(Tema.acento, c.encima ? 0.34 : 0.26)
             : c.sobreFondo ? Tema.alfa(Tema.chipTablero, c.encima ? 0.67 : 0.47)
             : Tema.alfa(Tema.tinte, c.encima ? 0.10 : 0.05)
        border.width: 1
        border.color: c.elegido ? Tema.alfa(Tema.acento, 0.55) : Tema.alfa(Tema.bordeVidrio, 0.16)
        Behavior on color { MovColor { clave: "hover" } }
        Behavior on border.color { MovColor { clave: "hover" } }
        Rectangle {   // filo de luz del elegido
            visible: c.elegido
            x: parent.height / 2; y: 1; width: Math.max(0, parent.width - parent.height); height: 1
            gradient: Gradient { orientation: Gradient.Horizontal
                GradientStop { position: 0; color: "transparent" }
                GradientStop { position: 0.5; color: Tema.alfa(Tema.especular, 0.40) }
                GradientStop { position: 1; color: "transparent" } }
        }
    }
    Row {
        id: fila
        anchors.centerIn: parent
        spacing: 6
        Icono { visible: c.icono !== ""; nombre: c.icono; lado: c.filtro ? 13 : 15; anchors.verticalCenter: parent.verticalCenter }
        IconoImagen { visible: c.imagen !== ""; source: c.imagen; implicitSize: c.filtro ? 15 : 18; anchors.verticalCenter: parent.verticalCenter }
        Texto { text: c.texto; estilo: c.filtro ? "meta" : "control"; anchors.verticalCenter: parent.verticalCenter
                font.weight: c.elegido ? 700 : 500
                color: c.elegido ? Tema.textoVivo : Tema.texto }
    }
    Onda { id: onda; radio: c.height / 2; color: Tema.brilloFin; fuerza: 0.22 }
    MouseArea { id: zona; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: ev => { onda.lanzar(ev.x, ev.y); c.pulsado() } }
}
