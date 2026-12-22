// SPDX-License-Identifier: GPL-3.0-or-later
// El brillo de la pantalla de la laptop (05 §4): el valor de verdad, lo mueva quien lo mueva (el archivo del sistema
// avisa). Al arrastrar y con las teclas se aplica directo, de uno en uno y siempre el último pedido; el valor final de
// un deslizador va además por el motor, que lo anota y lo puede deshacer.
pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io

Singleton {
    id: b
    property string aparato: ""             // el que elige brightnessctl («nvidia_0»)
    property int tope: 0
    property int valor: 0                   // 1–100
    readonly property bool hay: aparato !== "" && tope > 0
    Process {
        running: true
        command: ["brightnessctl", "-m", "-c", "backlight"]    // «nvidia_0,backlight,50,50%,100»; sin «-c» podría ser un LED
        stdout: StdioCollector { onStreamFinished: {
            const d = text.trim().split("\n")[0].split(",")
            if (d.length < 5) return
            b.tope = parseInt(d[4]) || 0; b.valor = parseInt(d[3]) || 0; b.aparato = d[0]
        } }
    }
    FileView {
        path: b.hay ? "/sys/class/backlight/" + b.aparato + "/brightness" : ""
        watchChanges: true; printErrors: false
        onFileChanged: reload()
        onLoaded: { const n = parseInt(text()); if (!isNaN(n)) b.valor = Math.round(n * 100 / b.tope) }
    }
    function poner(v) { manda.pedir(["brightnessctl", "-q", "-d", aparato, "set", Math.max(1, Math.min(100, Math.round(v))) + "%"]) }   // nunca 0: parecería apagada
    UltimaOrden { id: manda }
    // las teclas: desde el último pedido, no desde lo que se alcanzó a leer
    property int _meta: -1
    Timer { id: seguidas; interval: Tema.espera("asentar"); onTriggered: b._meta = -1 }
    function paso(n) {
        if (!hay) { Estado.pildora(Idioma.t("El brillo de esta pantalla se cambia con sus botones")); return }
        _meta = Math.max(1, Math.min(100, (_meta >= 0 ? _meta : valor) + n)); seguidas.restart()
        poner(_meta); Estado.indicar("brillo", _meta)
    }
}
