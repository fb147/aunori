// SPDX-License-Identifier: GPL-3.0-or-later
// Las distribuciones del teclado (05 §2.3): sus nombres y, si hay varias («us,latam»), cuál está puesta. Alt +
// Shift las alterna en xkb sin que se note; aquí se sabe por los eventos de Hyprland y lo dicen la barra, una
// píldora («cambio», en shell.qml) y la pantalla de bloqueo.
pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Hyprland
import Quickshell.Io

Singleton {
    id: t
    readonly property var nombres: ({ latam: Idioma.t("Español (Latinoamérica)"), es: Idioma.t("Español (España)"), us: Idioma.t("Inglés (EE. UU.)"), gb: Idioma.t("Inglés (Reino Unido)"),
                                      br: Idioma.t("Portugués (Brasil)"), pt: Idioma.t("Portugués"), fr: Idioma.t("Francés"), de: Idioma.t("Alemán"), it: Idioma.t("Italiano") })
    function nombre(l) { const x = String(l || "us").split(",")[0]; return nombres[x] || x }

    property var lista: []
    property int puesta: 0
    property bool mayus: false               // Bloq Mayús
    function releer() { relee.restart() }
    readonly property bool varias: lista.length > 1
    readonly property string codigo: (lista[puesta] || "").slice(0, 3).toUpperCase()
    readonly property bool otra: varias && puesta > 0        // no es la principal: la barra lo dice
    function alternar() { Quickshell.execDetached(["hyprctl", "switchxkblayout", "current", "next"]) }

    signal cambio(string nombre)
    property bool _visto: false
    Process {
        id: lector
        running: true
        command: ["hyprctl", "-j", "devices"]
        stdout: StdioCollector { onStreamFinished: {
            let k = null
            try { k = (JSON.parse(text).keyboards || []).find(x => x.main) } catch (e) { }
            if (!k) return
            const antes = t.puesta
            t.mayus = k.capsLock === true
            t.lista = String(k.layout || "").split(",").filter(x => x); t.puesta = Math.max(0, k.active_layout_index || 0)
            if (t._visto && t.varias && antes !== t.puesta) t.cambio(t.nombre(t.lista[t.puesta]))
            t._visto = true
        } }
    }
    Timer { id: relee; interval: 80; onTriggered: lector.running = true }
    Connections { target: Hyprland; function onRawEvent(ev) { if (ev.name === "activelayout" || ev.name === "configreloaded") relee.restart() } }
}
