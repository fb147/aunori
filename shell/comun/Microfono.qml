// SPDX-License-Identifier: GPL-3.0-or-later
// El micrófono y quién lo usa, la cámara y la pantalla compartida (05 §2.3). Un solo lugar para la barra,
// su panel, el Centro de control y Ajustes, para que todos digan lo mismo. Todo por eventos de PipeWire;
// la cámara que una app abre por su cuenta, sin PipeWire (Chrome, Zoom…), la vigila aunori-sesion.
pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Services.Pipewire

Singleton {
    id: m
    readonly property var entradas: Pipewire.nodes.values.filter(n => n && n.audio && !n.isStream && !n.isSink)
    // sin una elegida (pasa en equipos nuevos), la primera que haya: la misma que silencia el motor
    readonly property var entrada: Pipewire.defaultAudioSource || entradas[0] || null
    readonly property var audio: entrada ? entrada.audio : null
    readonly property bool hay: !!audio
    readonly property bool mudo: !!audio && audio.muted
    readonly property int volumen: audio ? Math.round(audio.volume * 100) : 0
    // por el motor: queda en el registro, se puede deshacer y vale también sin una entrada elegida
    function alternar() { Estado.orden(["sonido", "microfono", mudo ? "no" : "sí"]) }
    function callar() {   // la tecla: al momento (07 §5)
        if (audio) audio.muted = !audio.muted
        else Estado.pildora(Idioma.t("No hay ningún micrófono conectado"))
    }

    // sin enlazar, un nodo no trae sus propiedades: se siguen las entradas y los flujos, que son pocos
    readonly property var _flujos: Pipewire.nodes.values.filter(n => n && n.isStream)
    readonly property var _fuentes: Pipewire.nodes.values.filter(n => n && !n.isStream && !n.audio)
    PwObjectTracker { objects: [m.entrada] }
    // todas, no solo la elegida: si PipeWire se corta, «entrada» salta a la siguiente, y enlazar una nueva a media
    // desconexión cierra Quickshell (0.3.2)
    PwObjectTracker { objects: m.entradas }
    PwObjectTracker { objects: m._flujos }
    PwObjectTracker { objects: m._fuentes }

    // los que graban, sin los vúmetros («monitor»), sin quien toma lo que suena por las bocinas («capture.sink»: grabar
    // la pantalla con su sonido no es usar el micrófono) ni el propio shell
    function _graban(clase) {
        return _flujos.filter(n => {
            const p = n.properties || {}, bin = (p["application.process.binary"] || "").toLowerCase()
            return p["media.class"] === clase && !p["stream.monitor"] && String(p["stream.capture.sink"]) !== "true" && bin !== "qs" && bin !== "quickshell"
        })
    }
    function _juntas(l) {   // una por app, aunque abra varios flujos
        const v = []
        l.forEach(n => { const a = Sonido.app(n); if (!v.some(x => x.nombre === a.nombre && x.espera === a.espera)) v.push(a) })
        return v
    }
    readonly property var usos: _juntas(_graban("Stream/Input/Audio"))
    // el asistente que solo espera su nombre no graba nada para nadie: se dice, pero sin encender la barra.
    // En cuanto lo oye, sigue por el mismo flujo: entonces sí está escuchando
    readonly property bool _oyendo: Asistente.trabajando && Asistente.estado !== "pensando"
    readonly property var grabando: usos.filter(x => !x.espera || _oyendo)
    readonly property bool esperaNombre: usos.some(x => x.espera)

    // Pantalla compartida: la fuente de video que abre el portal; la usa quien esté enlazado a ella
    readonly property var _portales: _fuentes.filter(n => /^xdph|xdg-desktop-portal|screen-?cast/i.test(n.name || "")
                                                          || /^xdph|xdg-desktop-portal/i.test((n.properties || {})["application.name"] || ""))
    readonly property var _videos: _graban("Stream/Input/Video")
    function _dePantalla(n) { return Pipewire.linkGroups.values.some(g => g && g.target === n && _portales.indexOf(g.source) >= 0) }
    readonly property var comparten: _juntas(_videos.filter(n => _dePantalla(n)))
    readonly property bool compartiendo: _portales.length > 0 && comparten.length > 0

    FileView { id: fCamara; path: (Quickshell.env("XDG_RUNTIME_DIR") || "/tmp") + "/aunori/camara.json"; watchChanges: true; onFileChanged: reload(); printErrors: false }
    readonly property var _directas: { try { return JSON.parse(fCamara.text()).usan || [] } catch (e) { return [] } }
    readonly property var camaras: {
        const v = _juntas(_videos.filter(n => !_dePantalla(n)))
        _directas.forEach(a => {
            const e = Estado.entrada(a.orden), nombre = e ? e.name : a.nombre
            if (!v.some(x => x.nombre === nombre)) v.push({ nombre: nombre, orden: a.orden || a.nombre, detalle: "", espera: false, nodo: null })
        })
        return v
    }
    readonly property bool enUso: grabando.length + camaras.length > 0 || compartiendo
}
