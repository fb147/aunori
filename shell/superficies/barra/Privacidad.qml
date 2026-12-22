// SPDX-License-Identifier: GPL-3.0-or-later
// Micrófono, cámara y pantalla compartida (05 §2.3). Encendida, con el acento y un punto, mientras una app
// graba; tranquila, sin color, con el micrófono silenciado o si el asistente solo espera su nombre. Sin
// nada que decir no ocupa lugar. Clic: su panel, con quién lo usa. Clic medio: silenciar o encender.
import QtQuick
import qs.comun

Item {
    id: p
    readonly property bool activo: Microfono.enUso
    readonly property bool avisa: activo || Microfono.mudo || Microfono.esperaNombre
    // lo que ocupa ya asentada: con esto reparte la barra (05 §2.5), no con el ancho a media animación
    readonly property real meta: !avisa ? 0 : fila.implicitWidth + 16
    opacity: avisa ? 1 : 0
    visible: opacity > 0.01
    width: meta
    height: 26
    clip: width < meta
    activeFocusOnTab: avisa
    Keys.onReturnPressed: Estado.alternarPanel("microfono")
    Keys.onSpacePressed: Estado.alternarPanel("microfono")
    AnilloFoco { mostrar: p.activeFocus }
    Toque { pulsado: pz.pressed }   // el toque de Aunori: se hunde y sube con un rebote medido (04 §1.8)
    Behavior on opacity { Mov { clave: "hover" } }
    Behavior on width { Mov { clave: "crecer"; curvaNombre: "entra" } }

    Rectangle {
        anchors.fill: parent; radius: height / 2
        color: Tema.alfa(Tema.tinte, pz.containsMouse ? 0.14 : 0.06)
        Behavior on color { MovColor { clave: "hover" } }
    }
    Rectangle {   // alguien graba: se enciende
        anchors.fill: parent; radius: height / 2
        opacity: p.activo ? 1 : 0
        visible: opacity > 0.01
        Behavior on opacity { Mov { clave: "hover" } }
        gradient: Gradient { orientation: Gradient.Horizontal
            GradientStop { position: 0; color: Tema.alfa(Tema.acento, 0.85) } GradientStop { position: 1; color: Tema.alfa(Tema.acento2, 0.85) } }
    }
    Row {
        id: fila; anchors.centerIn: parent; spacing: 4
        Rectangle {
            visible: p.activo
            width: 5; height: 5; radius: 2.5; anchors.verticalCenter: parent.verticalCenter
            color: Tema.sobreAcento
            SequentialAnimation on opacity {
                // late tres veces al encenderse y se queda fijo: en una llamada larga, la barra no se redibuja sin parar
                running: p.activo && !Tema.reducido && Tema.conEfectos
                loops: 3
                onRunningChanged: if (!running) opacity = 1
                NumberAnimation { to: 0.35; duration: Tema.tiempo("latido"); easing.type: Easing.InOutQuad }
                NumberAnimation { to: 1; duration: Tema.tiempo("latido"); easing.type: Easing.InOutQuad }
            }
        }
        Icono { visible: Microfono.compartiendo; nombre: "pantalla"; lado: 14; color: Tema.sobreAcento; anchors.verticalCenter: parent.verticalCenter }
        Icono { visible: Microfono.camaras.length > 0; nombre: "video"; lado: 14; color: Tema.sobreAcento; anchors.verticalCenter: parent.verticalCenter }
        Icono { visible: Microfono.grabando.length > 0 || Microfono.mudo || Microfono.esperaNombre
                nombre: Microfono.mudo ? "microfono-mudo" : "microfono"; lado: p.activo ? 14 : 16
                color: p.activo ? Tema.sobreAcento : "transparent"; anchors.verticalCenter: parent.verticalCenter }
    }
    MouseArea {
        id: pz; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
        acceptedButtons: Qt.LeftButton | Qt.MiddleButton
        onClicked: ev => { if (ev.button === Qt.MiddleButton) Microfono.alternar(); else Estado.alternarPanel("microfono") }
    }
}
