// SPDX-License-Identifier: GPL-3.0-or-later
// Por dónde suena el equipo, qué hay para elegir y el volumen de cada app (05 §4). PipeWire dice qué hay y
// avisa de cada cambio; el motor («aunori sonido aparatos») le pone a cada aparato el nombre que le daría una
// persona y deja fuera las salidas sin nada conectado. El mismo para el Centro de control y Ajustes.
pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Hyprland
import Quickshell.Services.Pipewire

Singleton {
    id: s
    readonly property var salida: Pipewire.defaultAudioSink
    // uno solo para todos: con «hay» y luego «salida.audio», al irse el aparato el segundo se leía de nada
    readonly property var audio: salida ? salida.audio : null
    readonly property bool hay: !!audio
    readonly property bool mudo: !!audio && audio.muted
    readonly property int volumen: audio ? Math.round(audio.volume * 100) : 0
    PwObjectTracker { objects: [s.salida] }

    // ── Aparatos ── { id, nodo, nombre, clase }: bocina · audifonos · monitor · microfono · camara
    property var salidas: []
    property var entradas: []
    function leer() { if (lector.running) lector.otra = true; else lector.running = true }
    Process {
        id: lector
        property bool otra: false
        command: ["aunori", "sonido", "aparatos", "--json"]
        stdout: StdioCollector { onStreamFinished: { try { const d = JSON.parse(text).datos; s.salidas = d.salidas || []; s.entradas = d.entradas || [] } catch (e) { } } }
        onExited: if (otra) { otra = false; running = true }
    }
    // se vuelve a leer cuando aparece o se va un aparato, cambia el elegido o se conecta un monitor
    readonly property string _hay: Pipewire.nodes.values.filter(n => n && n.audio && !n.isStream).map(n => n.name).sort().join("|")
                                   + "·" + (salida ? salida.name : "") + "·" + (Pipewire.defaultAudioSource ? Pipewire.defaultAudioSource.name : "")
                                   + "·" + Quickshell.screens.length
    on_HayChanged: pronto.restart()
    Timer { id: pronto; interval: Tema.espera("asentar"); onTriggered: s.leer() }
    function nombreDe(n) {
        if (!n) return ""
        const x = salidas.concat(entradas).find(a => a.nodo === n.name)
        return x ? x.nombre : (n.description || n.nickname || n.name || "")
    }
    function iconoDe(clase) { return ({ bocina: "bocina", audifonos: "audifonos", monitor: "pantalla", microfono: "microfono", camara: "video" })[clase] || "volumen" }
    // «que»: salida · entrada. Por el motor: queda en el registro y se puede deshacer
    function usar(que, aparato) { Estado.orden(["sonido", que, aparato.id]) }
    function alternar() { Estado.orden(["sonido", "silenciar", mudo ? "no" : "sí"]) }
    // Las teclas (07 §5): directo a PipeWire. Los pasos seguidos parten del último pedido; subir también quita el silencio
    property real _meta: -1
    Timer { id: seguidas; interval: Tema.espera("asentar"); onTriggered: s._meta = -1 }
    function paso(n) {
        if (!hay) { _sinSalida(); return }
        const a = audio, antes = a.volume
        _meta = Math.max(0, Math.min(1, Math.round((_meta >= 0 ? _meta : antes) * 100 + n) / 100)); seguidas.restart()
        if (n > 0 && a.muted) a.muted = false
        a.volume = _meta
        if (Math.abs(antes - _meta) < 0.005) Estado.indicar("volumen", Math.round(_meta * 100), a.muted)   // ya en el tope: que se vea que la tecla llegó
    }
    function callar() { if (audio) audio.muted = !audio.muted; else _sinSalida() }
    function _sinSalida() { Estado.pildora(Idioma.t("No hay ninguna salida de sonido")) }   // que la tecla no parezca rota

    // ── De qué app es un flujo ──
    function app(n) {
        const p = n.properties || {}
        const suyo = p["application.name"] || p["node.description"] || p["node.name"] || Idioma.t("Una app")
        const orden = p["application.icon-name"] || p["application.id"] || p["application.process.binary"] || suyo
        const e = Estado.entrada(orden) || Estado.entrada(p["application.process.binary"] || "")
        return { nombre: e && !p["aunori.uso"] ? e.name : suyo, orden: orden, detalle: p["media.name"] || "", espera: p["aunori.uso"] === "nombre", nodo: n }
    }
    function imagenDe(orden) { const e = Estado.entrada(orden); return Quickshell.iconPath(e ? e.icon : String(orden || "").toLowerCase(), "application-x-executable") }

    // su ventana, si tiene una, para ir a ella con un clic
    function ventanaDe(orden) {
        const e = Estado.entrada(orden), como = [orden, e ? e.id : "", e ? e.startupClass : ""].filter(x => x).map(x => String(x).toLowerCase())
        return Hyprland.toplevels.values.find(t => t && t.wayland && como.indexOf((t.wayland.appId || "").toLowerCase()) >= 0) || null
    }
    function irA(orden) {
        const t = ventanaDe(orden); if (!t) return
        Estado.panel = null
        Estado.hypr("AUNORI.escritorios.ir_a_ventana(" + JSON.stringify("0x" + t.address) + ")")
    }

    // ── Las apps que suenan ── una por app, aunque abra varios flujos; sin los sonidos del propio escritorio
    readonly property var _flujos: Pipewire.nodes.values.filter(n => n && n.isStream && n.audio)
    PwObjectTracker { objects: s._flujos }
    readonly property var apps: {
        const v = []
        _flujos.forEach(n => {
            const p = n.properties || {}, bin = (p["application.process.binary"] || "").toLowerCase()
            if (p["media.class"] !== "Stream/Output/Audio" || p["media.role"] === "event" || ["qs", "quickshell", "pw-play", "pw-cat", "canberra-gtk-play"].indexOf(bin) >= 0) return
            const a = app(n), ya = v.find(x => x.nombre === a.nombre)
            if (ya) ya.nodos.push(n); else v.push({ nombre: a.nombre, orden: a.orden, nodos: [n] })
        })
        return v
    }
    function ponerApp(a, valor) { a.nodos.forEach(n => { if (n.audio) n.audio.volume = valor }) }
}
