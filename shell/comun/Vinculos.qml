// SPDX-License-Identifier: GPL-3.0-or-later
// Bluetooth, para todo el shell (05 §4): qué se está haciendo con cada aparato, por qué falló el último intento y
// qué pregunta el que se vincula. Lo hace un agente propio (motor/aunori/bluetooth.py) que vive mientras el
// Bluetooth está encendido; aquí se le escribe y se le escucha, una línea JSON cada vez.
// Lo que pregunta sale en la lista de aparatos si está a la vista; si no, en un aviso con sus botones.
pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Bluetooth
import Quickshell.Io

Singleton {
    id: v
    readonly property var adaptador: Bluetooth.defaultAdapter
    readonly property bool encendido: !!adaptador && adaptador.enabled
    readonly property var aparatos: adaptador ? adaptador.devices.values : []
    readonly property var conectados: encendido ? aparatos.filter(x => x.connected) : []

    property var fases: ({})               // dirección → vincular · conectar · desconectar · olvidar
    property var fallos: ({})              // dirección → qué pasó en el último intento, en palabras
    property var senal: ({})               // dirección → dBm de lo que se ve ahora
    property var tipos: ({})               // dirección → audifonos, bocina, teclado…
    property var pedido: null              // { pide, id, nombre, clase, codigo, escritas, propio }
    property string falta: ""              // el agente no se pudo poner en marcha, y qué hacer
    readonly property bool visible: encendido && adaptador.discoverable

    function nombreDe(x) { return x ? x.name || x.deviceName || Idioma.t("Sin nombre") : "" }
    // los que no dicen cómo se llaman traen su dirección por nombre
    function sinNombre(x) { return !x.deviceName && (!x.name || x.name.replace(/-/g, ":").toUpperCase() === x.address) }
    readonly property var _iconos: ({ audifonos: "audifonos", bocina: "bocina", microfono: "microfono", teclado: "teclado", raton: "raton", control: "mando", telefono: "telefono",
                                      reloj: "reloj", computadora: "computadora", impresora: "impresora", camara: "video", monitor: "pantalla" })
    readonly property var _nombresTipo: ({ audifonos: Idioma.t("Audífonos"), bocina: Idioma.t("Bocina"), microfono: Idioma.t("Micrófono"), teclado: Idioma.t("Teclado"), raton: Idioma.t("Ratón"),
                                           control: Idioma.t("Control"), telefono: Idioma.t("Teléfono"), reloj: Idioma.t("Reloj"), computadora: Idioma.t("Computadora"),
                                           impresora: Idioma.t("Impresora"), camara: Idioma.t("Cámara"), monitor: Idioma.t("Pantalla") })
    function tipoDe(x) { return x ? _nombresTipo[tipos[x.address]] || "" : "" }
    function iconoDe(x) { return x ? _iconos[tipos[x.address]] || "bluetooth" : "bluetooth" }

    // ── pedir ──
    function vincular(x) { _haz("vincular", x) }
    function conectar(x) { _haz("conectar", x) }
    function desconectar(x) { _haz("desconectar", x) }
    function olvidar(x) { _haz("olvidar", x) }
    function cancelar(x) { if (!_di({ orden: "cancelar", id: x.address })) x.disconnect() }
    function responder(valor) { if (pedido) _di({ orden: "responder", pide: pedido.pide, valor: valor }) }
    function dejarVer(si) { _di({ orden: "visible", valor: si }) }
    function perdonar(x) { if (fallos[x.address]) _anota("fallos", x.address, "") }

    function _di(o) { if (agente.running) agente.write(JSON.stringify(o) + "\n"); return agente.running }
    function _anota(donde, id, que) { const n = Object.assign({}, v[donde]); if (que) n[id] = que; else delete n[id]; v[donde] = n }
    function _haz(orden, x) {
        _anota("fallos", x.address, "")
        if (_di({ orden: orden, id: x.address, nombre: nombreDe(x) })) return
        if (orden === "conectar") x.connect()              // sin el agente queda lo que no pregunta nada
        else if (orden === "desconectar") x.disconnect()
        else if (orden === "olvidar") x.forget()
        else _anota("fallos", x.address, falta || Idioma.t("El Bluetooth todavía está despertando. Inténtalo en un momento."))
    }

    // «aunori bt emparejar» (la terminal, el asistente): lo hace este mismo agente, y lo que pregunte sale en pantalla
    IpcHandler {
        target: "bluetooth"
        function vincular(id: string): string { const x = v.aparatos.find(a => a.address === id); if (!agente.running) return "sin-agente"; if (!x) return "no-esta"; v.vincular(x); return "bien" }
        function estado(id: string): string { return JSON.stringify({ fase: v.fases[id] || "", fallo: v.fallos[id] || "" }) }
    }

    // ── escuchar ──
    Process {
        id: agente
        command: ["aunori", "bt", "agente"]
        stdinEnabled: true
        stdout: SplitParser { onRead: linea => v._llega(linea) }
        onExited: codigo => { v.fases = ({}); v.pedido = null; v.senal = ({}); if (codigo !== 3) { v._caidas++; reintento.restart() } }
    }
    property int _caidas: 0
    readonly property bool _quiere: encendido && falta === ""
    on_QuiereChanged: _acuerda()
    Component.onCompleted: _acuerda()
    function _acuerda() { if (agente.running !== _quiere) agente.running = _quiere }
    Timer { id: reintento; interval: Math.min(60000, 1500 * Math.pow(2, v._caidas)); onTriggered: v._acuerda() }

    function _llega(linea) {
        let x; try { x = JSON.parse(linea) } catch (e) { return }
        if (x.que === "fase") _anota("fases", x.id, x.fase)
        else if (x.que === "fallo") { _anota("fallos", x.id, x.motivo === "cancelado" ? "" : x.texto); if (x.motivo !== "cancelado") _dilo(x.id, x.nombre, x.texto) }
        else if (x.que === "hecho") { _anota("fallos", x.id, ""); if (x.orden === "vincular") _dilo(x.id, x.nombre, Idioma.t("Quedó vinculado: la próxima vez se conecta solo.")) }
        else if (x.que === "pide") { pedido = x; _pregunta() }
        else if (x.que === "ya") { if (pedido && pedido.pide === x.pide) pedido = null }
        else if (x.que === "cerca") senal = x.senal
        else if (x.que === "tipos") tipos = x.tipos
        else if (x.que === "listo") _caidas = 0
        else if (x.que === "falta") falta = x.texto
    }
    onPedidoChanged: if (!pedido && _aviso) { Avisos.borrar(_aviso); _aviso = null }

    // ── si la lista no está a la vista ──
    property var _miran: []
    function mira(quien, si) { _miran = _miran.filter(x => x !== quien).concat(si ? [quien] : []); if (si && _aviso) { Avisos.borrar(_aviso); _aviso = null } else _pregunta() }
    property var _aviso: null
    function _dilo(id, nombre, texto) { if (!_miran.length) Avisos.propio(texto, "", null, nombre, _iconos[tipos[id]] || "bluetooth") }
    function _pregunta() {
        const p = pedido
        if (!p || _miran.length || (_aviso && _aviso.pide === p.pide)) return
        const si = { texto: p.clase === "servicio" ? Idioma.t("Dejar entrar") : Idioma.t("Vincular"), hacer: () => v.responder(true) }
        const no = { texto: Idioma.t("No"), hacer: () => v.responder(false) }
        const abrir = { texto: Idioma.t("Ver"), hacer: () => Estado.panel = { nombre: "bluetooth", pantalla: Estado.pantallaFoco } }
        const codigo = p.codigo.length === 6 ? p.codigo.slice(0, 3) + " " + p.codigo.slice(3) : p.codigo
        const vincular = Idioma.t("Vincular «{nombre}»", { nombre: p.nombre }), dibujo = _iconos[tipos[p.id]] || "bluetooth"
        const [titulo, texto, botones] = p.clase === "confirmar" ? [vincular, Idioma.t("¿Ves el número {codigo} en su pantalla?", { codigo: codigo }), [si, no]]
            : p.clase === "permiso" ? [vincular, Idioma.t("Quiere vincularse con este equipo. Acepta solo si lo pediste tú."), [si, no]]
            : p.clase === "servicio" ? ["«" + p.nombre + "»", Idioma.t("Quiere conectarse a este equipo."), [si, no]]
            : p.clase === "mostrar" ? [vincular, Idioma.t("Escribe {codigo} en él y pulsa Intro.", { codigo: codigo }), [abrir]]
            : [vincular, Idioma.t("Pide un código."), [abrir]]
        _aviso = Avisos.pregunta(titulo, texto, botones, dibujo)
        _aviso.pide = p.pide
    }
}
