// SPDX-License-Identifier: GPL-3.0-or-later
// Una pieza de Inicio que entra en cascada (04 §5.2): espera «orden × 60 ms», luego sube 26 px,
// crece de 0.96 a 1 y aparece en «cascada» (480 ms, curva entra). Con movimiento reducido, solo
// el fundido corto. «llegada» cambia cada vez que se llega a Inicio: la cascada se repite.
import QtQuick
import qs.comun

Item {
    id: p
    property int orden: 0
    property int llegada: 0
    property int lugar: 1e6             // su turno en Encaje; lo que no lo dice va al final
    default property alias contenido: caja.data
    implicitWidth: caja.childrenRect.width
    implicitHeight: caja.childrenRect.height

    property real t: 0
    onLlegadaChanged: entrar()
    Component.onCompleted: entrar()
    function entrar() {
        anim.stop(); t = 0
        espera.interval = Tema.reducido ? 0 : 320 + orden * 60
        espera.restart()
    }
    Timer { id: espera; onTriggered: anim.start() }
    NumberAnimation { id: anim; target: p; property: "t"; from: 0; to: 1
                      duration: Tema.tiempo("cascada"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") }

    // ya a la vista, si otra tarjeta crece, llega o se va, esta se corre a su sitio nuevo en vez de saltar
    Behavior on x { enabled: p.t === 1; Mov { clave: "paneles"; curvaNombre: "entra" } }
    Behavior on y { enabled: p.t === 1; Mov { clave: "paneles"; curvaNombre: "entra" } }

    Item {
        id: caja
        width: p.width; height: p.height
        opacity: p.t
        transform: [
            Translate { y: Tema.reducido ? 0 : 26 * (1 - p.t) },
            Scale { origin.x: caja.width / 2; origin.y: caja.height / 2
                    xScale: Tema.reducido ? 1 : 0.96 + 0.04 * p.t; yScale: xScale }
        ]
    }
}
