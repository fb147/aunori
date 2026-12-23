// SPDX-License-Identifier: GPL-3.0-or-later
// Qué tan claro es lo que quedó detrás de un vidrio que flota (03 §5.1). El esmerilado se midió sobre los
// fondos de Aunori; encima de una página en blanco su letra chica casi no se leía (contraste de 1.9). Al
// abrirse se toma una muestra mínima de esa zona de la pantalla, de unos pocos puntos y que no se guarda
// (23 ms), y el vidrio toma el cuerpo justo. Sin ventanas detrás no se mira nada: ahí está el fondo.
import QtQuick
import Quickshell.Hyprland
import Quickshell.Io
import "claridad.js" as Claridad

Item {
    id: d
    property bool mirar: false           // la superficie está abierta: se mira una vez, al abrirse
    property var pantalla: null
    property point ventana               // dónde empieza en la pantalla la ventana que la lleva
    property real claro: 0               // 0…1; se queda al cerrarse, para que no cambie mientras se va
    property bool pendiente: mirar       // recién abierta puede no tener todavía su tamaño: se mira en cuanto lo tiene
    onMirarChanged: { pendiente = mirar; Qt.callLater(d.medir) }
    onWidthChanged: Qt.callLater(d.medir)
    onHeightChanged: Qt.callLater(d.medir)
    onVentanaChanged: Qt.callLater(d.medir)
    Component.onCompleted: Qt.callLater(d.medir)

    function medir() {
        if (!d.pendiente || d.width < 50 || d.height < 20) return
        const m = d.pantalla ? Hyprland.monitorFor(d.pantalla) : null, e = m ? m.activeWorkspace : null
        if (!e || !e.toplevels.values.length) { d.claro = 0; d.pendiente = false; return }
        const p = d.mapToItem(null, 0, 0), s = d.pantalla
        const x = Math.max(0, d.ventana.x + p.x), y = Math.max(0, d.ventana.y + p.y)
        const an = Math.min(d.width, s.width - x), al = Math.min(d.height, s.height - y)
        if (an < 20 || al < 20 || muestra.running) return      // todavía no está en su sitio
        d.pendiente = false
        muestra.command = ["grim", "-s", "0.04", "-g", Math.round(s.x + x) + "," + Math.round(s.y + y) + " " + Math.round(an) + "x" + Math.round(al), "-t", "ppm", "-"]
        muestra.running = true
    }
    Process {
        id: muestra
        stdout: StdioCollector { onStreamFinished: d.claro = Claridad.leer(new Uint8Array(data)) }
    }
}
