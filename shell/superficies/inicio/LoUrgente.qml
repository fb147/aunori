// SPDX-License-Identifier: GPL-3.0-or-later
// Lo más urgente, bajo el saludo de Inicio (12 §11.8): una sola cosa, con su día. Lo de hoy o mañana tiene un halo que respira
// en la pantalla que se usa (en otra, encendido y quieto);
// nunca en rojo. Un toque la abre en Aunori web. Si nada urge, no está.
import QtQuick
import qs.comun

Item {
    id: u
    readonly property var cosa: Rumbo.urge
    readonly property var el: cosa && cosa.elemento ? Estado.elementos.find(e => e.id === cosa.elemento) || null : null
    readonly property bool ya: Rumbo.nivel(cosa) >= 3
    property real tope: 900
    property bool enUso: true
    width: caja.width; height: caja.height

    Rectangle {
        id: halo
        anchors { fill: caja; margins: -4 }
        radius: height / 2; color: "transparent"
        border.width: 4; border.color: Tema.alfa(Tema.acento, 0.30)
        visible: u.ya
        opacity: 1 - 0.75 * aliento.va(Tema.tiempo("latido") || 1)
        Vaiven {   // a pasos: una animación normal redibujaba Inicio entero 240 veces por segundo, y eran 23 W
            id: aliento
            property bool aMedias: false      // al dejar de usarse la pantalla, el aliento empezado se termina
            interval: Tema.espera("paso_suave")
            running: u.ya && u.visible && !Tema.reducido && Tema.conEfectos && (u.enUso || aMedias)
            onTriggered: aMedias = va(Tema.tiempo("latido") || 1) > 0.02
        }
    }
    Vidrio {
        id: caja
        width: Math.min(u.tope, fila.implicitWidth + 32); height: 42; radio: 21
        Row {
            id: fila
            x: 16; anchors.verticalCenter: parent.verticalCenter; spacing: 10
            Icono { nombre: !u.cosa ? "" : u.cosa.clase === "examen" ? "libro" : u.cosa.clase === "meta" ? "lugar" : "hecho"; lado: 17; anchors.verticalCenter: parent.verticalCenter }
            Texto { id: que; width: Math.min(implicitWidth, u.tope - 32 - 27 - cuando.implicitWidth - 10); elide: Text.ElideRight; anchors.verticalCenter: parent.verticalCenter
                    text: !u.cosa ? "" : u.cosa.texto + (u.el ? " · " + u.el.nombre : ""); estilo: "control"; font.weight: 700; color: Tema.textoVivo }
            Texto { id: cuando; anchors.verticalCenter: parent.verticalCenter; estilo: "control"; color: u.ya ? Tema.acento : Tema.textoFuerte
                    text: !u.cosa ? "" : Rumbo.cuando(u.cosa.fecha) + (u.cosa.falta ? " · " + Idioma.t("le falta algo") : u.cosa.lista ? " · " + Idioma.t("falta entregarla") : "") }
        }
        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: Rumbo.abrir(u.cosa.clase === "examen" ? "examen" : "pendiente", u.cosa.id) }
    }
}
