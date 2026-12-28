// SPDX-License-Identifier: GPL-3.0-or-later
// El asistente visto desde el shell (05 §20, 13 §10.2): lee lo que publica su servicio en
// $XDG_RUNTIME_DIR/aunori/asistente/estado.json y decide qué se ve: el orbe, la tarjeta o la píldora.
// No decide nada del asistente: sus botones mandan órdenes al servicio («aunori-asistente …») o al motor.
// En reposo el servicio no escribe nada: aquí no corre ni un temporizador.
pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland

Singleton {
    id: a
    FileView { id: f; path: (Quickshell.env("XDG_RUNTIME_DIR") || "/tmp") + "/aunori/asistente/estado.json"
               watchChanges: true; onFileChanged: reload(); printErrors: false }
    readonly property var e: { try { return JSON.parse(f.text()) || ({}) } catch (x) { return ({}) } }

    // La voz va aparte, unas 20 veces por segundo (13 §10.10): así seguirla no relee ni redibuja lo demás
    FileView { id: v; path: (Quickshell.env("XDG_RUNTIME_DIR") || "/tmp") + "/aunori/asistente/nivel"
               watchChanges: true; onFileChanged: reload(); printErrors: false; onTextChanged: a._oir(v.text()) }
    property real nivel: 0
    property real cierre: 0                   // cuánto lleva la pausa que termina la escucha
    property int pulso: 0                     // cuántos niveles han llegado: la onda avanza con cada uno
    function _oir(t) {
        const p = t.split(" "), n = Number(p[0]), c = Number(p[1])
        if (p.length !== 2 || isNaN(n) || isNaN(c)) return
        cierre = Math.max(0, Math.min(1, c)); nivel = Math.max(0, Math.min(1, n)); pulso = (pulso + 1) % 100000
    }
    readonly property real ventana: e.ventana || 0          // segundos que espera otra frase, para verlos pasar

    property real resta: 1                                  // qué parte le queda: en cuanto te oye, entera otra vez
    onVentanaChanged: _contar()
    onOigoChanged: _contar()
    function _contar() {
        cuenta.stop(); resta = 1
        if (ventana > 0 && sigue && oyendo && !oigo && !Tema.reducido) { cuenta.duration = ventana * 1000; cuenta.start() }
    }
    NumberAnimation { id: cuenta; target: a; property: "resta"; from: 1; to: 0 }

    readonly property string estado: e.estado || "apagado"
    // trabajando solo si el estado llegó fresco: uno viejo (el servicio murió a medias, el shell recién
    // arrancado) no deja el orbe girando para siempre
    property bool _fresco: false
    readonly property bool trabajando: _fresco && ["escuchando", "aprendiendo", "transcribiendo", "pensando", "confirmando", "hablando"].indexOf(estado) >= 0
    readonly property bool dictando: (e.modo || "") === "dictado"
    readonly property string nombre: e.nombre || Idioma.t("Asistente")
    // el cuadro abierto sin nada reciente: lo de la vez pasada no se enseña
    readonly property string texto: _limpia ? "" : e.texto || ""
    readonly property string decir: _limpia ? "" : e.decir || ""
    readonly property string aviso: _limpia ? "" : e.aviso || ""
    readonly property var pasos: _limpia ? [] : e.pasos || []
    readonly property var pendiente: e.pendiente || []
    // la guía en curso (13 §5.12): su paso, sus botones; mientras esté, la tarjeta no se va sola
    readonly property var guia: _limpia ? ({}) : e.guia || ({})
    readonly property bool enGuia: !!guia.id
    property bool aparte: false                  // hizo algo y lo cuenta: que no tape lo que abrió
    readonly property string motivo: e.motivo || ""         // por qué no escucha su nombre ahora, en palabras (13 §10.5)
    readonly property string relevo: e.relevo || ""         // el reconocedor elegido no arranca y sigue otro, en palabras (13 §10.1)
    readonly property bool sigue: e.sigue === true          // tras responder, espera otra frase (13 §10.2)
    readonly property bool abriendo: e.abriendo === true    // el micrófono (Bluetooth) aún no entrega audio
    readonly property bool oyendo: e.oyendo !== false      // el micrófono ya entrega audio: antes de eso no hay que hablar (13 §10.10)
    readonly property bool oye: e.oye === true              // hablando o preguntando, también escucha (13 §10.8 y §10.9)
    readonly property bool oigo: estado === "escuchando" && e.oigo === true    // ya oyó tu voz en esta escucha (13 §10.10)
    readonly property int seguro: e.seguro === undefined ? texto.length : e.seguro   // letras de «texto» que ya no cambian (13 §10.1)
    readonly property string mirando: estado === "pensando" ? (e.mirando || "") : ""   // qué mira de la pantalla, o qué lee (13 §5.5)
    readonly property bool firme: e.firme === true          // lo que pregunta no se puede deshacer: solo Enter o clic
    readonly property int van: e.van || 0                   // aprendiendo el nombre: muestras que van y cuántas son
    readonly property int de: e.de || 0
    // en pantalla completa o con un juego enfrente: la píldora, salvo para confirmar (05 §20)
    readonly property bool completa: { const w = ToplevelManager.activeToplevel; return !!(w && w.fullscreen) || Jugando.id !== "" }
    readonly property bool comoPildora: !escribiendo && estado !== "confirmando" && (dictando || completa)

    // lo que hace, en palabras (la cabecera de la tarjeta y la píldora)
    readonly property string enPalabras: {
        switch (estado) {
        case "escuchando": return abriendo || !oyendo ? Idioma.t("Abriendo el micrófono…") : dictando ? Idioma.t("Dictando…")
                                  : oigo ? Idioma.t("Te oigo…") : sigue ? Idioma.t("Te escucho…") : Idioma.t("Escuchando…")
        case "aprendiendo": return Idioma.t("Aprendiendo cómo me llamas · {n} de {total}", { n: Math.min(van + 1, de), total: de })
        case "transcribiendo": return Idioma.t("Transcribiendo…")
        case "pensando": return mirando !== "" ? mirando : oye ? Idioma.t("Pensando… · puedes agregar algo") : Idioma.t("Pensando…")
        case "confirmando": return Idioma.t("¿Lo hago?")
        case "hablando": case "respuesta": {
            if (_limpia) return ""
            if (e.origen === "claude-code") return Idioma.t("Respuesta de Claude Code")   // 13 §10.6
            if (estado === "hablando") return oye ? Idioma.t("Contestando… · habla y me callo") : Idioma.t("Contestando…")
            const base = e.cerebro ? Idioma.t("{ia} · {segundos} s", { ia: a.nombreIa(e.cerebro), segundos: Number(e.segundos || 0).toLocaleString(Idioma.locale, "f", 1) })
                                    : Idioma.t("Al momento")
            const quien = e.vio ? base + " · " + e.vio : base      // si miró la pantalla, ahí queda dicho
            // en un modo (ideas, tutor…), cuál: así se sabe que las frases siguientes van ahí (13 §7.3)
            return e.papel ? (e.papel === "ideas" ? Idioma.t("Modo ideas") : Idioma.t("Modo {modo}", { modo: e.papel })) + " · " + quien : quien
        }
        default: return ""
        }
    }
    function nombreIa(c) { return ({ claude: "Claude Code", agy: "Antigravity", opencode: "opencode", simulado: Idioma.t("Simulado") })[c] || c }

    // ── Qué se ve ──
    property string pantalla: ""              // donde empezó: la tarjeta no salta si el foco cambia
    property bool oculta: false               // la cerró la persona (vuelve con la próxima escucha)
    property bool encima: false               // el puntero sobre la tarjeta: no se va
    property bool _vigente: false
    readonly property bool mostrar: escribiendo || (_fresco && estado === "confirmando") || (_vigente && !oculta)

    // ── Escribirle (13 §11.1) ──
    property bool escribiendo: false          // el cuadro tiene el teclado: la tarjeta no se va
    readonly property bool _limpia: escribiendo && !_vigente
    property real _pregunto: 0                // desde cuándo pregunta: un Enter de más, justo al salir la pregunta, no es un «sí»
    onEstadoChanged: if (estado === "confirmando") _pregunto = Date.now()
    function escribir(enFoco) {               // enFoco: con el atajo, en la pantalla donde se está; con un clic, donde ya está
        if (enFoco || !mostrar) pantalla = Estado.pantallaFoco
        oculta = false; escribiendo = true; vence.stop()
        if (trabajando) orden(["escrito", ""])                  // si escuchaba, ya no
    }
    function dejarDeEscribir() { if (!escribiendo) return; escribiendo = false; if (!trabajando) vence.restart() }
    // Lo que se le ha dicho, escrito o hablado, para volver a pedirlo con ↑ (05 §20). Solo en memoria
    property var dichos: []
    function _anotar(t) { if (t !== "" && dichos[dichos.length - 1] !== t) dichos = dichos.filter(x => x !== t).concat([t]).slice(-30) }
    function enviar(t) {
        t = t.trim()
        if (t !== "") { _anotar(t); orden(["escrito", t]) }
        else if (estado === "confirmando" && Date.now() - _pregunto > Tema.espera("asistente_sin_querer")) orden(["confirmar", "si"])
    }
    function nueva() { orden(["nuevo"]); _vigente = false }     // empezar de cero: lo de antes no cuenta
    function escapar() { if (estado === "confirmando") orden(["confirmar", "no"]); else cerrar() }
    // la luz de arriba (05 §20): de reojo, qué está haciendo
    readonly property bool conLuz: e.luz !== false && trabajando && !dictando && !completa
    readonly property int _vence: comoPildora ? Tema.espera("asistente_pildora") : e.callada === true ? Tema.espera("asistente_callada") : Tema.espera("asistente_respuesta")
    Timer { id: vence; interval: a._vence; onTriggered: if (!a.encima && !a.escribiendo && !a.enGuia) a._vigente = false }
    onEncimaChanged: if (!encima && _vigente && !trabajando && !escribiendo) vence.restart()

    property int _vez: -1
    readonly property int vez: e.vez || 0
    onVezChanged: { _mirar(); if (ventana > 0) _contar() }
    function _mirar() {
        // un estado viejo (el shell recién arrancado) no se muestra: solo lo de los últimos 15 s
        const fresco = (Date.now() / 1000 - (e.hora || 0)) < 15
        if (vez === _vez) return
        _vez = vez
        _fresco = fresco
        if (!fresco) { _vigente = false; return }
        if (e.suelta === true) aparte = e.callada !== true
        else if (estado === "pensando" || estado === "escuchando" || estado === "reposo") aparte = false
        if (trabajando) {
            if (estado === "escuchando") escribiendo = false                     // se le va a hablar: el teclado regresa a su ventana
            if ((estado === "escuchando" && !sigue || !_vigente) && !escribiendo) { pantalla = Estado.pantallaFoco; oculta = false }
            _vigente = true; vence.stop()
        } else if (estado === "respuesta" || (estado === "reposo" && (aviso || texto && dictando))) {
            if (!pantalla) pantalla = Estado.pantallaFoco
            _vigente = true
            if (estado === "respuesta" && !dictando) _anotar(e.texto || "")
            if (escribiendo && estado === "respuesta" && (e.callada === true || e.suelta === true)) escribiendo = false   // hizo algo: el teclado, a lo que abrió
            if (!escribiendo) vence.restart()
        } else {
            _vigente = false
        }
    }

    // ── Órdenes ──
    function orden(args) { Quickshell.execDetached(["aunori-asistente"].concat(args)) }
    // Cerrar es cerrar (13 §2): siempre se lo dice al servicio, aunque aquí se vea quieto (quizá está por escuchar otra vez)
    function cerrar() { if (estado !== "apagado") orden(["terminar"]); escribiendo = false; oculta = true }
    function alternar() { if (_vigente && !oculta) oculta = true; else if (_vigente) oculta = false }
    property var deshechos: ({})
    function deshacer(registro) {
        if (!registro || deshechos[registro]) return
        Estado.orden(["accion", "deshacer", registro])
        const d = Object.assign({}, deshechos); d[registro] = true; deshechos = d
    }
}
