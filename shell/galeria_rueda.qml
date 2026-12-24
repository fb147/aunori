// SPDX-License-Identifier: GPL-3.0-or-later
// Banco de prueba de la rueda del ratón (03 §8.10): la gira con pasos enteros y con los de alta precisión (ocho por muesca),
// sin ventana a la vista. Los dos avanzan lo mismo, despacio o rápido. Lo corre pruebas/f06-barras/rueda.sh.
import QtQuick
import QtTest
import Quickshell
import qs.comun
import qs.controles

ShellRoot {
    FloatingWindow {
        id: w
        implicitWidth: 640; implicitHeight: 420
        color: Tema.fondo
        property int malos: 0
        property int mandados: 0
        Flickable {
            id: fuera; x: 0; y: 0; width: 300; height: 400; contentHeight: 9000; boundsBehavior: Flickable.StopAtBounds
            Rueda { id: rf }
            Rectangle { width: 300; height: 9000; color: Tema.fondo }
            ListView {      // una lista dentro de algo que también se desplaza: en su tope, sigue lo de afuera
                id: dentro; x: 0; y: 4100; width: 300; height: 200; model: 40; clip: true; boundsBehavior: Flickable.StopAtBounds
                Rueda { id: rd }
                delegate: Item { width: 300; height: 30; MouseArea { anchors.fill: parent; hoverEnabled: true } }
            }
        }
        Flickable { id: lado; x: 320; y: 0; width: 300; height: 60; contentWidth: 5000; contentHeight: height; boundsBehavior: Flickable.StopAtBounds
                    Rueda { id: rl; horizontal: true } }
        Deslizador { id: d; x: 320; y: 100; width: 200; valor: 50 }
        Muescas { id: cuenta }
        TestEvent { id: raton }
        function girar(it, x, y, giro) { raton.mouseWheel(it, x, y, Qt.NoButton, Qt.NoModifier, 0, giro, 0) }
        function igual(que, hay, va, margen) {
            const bien = Math.abs(hay - va) <= (margen || 1)
            if (!bien) malos++
            console.log("RUEDA " + (bien ? "ok" : "mal") + ": " + que + ": " + Math.round(hay) + (bien ? "" : ", no " + va))
        }
        // gira «muescas» en «partes» cada una, con «ms» por muesca; luego espera a que se asiente
        property var giro: null
        Timer { id: gira; repeat: true
                onTriggered: { const g = w.giro; if (g.van++ < g.total) w.girar(g.it, g.x, g.y, g.signo * 120 / g.partes); else { stop(); reloj.interval = 450; reloj.restart() } } }
        function vueltas(it, x, y, signo, muescas, partes, ms) {
            giro = { it: it, x: x, y: y, signo: signo, partes: partes, total: muescas * partes, van: 0 }
            gira.interval = Math.max(1, ms / partes); gira.start(); return true
        }
        function desde(y) { fuera.contentY = y; dentro.contentY = 0 }
        readonly property var pasos: [
            () => { desde(1000); return vueltas(fuera, 150, 200, -1, 5, 1, 90) }, () => igual("5 muescas enteras", fuera.contentY, 1500),
            () => { desde(1000); return vueltas(fuera, 150, 200, -1, 5, 8, 90) }, () => igual("5 muescas de alta precisión", fuera.contentY, 1500),
            () => { desde(1000); return vueltas(fuera, 150, 200, -1, 15, 8, 24) }, () => igual("15 muy rápidas", fuera.contentY, 2500),
            () => { desde(1000); return vueltas(fuera, 150, 200, 1, 3, 8, 60) }, () => igual("3 hacia arriba", fuera.contentY, 700),
            () => { desde(150); return vueltas(fuera, 150, 200, 1, 4, 8, 60) }, () => igual("hasta el tope", fuera.contentY, 0),
            () => { desde(4000); return vueltas(fuera, 150, 200, -1, 3, 8, 60) }, () => { igual("la lista de dentro", dentro.contentY, 300); igual("lo de afuera, quieto", fuera.contentY, 4000) },
            () => { desde(4000); return vueltas(fuera, 150, 200, 1, 2, 8, 60) }, () => { igual("en el tope de la lista", dentro.contentY, 0); igual("sigue lo de afuera", fuera.contentY, 3800) },
            () => vueltas(lado, 150, 30, -1, 4, 8, 60), () => igual("de lado", lado.contentX, 400),
            () => vueltas(d, 100, 19, 1, 2, 8, 60), () => igual("deslizador, 2 muescas finas", d.visto, 60),
            () => igual("quieta al terminar", [rf, rd, rl].filter(r => r.activa).length, 0, 0),
            () => { let n = 0; for (let i = 0; i < 24; i++) n += cuenta.contar(-15); igual("cuenta 3 muescas", n, -3, 0); n = 0; for (let i = 0; i < 2; i++) n += cuenta.contar(120); igual("cuenta 2 enteras", n, 2, 0) },
            () => { console.log("RUEDA " + (malos ? malos + " mal" : "bien")); Qt.quit() }]
        property int i: 0
        Timer { id: reloj; interval: 600; running: true; onTriggered: { if (w.pasos[w.i++]() !== true && w.i < w.pasos.length) { interval = 20; restart() } } }
    }
}
