// SPDX-License-Identifier: GPL-3.0-or-later
// Widget Sistema (09 §2.4): CPU, memoria, disco y batería con barras de datos. Se mide cada 5 s
// solo mientras está a la vista.
import QtQuick
import Quickshell.Io
import qs.comun
import qs.controles

Column {
    id: s
    property bool vivo: true
    spacing: 10
    property real cpu: 0
    property real mem: 0
    property real disco: 0
    property real bat: -1
    property real memUsado: 0
    property real memTotal: 0
    property real discoUsado: 0
    property real discoTotal: 0
    readonly property string memTexto: memTotal > 0 ? Idioma.t("{usado} de {total} GB", { usado: _gb(memUsado), total: _gb(memTotal) }) : ""
    readonly property string discoTexto: discoTotal > 0 ? Idioma.t("{usado} de {total} GB", { usado: _gb(discoUsado), total: _gb(discoTotal) }) : ""
    property var _antes: null

    Process {
        id: medir
        command: ["sh", "-c", "head -1 /proc/stat; grep -E '^(MemTotal|MemAvailable):' /proc/meminfo; df -B1 --output=size,used / | tail -1; cat /sys/class/power_supply/BAT*/capacity 2>/dev/null | head -1"]
        stdout: StdioCollector { onStreamFinished: s._leer(text) }
    }
    Timer { interval: 5000; repeat: true; running: s.vivo && s.visible && !Latido.bloqueada; triggeredOnStart: true; onTriggered: medir.running = true }

    function _gb(b) { return Idioma.num(b / 1073741824, b < 10737418240 ? 1 : 0) }
    function _leer(t) {
        const l = t.trim().split("\n")
        if (l.length < 4) return
        const c = l[0].split(/\s+/).slice(1).map(Number)
        const ocio = c[3] + (c[4] || 0), total = c.reduce((a, b) => a + b, 0)
        if (_antes) { const dt = total - _antes.total; cpu = dt > 0 ? 1 - (ocio - _antes.ocio) / dt : 0 }
        _antes = { ocio: ocio, total: total }
        const mt = Number(l[1].split(/\s+/)[1]) * 1024, ma = Number(l[2].split(/\s+/)[1]) * 1024
        mem = mt > 0 ? 1 - ma / mt : 0; memUsado = mt - ma; memTotal = mt
        const d = l[3].trim().split(/\s+/).map(Number)
        disco = d[0] > 0 ? d[1] / d[0] : 0; discoUsado = d[1]; discoTotal = d[0]
        bat = l.length > 4 && l[4] !== "" ? Number(l[4]) / 100 : -1
    }

    Repeater {
        model: s.bat >= 0 ? 4 : 3
        Column {
            required property int index
            readonly property string nom: ["CPU", Idioma.t("Memoria"), Idioma.t("Disco"), Idioma.t("Batería")][index]
            readonly property real val: [s.cpu, s.mem, s.disco, s.bat][index]
            readonly property string txt: [Idioma.pct(Math.round(s.cpu * 100)), s.memTexto, s.discoTexto, Idioma.pct(Math.round(s.bat * 100))][index]
            width: s.width; spacing: 4
            Row {
                width: parent.width
                Texto { text: nom; estilo: "meta"; color: Tema.texto; width: parent.width - v.implicitWidth }
                Texto { id: v; text: txt; estilo: "meta"; color: Tema.textoSecundario; tabular: true }
            }
            BarraDatos { width: parent.width; barre: false; valor: val
                         estado: index === 3 && val < 0.2 ? "bajo" : "" }
        }
    }
}
