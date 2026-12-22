// SPDX-License-Identifier: GPL-3.0-or-later
// Banco de prueba de la bandeja (05 §2.3): abre el menú de la primera app, entra a su submenú y elige lo
// que diga AUNORI_BANDEJA, escribiendo las opciones que se verían. Lo corre pruebas/f06-barras/bandeja.sh
// en su propio bus de sesión, con una app falsa y sin ventana a la vista.
import QtQuick
import Quickshell
import qs.comun
import qs.superficies.barra

ShellRoot {
    FloatingWindow {
        id: w
        implicitWidth: 300; implicitHeight: 60
        color: Tema.fondo
        Bandeja { id: ban; ventana: w; x: 20; y: 10 }
        property var pasos: (Quickshell.env("AUNORI_BANDEJA") || "").split("|")
        property int vistas: 0
        function decir(que) { console.log("BANDEJA " + que) }
        function elegir(ops) {
            decir(JSON.stringify(ops.map(o => o === "-" ? "-" : [o.texto, o.icono, !!o.apagado, !!o.sub])))
            const paso = pasos.shift()
            const op = paso ? ops.find(o => o.texto === paso) : null
            Estado.menu = null
            if (op) op.hacer()
            else decir("no está: " + paso)
            if (!pasos.length) fin.start()
        }
        Connections { target: Estado; function onMenuChanged() { if (Estado.menu) Qt.callLater(() => { if (Estado.menu) w.elegir(Estado.menu.opciones) }) } }
        Timer { interval: 150; repeat: true; running: true; property int veces: 0
                onTriggered: {
                    const it = ban.children.find(c => c.modelData && c.modelData.menu)
                    if (it) { stop(); ban.pedir(it, it.modelData.menu) }
                    else if (++veces > 40) { w.decir("sin íconos"); Qt.quit() }
                } }
        Timer { id: fin; interval: 500; onTriggered: { w.decir("fin"); Qt.quit() } }
        Timer { interval: 12000; running: true; onTriggered: { w.decir("tarde"); Qt.quit() } }
    }
}
