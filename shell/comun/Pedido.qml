// SPDX-License-Identifier: GPL-3.0-or-later
// Una orden del motor y su respuesta (07 §1): corre «aunori … --json», junta lo que dijo y la entrega una sola vez, ya
// leída. Si no contestó en su formato (se cayó, no está), llega la última línea de su error. Una a la vez por Pedido.
import QtQuick
import Quickshell.Io

Process {
    id: p
    property bool ocupado: false
    property string _entrada: ""         // por su entrada estándar: una clave no va en la orden, que cualquier programa ve
    property int _faltan: 0              // terminar, lo que dijo y sus errores llegan en cualquier orden
    property bool _empezo: false
    property string _dicho: ""
    property string _queja: ""
    signal respuesta(bool ok, string mensaje, var datos)

    // args: ["respaldo", "estado"]. Devuelve false si todavía contesta la anterior
    function pedir(args, secreto) {
        if (ocupado) return false
        ocupado = true; _empezo = false; _faltan = 3; _dicho = ""; _queja = ""
        _entrada = secreto || ""
        command = ["aunori"].concat(args, ["--json", "--origen", "shell"])
        stdinEnabled = true
        running = true
        return true
    }
    function _llego() {
        if (--_faltan > 0) return
        let r = null
        try { r = JSON.parse(_dicho) } catch (e) {}
        const mensaje = r ? r.mensaje || "" : (_queja || _dicho).trim().split("\n").pop() || Idioma.t("No se pudo completar la operación.")
        ocupado = false
        respuesta(!!r && r.ok === true, mensaje, (r || {}).datos || {})
    }
    stdout: StdioCollector { onStreamFinished: { p._dicho = text; p._llego() } }
    stderr: StdioCollector { onStreamFinished: { p._queja = text; p._llego() } }
    onStarted: { _empezo = true; if (_entrada) write(_entrada + "\n"); _entrada = ""; stdinEnabled = false }
    onExited: p._llego()
    onRunningChanged: if (!running && ocupado && !_empezo) { _faltan = 1; _llego() }     // ni siquiera empezó
}
