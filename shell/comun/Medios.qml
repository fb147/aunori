// SPDX-License-Identifier: GPL-3.0-or-later
// El reproductor activo (05 §3): el último que sonó, venga del entorno o pantalla que venga (MPRIS).
// «elegido» lo cambia el selector de reproductores; si suena otro, la cápsula lo sigue.
// La posición no se consulta: MPRIS la calcula desde la última señal; «tic» solo la vuelve a leer.
pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Services.Mpris

Singleton {
    id: m
    readonly property var lista: Mpris.players ? Mpris.players.values : []
    property var ultimo: null
    property var elegido: null

    readonly property var activo: {
        if (elegido && lista.indexOf(elegido) >= 0) return elegido
        const sonando = lista.filter(p => p.isPlaying)
        if (sonando.length) return sonando.indexOf(ultimo) >= 0 ? ultimo : sonando[0]
        if (ultimo && lista.indexOf(ultimo) >= 0) return ultimo
        return lista.find(p => p.playbackState === MprisPlaybackState.Paused) || null
    }
    readonly property bool hay: !!activo && activo.playbackState !== MprisPlaybackState.Stopped && (activo.trackTitle !== "" || activo.isPlaying)
    readonly property bool sonando: !!activo && activo.isPlaying

    // Quien empieza a sonar pasa a ser el último (y suelta la elección a mano)
    Instantiator {
        model: m.lista
        delegate: Connections {
            required property var modelData
            target: modelData
            function onIsPlayingChanged() { if (modelData.isPlaying) { m.ultimo = modelData; if (m.elegido !== modelData) m.elegido = null } }
        }
    }

    function tiempo(s) {
        s = Math.max(0, Math.floor(s || 0))
        const h = Math.floor(s / 3600), mm = Math.floor(s % 3600 / 60), ss = s % 60
        return (h ? h + ":" + String(mm).padStart(2, "0") : mm) + ":" + String(ss).padStart(2, "0")
    }
    function nombre(p) { return p ? (p.identity || p.desktopEntry || Idioma.t("Reproductor")) : "" }

    // «Ir a la ventana»: la ventana de la app del reproductor, aunque esté en otro entorno
    function irVentana(p) {
        const clase = (p && (p.desktopEntry || p.identity) || "").toLowerCase()
        if (clase) Estado.hypr("AUNORI.escritorios.ir_a_app(" + JSON.stringify(clase) + ")")
    }
}
