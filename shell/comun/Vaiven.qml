// SPDX-License-Identifier: GPL-3.0-or-later
// Un vaivén a pasos lentos (unos 11 por segundo) para lo diminuto que se mueve sin parar: las barritas de la música,
// el punto de «Grabando». Una animación normal redibuja la ventana entera a la frecuencia del monitor (hasta 240
// veces por segundo) para mover dos píxeles, y mientras dure la música eso es batería.
import QtQuick

Timer {
    property real t: 0                           // ms desde que empezó
    interval: Tema.espera("paso_lento"); repeat: true
    onRunningChanged: t = 0
    onTriggered: t += interval
    function va(ms) { return 0.5 - 0.5 * Math.cos(Math.PI * t / ms) }       // 0 → 1 → 0: cada ida dura «ms»
}
