// SPDX-License-Identifier: GPL-3.0-or-later
// Estado compartido del shell (02 §2): solo lee archivos que escriben el motor y Hyprland, y pide; nunca escribe datos (los cambios van por hyprctl eval, AUNORI.*, canal 4, o la orden aunori, canal 1).
// Lee: $XDG_RUNTIME_DIR/aunori/escritorios.json (mapa vivo, hypr/lua/06) · ~/.cache/aunori/atajos.json (roles y apps, 09 §5.3)
//      ~/.config/aunori/entornos.json y elementos.json (06 §8, del motor) · plantillas/modelos.json y sugerencias.json (06 §2)
pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Hyprland
import Quickshell.Wayland

Singleton {
    id: e

    readonly property string _run: (Quickshell.env("XDG_RUNTIME_DIR") || "/tmp") + "/aunori"
    readonly property string _state: (Quickshell.env("XDG_STATE_HOME") || Quickshell.env("HOME") + "/.local/state") + "/aunori"
    FileView { id: fAju; path: e._config + "/ajustes.json"; watchChanges: true; onFileChanged: reload(); printErrors: false; onLoaded: e._ajuListo = true; onLoadFailed: e._ajuListo = true }
    property bool _ajuListo: false
    readonly property var ajustes: _json(fAju) || ({})
    FileView { id: fClima; path: e._state + "/clima.json"; watchChanges: true; onFileChanged: reload(); printErrors: false }
    readonly property var clima: _json(fClima) || ({})
    // El árbitro de energía (08 §3.2): perfil y su motivo, lo escribe aunori-sesion cada 10 s
    FileView { id: fEnergia; path: (Quickshell.env("XDG_RUNTIME_DIR") || "/tmp") + "/aunori/energia.json"; watchChanges: true; onFileChanged: reload(); printErrors: false }
    readonly property var energia: _json(fEnergia) || ({})
    readonly property string _cache: (Quickshell.env("XDG_CACHE_HOME") || Quickshell.env("HOME") + "/.cache") + "/aunori"
    readonly property string _config: (Quickshell.env("XDG_CONFIG_HOME") || Quickshell.env("HOME") + "/.config") + "/aunori"
    FileView { id: fEsc; path: e._run + "/escritorios.json"; watchChanges: true; onFileChanged: reload(); printErrors: false }
    FileView { id: fAtajos; path: e._cache + "/atajos.json"; watchChanges: true; onFileChanged: reload(); printErrors: false }
    FileView { id: fEnt; path: e._config + "/entornos.json"; watchChanges: true; onFileChanged: reload(); printErrors: false }
    FileView { id: fEle; path: e._config + "/elementos.json"; watchChanges: true; onFileChanged: reload(); printErrors: false }
    FileView { id: fTar; path: e._config + "/tareas.json"; watchChanges: true; onFileChanged: reload(); printErrors: false }
    readonly property var tareas: ((_json(fTar) || { tareas: [] }).tareas || [])
    FileView { id: fAge; path: e._config + "/agenda.json"; watchChanges: true; onFileChanged: reload(); printErrors: false }
    FileView { id: fMod; path: Quickshell.shellDir + "/../plantillas/modelos.json"; printErrors: false }
    FileView { id: fSug; path: Quickshell.shellDir + "/../plantillas/sugerencias.json"; printErrors: false }
    FileView { id: fEntF; path: Quickshell.shellDir + "/../plantillas/entornos.json"; printErrors: false }

    function _json(f) { try { return JSON.parse(f.text()) } catch (x) { return null } }

    // ── Entornos y elementos (06) · sin entornos.json todavía (nadie cambió nada): los de fábrica, solo «Personal»
    readonly property var entornos: ((_json(fEnt) || _json(fEntF) || { entornos: [] }).entornos || [])
    readonly property string entornoUltimo: (_json(fEnt) || {}).ultimo || ""   // el último al que se entró (06 §6.1)
    readonly property var activos: entornos.filter(x => x.estado === "activo")
    readonly property var elementos: ((_json(fEle) || { elementos: [] }).elementos || [])
    readonly property var eventos: ((_json(fAge) || { eventos: [] }).eventos || [])
    // Google conectado (cuentas.json, solo ese dato): las sugerencias de conectarlo ya no salen
    FileView { id: fCue; path: e._config + "/cuentas.json"; watchChanges: true; onFileChanged: reload(); printErrors: false }
    readonly property bool googleConectada: !!((_json(fCue) || {}).google || {}).conectada
    readonly property bool googleCalendario: googleConectada && (((_json(fCue) || {}).google || {}).servicios || {}).calendar !== false
    // Lo de un día (Date): eventos de agenda.json y clases de los horarios, por hora
    function delDia(d) {
        const f = Qt.formatDate(d, "yyyy-MM-dd"), dia = (d.getDay() + 6) % 7 + 1
        const l = eventos.filter(x => x.fecha === f).map(x => ({ tipo: "evento", id: x.id, elemento: x.elemento || "", titulo: x.titulo, hora: x.hora || "", fin: x.fin || "",
                  color: x.elemento ? ((elementos.find(y => y.id === x.elemento) || {}).color || "") : "" }))
        elementos.forEach(x => (x.horario || []).forEach(h => { if (h.dia === dia) l.push({ tipo: "clase", id: x.id, elemento: x.id, titulo: x.nombre, hora: h.inicio, fin: h.fin, color: x.color }) }))
        return l.sort((a, b) => (a.hora || "") < (b.hora || "") ? -1 : ((a.hora || "") > (b.hora || "") ? 1 : 0)) }
    readonly property var modelos: (_json(fMod) || { plantillas: {}, colores: [], iconos: [] })
    readonly property var sugerencias: (_json(fSug) || {})
    function entorno(numero) { return entornos.find(x => x.numero === numero) || { id: "", numero: numero, nombre: Idioma.t("Personal"), icono: "casa", color: "", plantilla: "personal", muelle: [], inicio: [], descartadas: [], estado: "activo" } }
    function cuantos(n, plantilla) {
        if (plantilla === "juegos") return juegosInstalados === 0 ? Idioma.t("sin juegos") : Idioma.n(juegosInstalados, "1 juego", "{n} juegos")
        if (plantilla === "escuela") return n === 0 ? Idioma.t("sin materias") : Idioma.n(n, "1 materia", "{n} materias")
        if (plantilla === "trabajo") return n === 0 ? Idioma.t("sin proyectos") : Idioma.n(n, "1 proyecto", "{n} proyectos")
        if (plantilla === "medios") return n === 0 ? Idioma.t("sin colecciones") : Idioma.n(n, "1 colección", "{n} colecciones")
        return n === 0 ? Idioma.t("sin elementos") : Idioma.n(n, "1 elemento", "{n} elementos")
    }
    function modelo(plantilla) {   // la plantilla con sus palabras en el idioma activo
        const base = (modelos.plantillas || {})[plantilla] || { nombre: "Personal", elemento: "elemento", elementos: "Elementos", agregar: "Agregar elemento", tarea: "pendiente" }
        const tarea = base.tarea || "pendiente"
        return Object.assign({}, base, { nombre: base.nombre ? Idioma.t(base.nombre) : "", elemento: Idioma.t(base.elemento || "elemento"),
            elementos: Idioma.t(base.elementos || "Elementos"), agregar: Idioma.t(base.agregar || "Agregar elemento"), tarea: Idioma.t(tarea),
            tareas: tarea === "entrega" ? Idioma.t("Entregas") : tarea === "tarea" ? Idioma.t("Tareas") : tarea === "misión" ? Idioma.t("Misiones") : Idioma.t("Pendientes") })
    }
    function elementosDe(numero) { const id = entorno(numero).id; return elementos.filter(x => x.entorno === id).sort((a, b) => ((a.orden ?? a.posicion) - (b.orden ?? b.posicion)) || a.posicion - b.posicion) }
    function elementoEn(numero, posicion) { return elementosDe(numero).find(x => x.posicion === posicion) || null }
    function muelleDe(numero) {
        const roles = {}; atajos.forEach(a => { if (a.id.indexOf("rol-") === 0 && a.activo && a.app) roles[a.id.slice(4)] = a })
        return (entorno(numero).muelle || []).map(r => {
            if (roles[r]) return { id: "rol-" + r, nombre: Idioma.t(roles[r].nombre.replace(/^Rol /, "")), app: roles[r].app, clave: r }
            const d = e.entrada(r); return d ? { id: "", nombre: d.name, app: r, clave: r } : null
        }).filter(x => x)
    }
    readonly property var escritorios: _json(fEsc) || ({ pantallas: [] })
    readonly property var atajos: (_json(fAtajos) || { atajos: [] }).atajos
    function pantalla(nombre) { return (escritorios.pantallas || []).find(x => x.nombre === nombre) || { nombre: nombre, indice: 0, entorno: 1, lugar: { tipo: "inicio" }, grupos: [] } }
    function id(k, ent, p, n) { const base = 200000 * k + 1000 * ent; return (p === undefined || p === null) ? base + 1 : p === 0 ? 1999990 + n : base + 10 * p + n }

    // La entrada .desktop de una orden («dolphin» → org.kde.dolphin): por id, por nombre o por lo que ejecuta
    property var _entCache: ({})
    Connections { target: DesktopEntries.applications; ignoreUnknownSignals: true; function onValuesChanged() { e._entCache = {} } }
    function entrada(orden) {
        const bin = (orden || "").split(" ")[0]
        if (!bin) return null
        if (Object.prototype.hasOwnProperty.call(_entCache, bin)) return _entCache[bin]
        let r = DesktopEntries.byId(bin) || DesktopEntries.heuristicLookup(bin)
        if (!r) {
            const ls = DesktopEntries.applications.values
            for (let i = 0; i < ls.length; i++) {
                const c = ls[i].command || []
                if (c.length && c[0].split("/").pop() === bin && !ls[i].noDisplay) { r = ls[i]; break }
            }
        }
        _entCache[bin] = r || null
        return r || null
    }

    // Pantalla cuya barra tiene el foco de teclado (Super + B); "" = ninguna
    property string focoBarra: ""
    property string focoMuelle: ""          // Super + W: la pantalla cuyo muelle tiene el teclado
    // La barra y el muelle toman TODO el teclado mientras se manejan con él: nunca debe quedarse atrapado. Se suelta con Esc, al activar algo, al abrirse un panel, el menú o el selector, al cambiar de escritorio, y solo tras 5 s sin tocar nada
    readonly property bool tecladoTomado: focoBarra !== "" || focoMuelle !== ""
    function soltarTeclado() { focoBarra = ""; focoMuelle = "" }
    function teclaUsada() { if (tecladoTomado) guardaTeclado.restart() }
    Timer { id: guardaTeclado; interval: 5000; running: e.tecladoTomado; onTriggered: e.soltarTeclado() }
    // ¿lo que se abre viene del teclado (Super + B, Intro)? Entonces recibe el teclado y su primer control queda elegido
    property bool abiertoConTeclado: false
    onPanelChanged: { if (panel) { abiertoConTeclado = tecladoTomado; soltarTeclado() } else abiertoConTeclado = false
                      if (!panel || panel.nombre !== "atajos") atajosAgregar = false
                      if (!panel && _ultimoPanel && !porHover) _hoverCerrado = _encimaDe ? _ultimoPanel : ""; _ultimoPanel = panel ? panel.nombre : "" }
    onBuscadorChanged: if (buscador) soltarTeclado()
    onSelectorChanged: { if (selector) { abiertoConTeclado = tecladoTomado; soltarTeclado() }
                         if (!selector && _ultimoSelector && !porHover) _hoverCerrado = _encimaDe ? "entornos" : ""; _ultimoSelector = selector || "" }
    Connections { target: Hyprland; function onFocusedWorkspaceChanged() { e.soltarTeclado() } }
    property string selector: ""; property int selectorElegido: 0; property bool selectorTeclado: false; property string modoTeclado: ""   // el submapa de Hyprland
    readonly property string pantallaFoco: Hyprland.focusedMonitor ? Hyprland.focusedMonitor.name : ""
    property var formulario: null
    readonly property var paneles: ["centro", "avisos", "calendario", "medios", "apagado", "apps", "portapapeles", "pantallas", "captura", "atajos", "ajustes", "elemento", "juegos", "misiones", "rendimiento", "microfono", "bluetooth"]
    property var modoJuegos: ({}); property string juegosApp: ""
    function releerJuegos() { contarJuegos() }
    // Juegos y tiendas: cada minuto, al abrir el selector o el Inicio de Juegos y con «Actualizar»; los nuevos llegan solos al muelle y se avisan
    property var juegos: []; property var tiendas: []; property bool _juegosPedidos: false   // juegos: { id, nombre, icono, lanzar, ultimo, origen } · tiendas: { id, nombre, instalada, juegos, lanzar, app, texto, elementos }
    readonly property int juegosInstalados: juegos.length
    function irA(id, pantalla) { const t = tiendaDe({ id: id }); if (t && !t.instalada) tarjeta = { id: id, pantalla: pantalla || pantallaFoco }; else orden(["grupo", "ir", id]) }   // una tienda sin instalar: su tarjeta, con «Instalar»
    function tiendaDe(x) { return x ? tiendas.find(t => (t.elementos || []).indexOf(x.id) >= 0) || null : null }
    readonly property bool _hayJuegos: entornos.some(x => x.plantilla === "juegos" && x.estado === "activo")
    Timer { interval: 60000; repeat: true; running: e._hayJuegos; onTriggered: e.contarJuegos() }
    Process { id: cuentaJuegos; running: true; command: ["aunori", "juegos", "actualizar", "--json"]
              stdout: StdioCollector { onStreamFinished: { try { const r = JSON.parse(text), d = r.datos || {}; e.juegos = d.juegos || []; e.tiendas = d.tiendas || []; if (d.modo) e.modoJuegos = d.modo
                  if (d.pendiente) e.orden(["juegos", "sincronizar"]); if (e._juegosPedidos || (d.nuevos || []).length) e.pildora(r.mensaje) } catch (x) { } e._juegosPedidos = false } } }
    function contarJuegos(pedido) { if (pedido) _juegosPedidos = true; cuentaJuegos.running = true }   // pedido: con «Actualizar», el resultado se dice siempre
    // Jugar: en los escritorios de su tienda; los de Easy Anti-Cheat fuera del modo juegos ofrecen cambiar («juego:<id>» en juegosApp: «Abrir sin cambiar» lo abre igual)
    function jugar(j) {
        if (!j) return
        if (j.eac && modoJuegos.disponible && !modoJuegos.activo) { juegosApp = "juego:" + j.id; _cerrarOtros("panel"); panel = { nombre: "juegos", pantalla: pantallaFoco }; return }
        orden(["juegos", "jugar", j.id])
    }
    function iconoJuego(j) { const i = (j && j.icono) || ""; return i.startsWith("/") ? "file://" + i : Quickshell.iconPath(i, "applications-games") }
    function ofrecerJuegos(app) {
        if (modoJuegos.disponible === false) { nueva(app); return }   // sin núcleo EAC: se abre y ya
        juegosApp = app; _cerrarOtros("panel"); panel = { nombre: "juegos", pantalla: pantallaFoco }
    }
    property var indicador: null; property string apagado: ""; property string pantallasModo: ""; property string captura: ""
    property string capturaHecha: ""; property string capturaPantalla: ""
    onCapturaHechaChanged: capturaPantalla = capturaHecha ? pantallaFoco : ""
    property int capturaEsperar: 0; property bool capturaEditar: false; property bool capturaMicro: false; property var tarjeta: null; property bool grabando: false
    property var pantallasConfirmar: null; property string pantallasConfirmarPantalla: ""
    onPantallasConfirmarChanged: pantallasConfirmarPantalla = pantallasConfirmar ? (pantallasConfirmar.pantalla || pantallaFoco) : ""
    property var buscador: null; readonly property var modosBuscador: ["apps"]
    property var pildoraDato: null; property int _ind: 0
    function pildora(texto, mas) { pildoraDato = Object.assign({ texto: texto, pantalla: pantallaFoco, n: ++_ind }, mas || {}) }   // sale donde estás; mas: { icono, hacer, dura } la vuelve una oferta (05 §2.2)
    property double _deslizado: 0
    function deslizando() { _deslizado = Date.now() }
    function indicar(tipo, valor, mudo) { if (Date.now() - _deslizado >= 1500) indicador = { tipo: tipo, valor: valor, mudo: !!mudo, n: ++_ind } }
    property var panel: null; property string bienvenida: ""; property int recorrido: 0; property bool ofrecerRecorrido: false
    property int bienvenidaIr: -1; property var marcas: []
    property string _gecos: ""
    Process { running: true; command: ["sh", "-c", "getent passwd \"$USER\" | cut -d: -f5 | cut -d, -f1 | cut -d' ' -f1"]
              stdout: StdioCollector { onStreamFinished: { const n = text.trim() || Quickshell.env("USER") || ""; e._gecos = n === n.toUpperCase() || n === n.toLowerCase() ? n.charAt(0).toUpperCase() + n.slice(1).toLowerCase() : n } } }
    readonly property string nombreUsuario: ((ajustes.primer_uso || {}).nombre || "").trim() || _gecos
    property bool _regenTema: false
    Timer { interval: 400; running: !Tema.listo && !e._regenTema; onTriggered: { e._regenTema = true; regenTema.running = true } }
    Process { id: regenTema; command: ["sh", "-c", 'python3 -IB "$1/generar_paletas.py" --tablas && python3 -IB "$1/generar_iconos.py"', "_", Quickshell.shellDir + "/../tema"]
              onExited: { if (typeof Tema.recargar === "function") Tema.recargar() } }
    FileView { id: fVista; path: (Quickshell.env("XDG_RUNTIME_DIR") || "/tmp") + "/aunori/bienvenida-vista"; printErrors: false }
    Timer {
        interval: 2500; running: true
        onTriggered: if (Llegada.fase !== "") restart()   // primero se elige qué hacer hoy (05 §19)
                     else if ((fAju.loaded || e._ajuListo) && !fVista.loaded) {
            const pu = Estado.ajustes.primer_uso || {}; if (!pu.hecho) Estado.bienvenida = Estado.pantallaFoco; else if (pu.recorrido !== false) Estado.ofrecerRecorrido = true
            Quickshell.execDetached(["sh", "-c", "mkdir -p \"$XDG_RUNTIME_DIR/aunori\" && touch \"$XDG_RUNTIME_DIR/aunori/bienvenida-vista\""])
        }
    }
    // Apoyo en Ko-fi (09 §6.4): una vez por encendido, a los 30 min de sesión, y solo cuando nada
    // está pasando (bienvenida, recorrido, edición, No molestar, un juego, una ventana a pantalla
    // completa o la pantalla bloqueada: espera y vuelve a mirar cada minuto). La marca va en
    // XDG_RUNTIME_DIR, que se borra al apagar, así que reiniciar el shell no lo repite.
    readonly property string urlKofi: "https://ko-fi.com/fb147"
    readonly property string urlRepo: "https://github.com/fb147/aunori"
    readonly property string urlVideos: "https://www.youtube.com/@fb147-v"
    property bool ofrecerApoyo: false
    property bool _apoyoListo: false; property bool _apoyoHecho: false
    FileView { id: fApoyo; path: (Quickshell.env("XDG_RUNTIME_DIR") || "/tmp") + "/aunori/apoyo-visto"; printErrors: false }
    Timer { interval: 30 * 60 * 1000; running: true; onTriggered: e._apoyoListo = true }
    Timer {
        interval: 60 * 1000; repeat: true; triggeredOnStart: true
        running: e._apoyoListo && !e._apoyoHecho && !fApoyo.loaded && (e.ajustes.primer_uso || {}).apoyo !== false
        onTriggered: {
            const w = ToplevelManager.activeToplevel
            if (e.bienvenida !== "" || e.recorrido !== 0 || e.ofrecerRecorrido || e.editando !== "" || Avisos.noMolestar || Llegada.fase !== ""
                || Jugando.id !== "" || (w && w.fullscreen) || vBloqueo.running) return
            vBloqueo.running = true
        }
    }
    Process {   // hyprlock es otro programa: con la pantalla bloqueada (sale 0), a esperar
        id: vBloqueo; command: ["pidof", "-q", "hyprlock"]
        onExited: code => {
            if (code === 0 || e._apoyoHecho) return
            e._apoyoHecho = true; e.ofrecerApoyo = true
            Quickshell.execDetached(["sh", "-c", "mkdir -p \"$XDG_RUNTIME_DIR/aunori\" && touch \"$XDG_RUNTIME_DIR/aunori/apoyo-visto\""])
        }
    }
    readonly property string _pistasRuta: (Quickshell.env("XDG_STATE_HOME") || Quickshell.env("HOME") + "/.local/state") + "/aunori/pistas"
    FileView { id: fPistas; path: Estado._pistasRuta; printErrors: false; watchChanges: true; onFileChanged: reload() }
    readonly property var pistasVistas: (fPistas.text() || "").split("\n").filter(x => x)
    property var _pistasLocal: []
    readonly property bool pistasLibres: bienvenida === "" && recorrido === 0 && !ofrecerRecorrido && !ofrecerApoyo && editando === "" && Llegada.fase === ""
    property string pistaTurno: ""
    function pistaPendiente(clave) { return pistasLibres && pistasVistas.indexOf(clave) < 0 && _pistasLocal.indexOf(clave) < 0 }
    function pistaVista(clave) {
        const cs = (Array.isArray(clave) ? clave : [clave]).filter(x => x && _pistasLocal.indexOf(x) < 0 && pistasVistas.indexOf(x) < 0)
        if (!cs.length) return
        _pistasLocal = _pistasLocal.concat(cs)
        cPistas.createObject(e, { command: ["sh", "-c", 'mkdir -p "$(dirname "$1")" && shift && printf "%s\\n" "$@" >> "$0"', e._pistasRuta, e._pistasRuta].concat(cs) })
    }
    Component { id: cPistas; Process { running: true; onExited: { fPistas.reload(); destroy() } } }
    function recorrer() { _cerrarOtros(""); ajustesVentana = null; ofrecerRecorrido = false; orden(["entorno", "inicio"]); recorrido = 1 }
    function marca(clave, pantalla) {
        const m = marcas.find(x => x.clave === clave && (!pantalla || x.pantalla === pantalla))
        return m ? m.medir() : null
    }
    // Temporizador de la isla (05 §2): { fin (ms), titulo, total (s) }. Lo pone «qs ipc call shell
    // temporizador <segundos> <título>» (un atajo propio o la terminal)
    property var temporizador: null
    function temporizar(segundos, titulo) { temporizador = { fin: Date.now() + segundos * 1000, titulo: titulo || Idioma.t("Temporizador"), total: segundos } }
    Timer {
        interval: 1000; repeat: true; running: !!Estado.temporizador
        onTriggered: if (Estado.temporizador && Date.now() >= Estado.temporizador.fin) {
            const t = Estado.temporizador.titulo; Estado.temporizador = null
            Quickshell.execDetached(["notify-send", "-a", "Aunori", "-u", "critical", "-i", "alarm", t, Idioma.t("Terminó la cuenta atrás.")])
            Avisos.sonar("alarm-clock-elapsed")
        }
    }
    // Una superficie flotante a la vez (05 §2): abrir una cierra las otras (Ajustes es ventana y se queda)
    function _cerrarOtros(menos) {
        if (menos !== "buscador") buscador = null; if (menos !== "panel") panel = null
        if (menos !== "apagado") apagado = ""; if (menos !== "captura") captura = ""; if (menos !== "pantallas") pantallasModo = ""
        if (menos !== "tarjeta") tarjeta = null; if (menos !== "formulario") formulario = null; if (menos !== "menu") menu = null
        if (menos !== "vista") vista = ""; if (menos !== "ventanas") ventanas = ""; if (menos !== "lateral") lateral = ""
        if (menos !== "selector") { selector = ""; selectorTeclado = false }
    }
    function mostrarSelector(n) {
        _cerrarOtros("")
        selectorTeclado = true; selectorElegido = n; selector = pantallaFoco
        cierreSelector.restart()
    }
    Timer { id: cierreSelector; interval: Tema.espera("selector_muestra"); onTriggered: { e.selector = ""; e.selectorTeclado = false } }
    // Pasar el puntero por la barra abre lo de esa zona (el menú de entornos, el calendario, los escritorios de un grupo) tras una pausa corta; si se abrió así, se cierra al salir de la barra y del panel. Con clic queda abierto. «datos»: de qué parte de la zona es (un grupo y dónde está)
    property bool porHover: false; property var _hoverPedido: null
    // Cerrado con clic o Esc con el puntero encima, la zona «recibía» otra vez el puntero y se reabría sola: no se abre por hover hasta que el puntero salga
    property string _hoverCerrado: ""; property string _encimaDe: ""; property string _ultimoPanel: ""; property string _ultimoSelector: ""   // los ponen onPanelChanged y onSelectorChanged
    function quitarHover(nombre) { abrirHover.stop(); porHover = false; if (panel && panel.nombre === nombre) panel = null; _hoverCerrado = _encimaDe ? nombre : "" }   // ya se eligió con un clic (si fue dentro del panel, el puntero ya no está en la zona)
    function hoverBarra(nombre, dentro, pantalla, datos) {
        const zona = nombre + (datos ? datos.posicion : ""); _encimaDe = dentro ? zona : _encimaDe === zona ? "" : _encimaDe   // la salida de una zona puede llegar después de la entrada a la otra: entonces no cuenta
        if (nombre === _hoverCerrado) { if (!dentro) _hoverCerrado = ""; return }
        if (dentro) { _hoverPedido = { nombre: nombre, pantalla: pantalla, datos: datos, zona: zona }; abrirHover.restart(); cierreHover.stop() }
        else if (!_hoverPedido || _hoverPedido.zona === zona) { abrirHover.stop(); if (porHover) cierreHover.restart() }
    }
    function hoverPanel(dentro) { if (!porHover) return; if (dentro) cierreHover.stop(); else cierreHover.restart() }
    Timer {
        id: abrirHover; interval: Tema.espera("hover_abrir")
        onTriggered: {
            const p = e._hoverPedido; if (!p || e.menu) return
            if (p.nombre === "entornos") { if (e.selector === p.pantalla) return; e._cerrarOtros("selector"); e.selector = p.pantalla }
            else { if (e.panel && e.panel.nombre === p.nombre && e.panel.pantalla === p.pantalla && e.panel.datos === p.datos) return; e._cerrarOtros("panel"); e.panel = { nombre: p.nombre, pantalla: p.pantalla, datos: p.datos } }
            e.porHover = true
        }
    }
    Timer { id: cierreHover; interval: Tema.espera("hover_cerrar")
        onTriggered: { if (!e.porHover) return; e.selector = ""; e.panel = null; e.porHover = false }   // porHover al final: no bloquea el próximo hover
    }
    property bool atajosAgregar: false
    function abrirPanel(nombre) { _irPanel(nombre, false) }
    function alternarPanel(nombre) { _irPanel(nombre, true) }
    function _irPanel(nombre, alternar) {
        porHover = false; abrirHover.stop(); const pf = pantallaFoco
        if (modosBuscador.indexOf(nombre) >= 0) { const b = alternar && buscador && buscador.modo === nombre && buscador.pantalla === pf ? null : { modo: nombre, pantalla: pf }; _cerrarOtros("buscador"); buscador = b; return }
        if (nombre === "ajustes") { if (alternar && ajustesVentana && ajustesVentana.pantalla === pf) ajustesVentana = null; else if (!ajustesVentana || alternar) abrirAjustes(""); return }
        if (nombre === "captura") { const c = alternar && captura === pf ? "" : pf; _cerrarOtros("captura"); captura = c; return }
        if (nombre === "pantallas") { const m = alternar && pantallasModo === pf ? "" : pf; _cerrarOtros("pantallas"); pantallasModo = m; return }
        if (nombre === "apagado") { const a = alternar && apagado === pf ? "" : pf; _cerrarOtros("apagado"); apagado = a; return }
        const pn = alternar && panel && panel.nombre === nombre && panel.pantalla === pf ? null : { nombre: nombre, pantalla: pf }
        _cerrarOtros("panel"); panel = pn; if (nombre === "avisos" && panel) Avisos.visto()
    }
    // Ajustes (05 §16): { pantalla, pagina, fila } mientras está abierto
    property var ajustesVentana: null
    function abrirAjustes(pagina, fila) {
        _cerrarOtros("")
        ajustesVentana = { pantalla: pantallaFoco, pagina: pagina || "", fila: fila || "" }
    }
    // Modo editar de Inicio (09 §2): la pantalla que se edita, la pestaña del editor y cuántos cambios lleva
    property string editando: ""
    property string pestanaEditor: "widgets"
    property int cambiosEditor: 0
    function editar(nombrePantalla, pestana) {
        const p = nombrePantalla || pantallaFoco
        if (editando && !pestana) { salirEditor(); return }
        _cerrarOtros("")
        if (!editando) { cambiosEditor = 0; hypr("AUNORI.escritorios.inicio(" + JSON.stringify(p) + ")") }
        pestanaEditor = pestana || "widgets"
        editando = p
    }
    function salirEditor() {
        if (!editando) return
        const ent = entorno(pantalla(editando).entorno || 1)
        if (cambiosEditor > 0) Avisos.propio(Idioma.n(cambiosEditor, "1 cambio en Inicio de {nombre}", "{n} cambios en Inicio de {nombre}", { nombre: ent.nombre }), "", null, Idioma.t("Cambios guardados"))
        editando = ""
    }
    // Un cambio hecho desde el editor: cuenta para «Deshacer (n)» y el aviso final
    function cambiar(args) { cambiosEditor++; ordenes([args]) }
    function deshacerEditor() { if (cambiosEditor > 0) { cambiosEditor--; ordenes([["accion", "deshacer"]]) } }
    property var menu: null                  // el menú de clic derecho abierto (superficies/menu)
    property string vista: ""                // pantalla con la vista de grupos abierta
    // Super + Alt + ↑/↓: la barra lateral con el teclado; la pantalla y la marca
    property string lateral: ""
    signal lateralMover(int d)
    signal lateralConfirmar()
    property int vistaElegido: 0             // lugar (1…) del grupo marcado con Tab
    property string ventanas: ""             // pantalla con el cambiador de ventanas (Alt + Tab)
    property var ventanasLista: []           // direcciones, en el orden de Hyprland
    property string ventanaElegida: ""
    // ── Pedir ─────────────────────────────────────────────────────────────────────────
    function hypr(lua) { Hyprland.dispatch("(function() " + lua + "\nreturn hl.dsp.no_op() end)()") }   // Lua por su socket: en 0.1 ms, en orden y con sus errores en el registro (con «hyprctl eval» eran 4 ms y dos seguidas podían cruzarse)
    function ir(numero) { hypr("AUNORI.escritorios.ir(" + numero + ")") }
    function atajo(idAtajo) { hypr("AUNORI.atajos.correr('" + idAtajo + "')") }
    function aviso(texto) { Avisos.propio(texto) }
    readonly property var _nombres: ({ centro: Idioma.t("Centro de control"), avisos: Idioma.t("Centro de avisos"),
        pantallas: Idioma.t("Modos de pantalla"), portapapeles: Idioma.t("Portapapeles"), ajustes: Idioma.t("Ajustes"), atajos: Idioma.t("Panel de Atajos"),
        apagado: Idioma.t("Menú de apagado"), captura: Idioma.t("Barra de captura"), calendario: Idioma.t("Calendario"), elemento: Idioma.t("Tarjeta del elemento"),
        microfono: Idioma.t("Micrófono"), bluetooth: "Bluetooth", "editar-inicio": Idioma.t("Editar Inicio") })
    function falta(panel) { aviso(Idioma.t("Aún no existe en Aunori: {nombre}", { nombre: _nombres[panel] || panel })) }
    // ¿hay tarjeta de Wi-Fi? Con el radio apagado la tarjeta deja de verse en NetworkManager; el interruptor no debe quedar sin poder encenderse
    property bool hayWifi: false
    Process { running: true; command: ["sh", "-c", "ls /sys/class/ieee80211 2>/dev/null | grep -q . && echo 1"]
              stdout: StdioCollector { onStreamFinished: e.hayWifi = text.trim() === "1" } }
    function abrir(app) { hypr("AUNORI.atajos.abrir(" + JSON.stringify(app) + ")") }
    function lanzar(orden) { hypr("AUNORI.atajos.lanzar(" + JSON.stringify(orden) + ")") }   // tal cual: juegos, URIs
    function nueva(app) { hypr("AUNORI.atajos.nueva(" + JSON.stringify(app) + ")") }         // siempre otra ventana
    // Las acciones van al motor; si fallan, su mensaje se muestra en un aviso breve
    function orden(args) { ordenes([args]) }
    // Mientras se arrastra un deslizador: aplica sin pasar por el registro (07 §5); el valor final va con orden()
    function ordenArrastre(args) { deslizando(); arrastre.pedir(["env", "QT_QPA_PLATFORMTHEME=kde", "aunori"].concat(args).concat(["--arrastre", "--origen", "shell"])) }
    UltimaOrden { id: arrastre }
    // Varias órdenes seguidas: cada una solo si la anterior salió bien. Si una falla, su mensaje llega como aviso. Con «decir», también el mensaje cuando sale bien, con su Deshacer (05 §5: los avisos propios de Aunori siempre llevan una acción).
    function ordenes(lista, decir) {
        const q = x => "'" + String(x).replace(/'/g, "'\\''") + "'"
        const cmd = "export QT_QPA_PLATFORMTHEME=kde; " + lista.map(a => 'aunori ' + a.map(q).join(" ") + ' --origen shell 2>&1 || exit 1').join(" && ")
        cOrden.createObject(e, { command: ["sh", "-c", cmd], decir: decir === true, lista: lista })
    }
    // Una orden con respuesta: luego(ok, mensaje) al terminar. Para formularios que solo se limpian y cierran si la orden salió bien
    function ordenLuego(args, luego) { cLuego.createObject(e, { command: ["env", "QT_QPA_PLATFORMTHEME=kde", "aunori"].concat(args).concat(["--json", "--origen", "shell"]), luego: luego }) }
    Component {
        id: cLuego
        Process {
            id: pl
            property var luego: null
            property bool _fp: false; property bool _fs: false; property int _cod: 0
            function _fin() {
                if (!_fp || !_fs) return
                let r = { ok: _cod === 0, mensaje: "" }
                try { r = JSON.parse(sl.text.trim().split("\n").pop()) } catch (x) {}
                const f = pl.luego
                if (r.ok) Avisos.propio(r.mensaje || Idioma.t("Hecho."), Idioma.t("Deshacer"), () => e.orden(["accion", "deshacer"]))
                if (f) f(!!r.ok, r.mensaje || (r.ok ? "" : Idioma.t("No se pudo.")))
                pl.destroy()
            }
            running: true
            stdout: StdioCollector { id: sl; onStreamFinished: { pl._fs = true; pl._fin() } }
            onExited: code => { pl._cod = code; pl._fp = true; pl._fin() }
        }
    }
    Component {
        id: cOrden
        Process {
            id: pr
            property bool decir: false; property var lista: []
            property bool _fp: false; property bool _fs: false; property int _cod: 0
            function _fin() {
                if (!_fp || !_fs) return
                const m = salida.text.trim().split("\n").pop() || "", l = pr.lista, d = pr.decir
                if (_cod !== 0) Avisos.propio(m || Idioma.t("No se pudo."), _cod === 3 ? "" : Idioma.t("Reintentar"), () => e.ordenes(l, d), Idioma.t("No se pudo"))
                else if (d) Avisos.propio(m, Idioma.t("Deshacer"), () => e.orden(["accion", "deshacer"]))
                pr.destroy()
            }
            running: true
            stdout: StdioCollector { id: salida; onStreamFinished: { pr._fs = true; pr._fin() } }
            onExited: code => { pr._cod = code; pr._fp = true; pr._fin() }
        }
    }
}
