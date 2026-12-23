// SPDX-License-Identifier: GPL-3.0-or-later
// De 0 a 1 y de vuelta en pocos cuadros contados: así se abre y se cierra todo en Modo lite (04 §5.5). Una animación
// normal dibuja a la frecuencia del monitor; esto, uno cada «lite_paso» como mucho, aunque la pantalla vaya a 240 Hz, y
// menos en un equipo lento, porque manda el reloj. Frena al llegar, sin rebote, y se va más pronto de lo que llega.
import QtQuick
import Quickshell

Timer {
    id: p
    property bool dentro: false
    property bool contados: Tema.conPasos       // si no, de golpe
    property real valor: 0
    property real _de: 0
    property real _va: -1                       // ms de viaje; -1, todavía no sale
    property bool _ya: false
    function ya() { _ya = true; dentro = true; _ya = false }   // ya estaba dentro: sin hacer el viaje
    property bool _corto: false
    function otraVez() { if (contados && dentro) { valor = 0; _de = 0; _va = -1; _corto = true; start() } }   // lo de dentro cambió por otra cosa: llega de nuevo, en lo que tarda una salida
    readonly property var _ms: Tema.datos.detalles_ms || ({})
    interval: _ms.lite_paso || 16
    repeat: true
    onDentroChanged: {
        if (!contados || _ya) { stop(); valor = dentro ? 1 : 0; return }
        _de = valor; _va = -1; _corto = !dentro; start()
    }
    onTriggered: {
        // el viaje empieza en el primer cuadro, y uno que se atrasa (la ventana que se está creando) cuenta por tres como
        // mucho: se alarga un poco en vez de llegar de un salto
        const paso = _va < 0 ? interval : Math.min(3 * interval, reloj.elapsedMs())
        reloj.restart(); _va = Math.max(0, _va) + paso
        const x = Math.min(1, _va / ((_corto ? _ms.lite_sale : _ms.lite) || 1)), meta = dentro ? 1 : 0
        valor = x >= 1 ? meta : _de + (meta - _de) * x * (2 - x)
        if (x >= 1) stop()
    }
    property var _reloj: ElapsedTimer { id: reloj }
}
