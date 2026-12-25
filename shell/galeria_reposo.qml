// SPDX-License-Identifier: GPL-3.0-or-later
// Banco de prueba del reposo (11 §4): cuenta los cuadros que piden lo urgente de Inicio, el panel de Rendimiento y el widget
// Sistema sin que nadie toque nada, con datos inventados y sin ventana a la vista. Lo corre pruebas/f16-publicacion/reposo.sh.
import QtQuick
import Quickshell
import qs.comun
import qs.superficies.inicio
import qs.superficies.paneles

ShellRoot {
    FloatingWindow {
        id: w
        implicitWidth: 1000; implicitHeight: 900
        color: Tema.fondo
        property int malos: 0
        property int n: 0
        property int altos: 0             // cuántas veces cambió de alto el panel
        property double desde: 0
        LoUrgente { id: urgente; x: 20; y: 20; tope: 600 }
        Loader { id: panel; x: 20; y: 100; width: 340; active: false; sourceComponent: Rendimiento { width: 340; onHeightChanged: w.altos++ } }
        // una lectura del equipo, inventada: con «m» cambia lo que se ve (la gráfica y los núcleos) y lo que no (la memoria, por menos de un punto)
        function lectura(m) {
            Recursos.cpu = 0.01; Recursos.mem = 0.21 + m * 0.00001; Recursos.memUsada = 3.2e9; Recursos.memTotal = 15.8e9
            Recursos.dedicada = m ? "35" : "5"; Recursos.discoUsado = 3.9e11; Recursos.discoTotal = 1.02e12; Recursos.carga = 80
            Recursos.nucleos = Array(32).fill(0.05 + m * 0.6); Recursos.historia = Recursos.historia.concat([0.01]).slice(-40)
            Recursos.procesos = [5, 3, 1, 0.5, 0.2].slice(0, m ? 5 : 2).map((x, k) => ({ nombre: "programa " + k, cpu: x + m }))
        }
        Timer { id: lee; property int m: 0; interval: 500; repeat: true; onTriggered: w.lectura(m = 1 - m) }
        function cuenta() { n = 0; desde = Date.now() }
        function entre(que, menos, mas) {
            const v = Math.round(n / ((Date.now() - desde) / 1000) * 10) / 10, bien = v >= menos && v <= mas
            if (!bien) malos++
            console.log("REPOSO " + (bien ? "ok" : "mal") + ": " + que + ": " + v + " cuadros por segundo" + (bien ? "" : " (de " + menos + " a " + mas + ")"))
        }
        // cada paso: lo que hace y cuánto espera al siguiente
        readonly property var pasos: [
            [() => w.contentItem.Window.window.frameSwapped.connect(() => { w.n++ }), 900],
            [() => { if (!Rumbo.urge || !urgente.ya) { w.malos++; console.log("REPOSO mal: la tarea inventada no se ve") } w.cuenta() }, 3000],
            [() => { w.entre("el halo de lo urgente", 15, 34); urgente.enUso = false }, 2000],
            [() => w.cuenta(), 1500],
            [() => { w.entre("el halo en la pantalla que no se usa", 0, 1); w.lectura(0); panel.active = true; lee.start() }, 2500],
            [() => { w.altos = 0; w.cuenta() }, 3000],
            [() => { w.entre("Rendimiento abierto, una lectura cada medio segundo", 0, 6)
                     if (w.altos) { w.malos++; console.log("REPOSO mal: el panel cambió de alto " + w.altos + " veces") }
                     console.log("REPOSO " + (w.malos ? w.malos + " mal" : "bien")); Qt.quit() }, 0]]
        property int i: 0
        Timer { id: reloj; interval: 600; running: true; onTriggered: { const p = w.pasos[w.i++]; p[0](); if (w.i < w.pasos.length) { interval = p[1]; restart() } } }
    }
}
