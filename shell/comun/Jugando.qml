// SPDX-License-Identifier: GPL-3.0-or-later
// El juego en primer plano, para abrir sus misiones encima sin salir de él: por la clase
// de su ventana (steam_app_<id>) o, si no, por su título (el nombre del juego en Epic, Heroic…).
// Recuerda el último: cuando un panel toma el teclado, la ventana activa deja de contar, no el juego.
// También mide cuánto se jugó cada uno, para ofrecer anotar al cerrarlo.
pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland

Singleton {
    id: j
    property string id: ""                   // «steam-1030300», «epic-…» o «» si enfrente no hay juego

    // Las pantallas que muestran un juego ahora: las anota Hyprland en el modo juego (08 §3.2). Solo
    // con un juego abierto según el árbitro, para que un archivo de antes no deje nada a medias.
    FileView { id: fPantallas; path: (Quickshell.env("XDG_RUNTIME_DIR") || "/tmp") + "/aunori/juego.json"; watchChanges: true; onFileChanged: reload(); printErrors: false }
    readonly property var pantallas: { if (!Estado.energia.juego) return []; try { return JSON.parse(fPantallas.text()).pantallas || [] } catch (x) { return [] } }
    function enPantalla(nombre) { return pantallas.indexOf(nombre) >= 0 }

    function plano(t) { return String(t || "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase().replace(/[^a-z0-9]+/g, " ").trim() }
    function deVentana(w) {
        const s = String(w.appId || "").match(/^steam_app_(\d+)$/)
        if (s) return "steam-" + s[1]
        // por título, nunca un navegador, una terminal o un editor: «Hollow Knight Wiki — Zen» no es el juego
        if (/^(org\.kde\.)?(zen(-browser)?|firefox|librewolf|chromium|google-chrome(-stable)?|brave(-browser)?|vivaldi[-a-z]*|opera|microsoft-edge[-a-z]*|kitty|alacritty|foot|konsole|org\.wezfurlong\.wezterm|com\.mitchellh\.ghostty|code|code-oss|cursor|zed|dolphin|okular|kate|obsidian|org\.telegram\.desktop|discord|vesktop|spotify|mpv|vlc|steam|heroic|com\.heroicgameslauncher\.hgl|lutris|net\.lutris\.lutris|org\.quickshell)$/i.test(w.appId || "")) return ""
        const t = plano(w.title)
        if (t.length < 4) return ""
        const g = Estado.juegos.find(x => { const n = plano(x.nombre); return n.length >= 4 && (t === n || t.startsWith(n + " ")) })
        return g ? g.id : ""
    }
    function revisar() {
        const w = ToplevelManager.activeToplevel
        if (w) j.id = deVentana(w)           // sin ventana activa (un panel tiene el teclado): se queda el de antes
    }
    Connections { target: ToplevelManager; function onActiveToplevelChanged() { j.revisar(); j.contar() } }
    Connections { target: ToplevelManager.activeToplevel; ignoreUnknownSignals: true; function onTitleChanged() { j.revisar(); j.contar() } }
    Connections { target: Estado; function onJuegosChanged() { j.revisar(); j.contar() } }

    // Al cerrar un juego tras 20 min o más: un aviso ofrece anotar dónde lo dejaste, con
    // «Anotar» abriendo sus misiones y notas. Una vez por juego y día.
    property var _desde: ({})                // id del juego → cuándo apareció su ventana (ms)
    property var _avisado: ({})              // id → fecha (yyyy-MM-dd) del último aviso
    function contar() {
        const ahora = Date.now(), vivos = {}
        ToplevelManager.toplevels.values.forEach(w => { const g = deVentana(w); if (g) vivos[g] = true })
        const d = Object.assign({}, _desde)
        Object.keys(vivos).forEach(g => { if (!d[g]) d[g] = ahora })
        Object.keys(d).forEach(g => {
            if (vivos[g]) return
            const min = Math.round((ahora - d[g]) / 60000), hoy = Qt.formatDate(new Date(), "yyyy-MM-dd")
            delete d[g]
            if (min < 20 || _avisado[g] === hoy) return
            const x = Estado.juegos.find(k => k.id === g)
            if (!x) return
            _avisado = Object.assign({}, _avisado, { [g]: hoy })
            const t = min < 60 ? min + " min" : Math.floor(min / 60) + " h" + (min % 60 >= 5 ? " " + (min % 60) + " min" : "")
            Avisos.propio("Jugaste " + t + ". ¿Anotas dónde lo dejaste o qué sigue?", "Anotar",
                          () => { j.id = g; Estado.abrirPanel("misiones") }, x.nombre)
        })
        _desde = d
    }
    Connections { target: ToplevelManager.toplevels; function onValuesChanged() { j.contar() } }
    Timer { interval: 30000; repeat: true; running: Estado.juegos.length > 0 && ToplevelManager.toplevels.values.length > 0; onTriggered: j.contar() }   // títulos que cambian
}
