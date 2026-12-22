// SPDX-License-Identifier: GPL-3.0-or-later
// La contraseña del bloqueo (04 §6.3): lo escrito, lo que contesta PAM y en qué pantalla se está. Una sola para
// todas las pantallas. Desde aquí no hay otra forma de abrir: ni orden, ni atajo, ni modo de prueba.
// PAM manda siempre: se le pregunta aunque haya que esperar. Tras varios fallos (pam_faillock) rechaza hasta la
// buena durante unos minutos; aquí se avisa antes de llegar y luego se dice cuánto falta.
import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Services.Pam
import qs.comun

Scope {
    id: c
    property string texto: ""
    property string pantalla: ""             // donde está la tarjeta
    property bool dormida: false             // pantallas apagadas: lo que se toque solo las enciende
    // La tecla que las enciende: si enseguida vienen más, era la contraseña escrita a ciegas y cuenta entera; si se
    // queda sola, era para despertarlas y se borra
    readonly property bool recien: sola.running
    function dormir() { dormida = true; if (estado !== "comprobando") texto = "" }
    function despertar() { if (dormida) { dormida = false; sola.restart() } }
    Timer { id: sola; interval: Tema.espera("bloqueo_tecla"); onTriggered: if (c.texto.length === 1) c.texto = "" }
    property string estado: ""               // «» · comprobando · mal · espera · averia · bien
    property int quedan: -1                  // fallos que faltan para tener que esperar; −1: no se sabe
    property int segundos: 0                 // lo que falta de la espera
    property int castigo: 600                // lo que dura (faillock.conf)
    signal fallo()
    signal abierta()

    readonly property string mensaje: {
        if (estado === "espera") {
            return segundos > 60 ? Idioma.n(Math.ceil(segundos / 60), "Demasiados intentos: espera 1 minuto", "Demasiados intentos: espera {n} minutos")
                                 : Idioma.n(segundos, "Demasiados intentos: espera 1 segundo", "Demasiados intentos: espera {n} segundos")
        }
        if (estado === "averia") return Idioma.t("No se pudo comprobar la contraseña. Prueba otra vez.")
        if (estado === "mal") return quedan === 1 ? Idioma.t("Contraseña incorrecta. Si fallas otra vez, habrá que esperar {n} min.", { n: Math.ceil(castigo / 60) })
                                                  : Idioma.t("Contraseña incorrecta")
        return Teclado.mayus ? Idioma.t("Bloq Mayús está activado") : ""
    }

    function enviar() {
        if (texto === "" || estado === "comprobando" || estado === "bien") return
        _notas = []
        estado = "comprobando"
        if (!pam.start()) _averia()
    }
    onTextoChanged: if (texto !== "" && (estado === "mal" || estado === "averia")) estado = ""   // al volver a escribir, el error se va

    property var _notas: []
    property double _hasta: 0
    function _averia() {
        // sin «system-auth» (no es Arch), el servicio de siempre
        if (pam.config !== "login") { pam.config = "login"; if (pam.start()) return }
        estado = "averia"
        fallo()
    }
    function _esperar(s) { _hasta = Date.now() + s * 1000; segundos = s; estado = "espera" }
    PamContext {
        id: pam
        config: "system-auth"
        onPamMessage: if (responseRequired) respond(c.texto); else c._notas = c._notas.concat([message])
        onError: c._averia()
        onCompleted: res => {
            if (res === PamResult.Success) { c.estado = "bien"; c.texto = ""; c.abierta(); return }
            c.texto = ""
            // lo que cuenta pam_faillock: primero los fallos y luego los minutos que faltan
            const cifras = c._notas.map(n => (String(n).match(/\d+/) || [])[0]).filter(n => n !== undefined)
            if (cifras.length) c._esperar(cifras.length > 1 ? Number(cifras[cifras.length - 1]) * 60 : c.castigo)
            else { c.estado = "mal"; cuenta.running = true }
            c.fallo()
        }
    }
    Process {   // cuántos fallos van y cuántos se permiten
        id: cuenta
        command: ["sh", "-c", 'v() { sed -n "s/^[[:space:]]*$1[[:space:]]*=[[:space:]]*\\([0-9][0-9]*\\).*/\\1/p" /etc/security/faillock.conf 2>/dev/null | tail -n 1; };'
                  + ' n=$(faillock --user "$USER" 2>/dev/null | grep -c "V *$"); d=$(v deny); u=$(v unlock_time); echo "$n ${d:-3} ${u:-600}"']
        stdout: StdioCollector { onStreamFinished: {
            const [van, tope, dura] = text.trim().split(" ").map(Number)
            if (!(van > 0) || !(tope > 0) || !(dura > 0)) { c.quedan = -1; return }
            c.castigo = dura
            c.quedan = Math.max(0, tope - van)
            if (c.quedan === 0 && c.estado === "mal") c._esperar(dura)
        } }
    }
    Timer {
        interval: Tema.espera("cuenta"); repeat: true; running: c.estado === "espera"
        onTriggered: {
            c.segundos = Math.max(0, Math.ceil((c._hasta - Date.now()) / 1000))
            if (c.segundos === 0) c.estado = ""
        }
    }
}
