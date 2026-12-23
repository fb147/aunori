// SPDX-License-Identifier: GPL-3.0-or-later
// La cuenta atrás (05 §2, 09 §2.4): la isla la muestra, el widget Concentración la usa y la ponen también «aunori
// temporizador» y el asistente. Una a la vez. Sigue aunque la interfaz se reinicie (al volver de suspender con NVIDIA lo
// hace): queda anotada en la carpeta de la sesión.
pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io

Singleton {
    id: c
    // { fin (ms), titulo, total (s), clase: "" · concentracion · descanso, callo: No molestar lo encendió ella }
    property var actual: null
    property string termino: ""              // la clase de la última que llegó al final, hasta empezar otra
    property int resta: 0                    // segundos
    readonly property string texto: tiempo(resta)
    readonly property real parte: actual ? Math.min(1, resta / Math.max(1, actual.total)) : 0
    function tiempo(s) { const h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60); return (h ? h + ":" + String(m).padStart(2, "0") : m) + ":" + String(s % 60).padStart(2, "0") }

    function poner(segundos, titulo, clase) {
        termino = ""
        actual = { fin: Date.now() + segundos * 1000, titulo: titulo || Idioma.t("Temporizador"), total: segundos, clase: clase || "" }
        _anotar(); _ver()
    }
    // un rato de concentración; «callar»: sin avisos hasta que termine (si ya estaban callados, se queda como estaba)
    function concentrar(minutos, callar) {
        poner(minutos * 60, Idioma.t("Concentración"), "concentracion")
        if (callar && !Avisos.noMolestar) { actual = Object.assign({}, actual, { callo: true }); _anotar(); _callar() }
    }
    function mas(segundos) {
        if (!actual) return
        actual = Object.assign({}, actual, { fin: actual.fin + segundos * 1000, total: Math.max(actual.total, resta + segundos) })
        _anotar(); _ver()
        if (actual.callo) _callar()
    }
    function quitar() {
        if (actual && actual.callo && Avisos.noMolestar) Estado.ordenes([["avisos", "no-molestar", "no"]], false)
        actual = null; termino = ""; _anotar()
    }
    function _callar() { Estado.ordenes([["avisos", "no-molestar", "hasta", Math.ceil((actual.fin - Date.now()) / 60000) + "min"]], false) }

    function _ver() { resta = actual ? Math.max(0, Math.round((actual.fin - Date.now()) / 1000)) : 0 }
    function _anotar() { archivo.setText(JSON.stringify(actual || {})) }
    function _fin() {
        const t = actual
        actual = null; termino = t.clase; _anotar()
        Quickshell.execDetached(["notify-send", "-a", "Aunori", "-u", "critical", "-i", "alarm", t.titulo,
            t.clase === "concentracion" ? Idioma.t("Buen trabajo. Toca descansar un momento.") : t.clase === "descanso" ? Idioma.t("Se acabó el descanso.") : Idioma.t("Terminó la cuenta atrás.")])
        Avisos.sonar("alarm-clock-elapsed")
    }
    Timer { interval: 500; repeat: true; running: !!c.actual; onTriggered: { c._ver(); if (c.actual && Date.now() >= c.actual.fin) c._fin() } }
    FileView {
        id: archivo
        path: (Quickshell.env("XDG_RUNTIME_DIR") || "/tmp") + "/aunori/temporizador.json"
        printErrors: false; blockLoading: true
        // la que iba al reiniciarse la interfaz; si terminó hace más de una hora, ya no viene al caso
        Component.onCompleted: { try { const x = JSON.parse(text() || "{}"); if (x.fin && Date.now() - x.fin < 3600000) { c.actual = x; c._ver() } } catch (e) { } }
    }
}
