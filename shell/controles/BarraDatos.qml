// SPDX-License-Identifier: GPL-3.0-or-later
// Barra de datos (03 §8.6): pista de 8 px con sombra interior, relleno acento → acento2 con
// resplandor, y un barrido blanco que cruza el relleno cuando cambia el valor y al entrar el
// puntero. Nunca en bucle. Estados: «bajo» (aviso → error) y «cargando» (exito).
import QtQuick
import qs.comun

Item {
    id: b
    property real valor: 0.5               // 0–1
    property string estado: ""             // "" · bajo · cargando
    property bool barre: true              // false: el avance de algo que cambia cada segundo (barrería sin parar)
    property bool desliza: true            // false: con cada lectura cambia de una vez, sin animar el ancho
    implicitWidth: 220; implicitHeight: 8
    readonly property color c1: estado === "bajo" ? Tema.aviso : (estado === "cargando" ? Tema.exito : Tema.acento)
    readonly property color c2: estado === "bajo" ? Tema.error : (estado === "cargando" ? Tema.mezcla(Tema.exito, Tema.brilloFin, 0.4) : Tema.acento2)

    Rectangle {   // pista con sombra interior
        anchors.fill: parent; radius: 4
        color: Tema.alfa(Tema.tinte, 0.08)
        Rectangle {
            anchors.fill: parent; radius: 4
            gradient: Gradient {
                GradientStop { position: 0; color: Tema.alfa(Tema.sombra, 0.6) }
                GradientStop { position: 0.6; color: "transparent" }
            }
        }
    }
    Rectangle {   // resplandor: una cápsula más ancha y tenue (sin efecto en vivo: el relleno cambia de ancho)
        visible: Tema.conEfectos && b.valor > 0
        x: -2; y: -2; width: relleno.width + 4; height: b.height + 4; radius: height / 2
        color: Tema.alfa(b.c1, 0.22 * Tema.luz)
    }
    Item {
        id: relleno
        width: Math.max(b.height, Math.round(b.valor * b.width)); height: b.height      // en puntos enteros: un cambio que no se ve no se anima
        Behavior on width { enabled: b.desliza; Mov { clave: "paneles"; curvaNombre: "entra" } }
        clip: true
        Relleno { width: b.width; height: b.height; radio: 4; angulo: 90; desde: b.c1; hasta: b.c2 }
        Rectangle {   // barrido
            id: franja
            width: 28; height: parent.height
            x: -width
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop { position: 0; color: "transparent" }
                GradientStop { position: 0.5; color: Tema.alfa(Tema.blanco, 0.45) }
                GradientStop { position: 1; color: "transparent" }
            }
            visible: barrido.running
        }
    }
    NumberAnimation { id: barrido; target: franja; property: "x"; from: -franja.width; to: relleno.width; duration: Tema.tiempo("barrido"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
    function barrer() { if (Tema.conEfectos) barrido.restart() }
    onValorChanged: if (barre) barrer()
    HoverHandler { onHoveredChanged: if (hovered) b.barrer() }
}
