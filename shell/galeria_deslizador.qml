// SPDX-License-Identifier: GPL-3.0-or-later
// Banco de prueba del deslizador (03 §8.5): lo arrastra con un puntero simulado, sin ventana a la vista, y comprueba
// que al soltar diga el valor final y de dónde partió. Lo corre pruebas/f06-barras/deslizador.sh.
import QtQuick
import QtTest
import Quickshell
import qs.comun
import qs.controles

ShellRoot {
    FloatingWindow {
        id: w
        implicitWidth: 300; implicitHeight: 80
        color: Tema.fondo
        property real real_: 20              // el volumen de verdad: sigue al deslizador mientras se arrastra
        property var dichos: []
        property int malos: 0
        Deslizador {
            id: d; x: 20; y: 20; width: 200; valor: w.real_
            onCambiado: v => w.real_ = v
            onSoltado: (v, a) => w.dichos = w.dichos.concat([[Math.round(v), Math.round(a)]])
        }
        TestEvent { id: raton }
        function pulsar(x) { raton.mousePress(d, x, 19, Qt.LeftButton, Qt.NoModifier, 0) }
        function mover(x) { raton.mouseMove(d, x, 19, 0, Qt.LeftButton, Qt.NoModifier) }
        function soltar(x) { raton.mouseRelease(d, x, 19, Qt.LeftButton, Qt.NoModifier, 0) }
        function espero(que, lista) {
            if (JSON.stringify(dichos) !== JSON.stringify(lista)) { malos++; console.log("DESLIZADOR mal: " + que + " " + JSON.stringify(dichos) + ", no " + JSON.stringify(lista)) }
            dichos = []
        }
        // cada paso, con el tiempo que se le da al siguiente
        readonly property var pasos: [
            [() => pulsar(60), 60], [() => mover(120), 60], [() => mover(160), 60], [() => soltar(160), 700],
            [() => espero("arrastrar", [[80, 20]]), 10],
            [() => pulsar(40), 20], [() => soltar(40), 40], [() => pulsar(100), 20], [() => soltar(100), 700],
            [() => espero("dos toques seguidos son uno", [[50, 80]]), 1700],
            [() => { w.real_ = 33 }, 60], [() => pulsar(180), 20], [() => soltar(180), 700],
            [() => espero("tras cambiar por otro lado", [[90, 33]]), 10],
            [() => { console.log("DESLIZADOR " + (malos ? malos + " mal" : "bien")); Qt.quit() }, 10]]
        property int i: 0
        Timer { id: reloj; interval: 700; running: true; onTriggered: { const p = w.pasos[w.i++]; p[0](); if (w.i < w.pasos.length) { interval = p[1]; restart() } } }
    }
}
