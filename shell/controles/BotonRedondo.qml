// SPDX-License-Identifier: GPL-3.0-or-later
// Botón redondo de 24 px del modo editar (09 §2.2, §3.4): (−) en rojo para quitar, flechas en
// acento para ordenar. Degradado, borde claro y un poco más grande con el puntero.
import QtQuick
import qs.comun

Rectangle {
    id: r
    property string icono
    property bool peligro
    signal pulsado()
    activeFocusOnTab: true
    Keys.onReturnPressed: { onda.lanzar(); r.pulsado() }
    Keys.onSpacePressed: { onda.lanzar(); r.pulsado() }
    AnilloFoco { radio: width / 2; mostrar: r.activeFocus; z: 10 }
    width: 24; height: 24; radius: 12
    gradient: Gradient {
        GradientStop { position: 0; color: Tema.mezcla(r.peligro ? Tema.error : Tema.acento, Tema.blanco, 0.25) }
        GradientStop { position: 1; color: r.peligro ? Tema.error : Tema.acento }
    }
    border.width: 1; border.color: Tema.alfa(Tema.blanco, zr.containsMouse ? 0.70 : 0.35)
    Behavior on border.color { MovColor { clave: "hover" } }
    scale: zr.pressed ? 0.92 : 1
    Behavior on scale { Mov { clave: zr.pressed ? "pulsar" : "hover" } }
    Onda { id: onda; recortar: false; color: r.peligro ? Tema.error : Tema.brilloFin }
    Icono { anchors.centerIn: parent; nombre: r.icono; lado: 12; color: Tema.blanco }
    MouseArea { id: zr; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: { onda.lanzar(); r.pulsado() } }
}
