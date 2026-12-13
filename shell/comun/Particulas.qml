// SPDX-License-Identifier: GPL-3.0-or-later
// Ráfagas de partículas (04 §7.1). Cada partícula es una chispa de luz: un núcleo blanco con forma
// de rombo (cuatro puntas, como un destello), un punto brillante y su resplandor suave en
// brillo_fin → acento. Vive 520–900 ms, escala de 0.6–1.9 a 0 girando apenas, con un retraso de
// 0–90 ms y la curva «entra». Todo son rectángulos: la gráfica los dibuja de una vez, sin teselar
// curvas en la CPU. Ráfaga finita: cada chispa se destruye al terminar. Sin partículas con efectos
// «ninguno» o movimiento reducido.
import QtQuick

Item {
    id: p
    // modo: "quitar" (suben 30–110 px, ±40 a los lados), "agregar" (±60 × ±45),
    // "gesto" (siguen la dirección dx, dy, ±30), "punta" (chispas cortas ±24 × ±18, para controles)
    function rafaga(x, y, cuantas, modo, dx, dy) {
        if (!Tema.conEfectos || Tema.reducido) return
        for (let i = 0; i < cuantas; i++) {
            let tx, ty
            if (modo === "agregar") { tx = (Math.random() * 2 - 1) * 60; ty = (Math.random() * 2 - 1) * 45 }
            else if (modo === "punta") { tx = (Math.random() * 2 - 1) * 24; ty = (Math.random() * 2 - 1) * 18 }
            else if (modo === "gesto") {
                const n = Math.hypot(dx || 0, dy || 0) || 1, d = 40 + Math.random() * 70
                tx = (dx / n) * d + (Math.random() * 2 - 1) * 30; ty = (dy / n) * d + (Math.random() * 2 - 1) * 30
            } else { tx = (Math.random() * 2 - 1) * 40; ty = -(30 + Math.random() * 80) }
            const corta = modo === "punta"
            chispa.createObject(p, { x0: x, y0: y, tx: tx, ty: ty,
                                     e0: corta ? 0.5 + Math.random() * 0.8 : 0.6 + Math.random() * 1.3,
                                     giro: (Math.random() * 2 - 1) * 70,
                                     vida: corta ? 380 + Math.random() * 260 : 520 + Math.random() * 380,
                                     retraso: Math.random() * (corta ? 40 : 90) })
        }
    }

    Component {
        id: chispa
        Item {
            id: s
            property real x0; property real y0; property real tx; property real ty
            property real e0: 1; property real vida: 700; property real retraso: 0; property real giro: 0
            property real t: 0
            readonly property real lado: 18     // 5 px de núcleo + resplandor de 8 px a cada lado
            width: lado; height: lado
            x: x0 - lado / 2 + tx * t
            y: y0 - lado / 2 + ty * t
            scale: e0 * (1 - t)
            rotation: giro * t
            opacity: t < 0.12 ? t / 0.12 : 1
            // resplandor: dos discos suaves superpuestos (falsa caída radial, barata)
            Rectangle {
                anchors.centerIn: parent
                width: s.lado; height: s.lado; radius: width / 2
                color: Tema.alfa(Tema.acento, 0.16 * Tema.luz)
            }
            Rectangle {
                anchors.centerIn: parent
                width: s.lado * 0.62; height: width; radius: width / 2
                color: Tema.alfa(Tema.brilloFin, 0.42)
            }
            // destello de cuatro puntas: dos cápsulas finas cruzadas
            Rectangle {
                anchors.centerIn: parent
                width: s.lado * 0.86; height: 1.6; radius: 0.8
                color: Tema.alfa(Tema.blanco, 0.85)
            }
            Rectangle {
                anchors.centerIn: parent
                width: 1.6; height: s.lado * 0.86; radius: 0.8
                color: Tema.alfa(Tema.blanco, 0.85)
            }
            // núcleo en rombo
            Rectangle {
                anchors.centerIn: parent
                width: 4.4; height: 4.4
                rotation: 45
                antialiasing: true
                color: Tema.alfa(Tema.blanco, 0.95)
            }
            SequentialAnimation {
                running: true
                PauseAnimation { duration: s.retraso }
                NumberAnimation { target: s; property: "t"; to: 1; duration: s.vida; easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") }
                ScriptAction { script: s.destroy() }
            }
        }
    }
}
