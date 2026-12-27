// SPDX-License-Identifier: GPL-3.0-or-later
// Aunori es el servidor de avisos del sistema (05 §5): no hay mako ni dunst.
//   banners    los que se ven arriba a la derecha (máximo 3; los demás esperan en «cola»)
//   lista      el centro de avisos: los que tienen botones o no son efímeros, los más nuevos arriba
//   noLeidos   llegados desde la última vez que se abrió el centro (el número de la campana)
// No molestar sale de ajustes.json (lo escribe el motor: aunori avisos no-molestar); los críticos
// pasan siempre. Los avisos propios de Aunori llevan su acción (Deshacer, Reintentar…).
// Una app que insiste no satura la pantalla ni la memoria:
//   repetidos  el mismo aviso (app, título y texto) es una sola tarjeta con «×N»; banner y sonido
//              hasta la 10.ª vez (también los críticos), después solo crece el contador
//   ráfaga     más de 10 avisos de una app en un minuto: el resto va al centro, sin banner ni sonido
//              (los críticos distintos pasan siempre)
//   cola       10 banners esperando como máximo; los que sobran quedan solo en el centro
//   sonido     uno por segundo como máximo
//   memoria    el aviso que sale de todas partes (banner ido, fuera de los 200 del centro) se suelta
pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Services.Notifications

Singleton {
    id: a

    property var banners: []
    property var cola: []
    property var lista: []
    // los del centro llegados después de la última vez que se abrió; calculado de la lista, así un aviso
    // borrado o retirado por su app antes de verlo deja de contar
    property int _vistoHasta: 0
    readonly property int noLeidos: lista.filter(x => x.id > _vistoHasta && !x.antes).length
    property var tocado: null                // el banner que tiene el puntero encima: detiene el reloj de todos
    readonly property bool pausa: tocado !== null
    readonly property int retenidos: servidor.trackedNotifications.values.length   // avisos de apps en memoria
    property int _sig: 1

    readonly property var _nm: (Estado.ajustes || {}).avisos || ({})
    on_NmChanged: _ahora = new Date()
    property date _ahora: new Date()
    Timer { interval: 30000; running: a._nm.no_molestar === true && !!a._nm.hasta; repeat: true; onTriggered: a._ahora = new Date() }
    readonly property bool noMolestar: _nm.no_molestar === true && (!_nm.hasta || new Date(_nm.hasta) > _ahora)
    // Sonidos de Aunori (03 §10): callan con No molestar y si se apagan en Apariencia
    readonly property bool _sonidos: ((Estado.ajustes || {}).apariencia || {}).sonidos !== false
    readonly property string _dirSonidos: (Quickshell.env("XDG_DATA_HOME") || Quickshell.env("HOME") + "/.local/share") + "/sounds/aunori/stereo/"
    function sonar(nombre) {
        if (!_sonidos || noMolestar || Quickshell.env("AUNORI_SIN_SISTEMA") === "1") return
        const wav = _dirSonidos + nombre + ".wav"
        const oga = "/usr/share/sounds/freedesktop/stereo/" + nombre + ".oga"
        const def = _dirSonidos + "message-new-instant.wav"
        Quickshell.execDetached(["sh", "-c", 'command -v pw-play >/dev/null || exit 0; f="$1"; [ -f "$f" ] || f="$2"; [ -f "$f" ] || f="$3"; [ -f "$f" ] && exec pw-play --volume 0.6 "$f"', "_", wav, oga, def])
    }
    readonly property string noMolestarHasta: noMolestar && _nm.hasta ? Tema.horaDe(_nm.hasta.slice(11, 16)) : ""

    NotificationServer {
        id: servidor
        keepOnReload: true
        actionsSupported: true
        bodySupported: true
        bodyMarkupSupported: false
        imageSupported: true
        persistenceSupported: true
        onNotification: n => {
            n.tracked = true
            const h = n.hints || {}      // los recordatorios de Aunori traen su elemento (su color y su entorno)
            a._llega({
                tipo: h["x-aunori-tipo"] || "", elemento: h["x-aunori-elemento"] || "",
                id: a._sig++, n: n, app: n.appName || Idioma.t("Aviso"), icono: n.appIcon || n.image || "",
                titulo: n.summary, texto: n.body, urgencia: n.urgency === NotificationUrgency.Critical ? 2 : (n.urgency === NotificationUrgency.Low ? 0 : 1),
                acciones: (n.actions || []).map(x => ({ texto: x.text || (x.identifier === "default" ? Idioma.t("Abrir") : x.identifier || Idioma.t("Abrir")), hacer: () => x.invoke() })),   // sin texto: «Abrir»
                efimero: n.transient === true || n.expireTimeout > 0 && n.expireTimeout < 3000, hora: new Date(),
                antes: n.lastGeneration === true      // venía de antes de recargar el shell: solo al centro
            })
            n.closed.connect(() => a._quitarDe(n))
        }
    }

    // Un aviso propio de Aunori, siempre con una acción si la hay (Deshacer, Abrir…)
    function propio(texto, boton, hacer, titulo, dibujo) {
        _llega({ id: _sig++, n: null, app: "Aunori", icono: "", dibujo: dibujo || "", titulo: titulo || "Aunori", texto: texto, urgencia: 1,
                 acciones: boton ? [{ texto: boton, hacer: hacer }] : [], efimero: !boton, hora: new Date() })
    }

    // Una pregunta de Aunori: se queda hasta que se contesta (también con No molestar) o hasta retirarla con borrar()
    function pregunta(titulo, texto, acciones, dibujo) {
        const x = { id: _sig++, n: null, app: "Aunori", icono: "", dibujo: dibujo || "", titulo: titulo, texto: texto, urgencia: 2, acciones: acciones, efimero: false, hora: new Date() }
        _llega(x)
        return x
    }

    readonly property var silenciadas: ((Estado.ajustes.apps || {}).silenciadas) || []
    readonly property int maxRepetidos: 10
    readonly property int maxRafaga: 10       // avisos de una app por minuto con banner
    readonly property int maxCola: 10
    readonly property int maxLista: 200
    property var _llegadas: ({})              // app → horas (ms) de sus últimos avisos, para ver ráfagas
    property real _ultimoSonido: 0
    function _rafaga(app) {
        const ahora = Date.now()
        const l = (_llegadas[app] || []).filter(t => ahora - t < 60000)
        const en = l.length >= maxRafaga
        l.push(ahora)
        _llegadas[app] = l.slice(-maxRafaga)
        return en
    }
    function _llega(x) {
        x.clave = x.app + "\n" + (x.titulo || "") + "\n" + (x.texto || "")
        // repetido: toma el lugar del anterior (arriba en el centro; hasta la 10.ª vez, también en su banner o en la cola)
        const previo = lista.find(b => b.clave === x.clave) || banners.find(b => b.clave === x.clave) || cola.find(b => b.clave === x.clave)
        x.veces = previo ? (previo.veces || 1) + 1 : 1
        const aVista = x.veces <= maxRepetidos
        const iBanner = previo && aVista ? banners.indexOf(previo) : -1
        const iCola = previo && aVista ? cola.indexOf(previo) : -1
        if (!x.efimero || x.acciones.length || (previo && lista.indexOf(previo) >= 0)) {
            const nueva = [x].concat(lista.filter(b => b !== previo))
            lista = nueva.slice(0, maxLista)
            nueva.slice(maxLista).forEach(y => _soltar(y))   // fuera de los 200 del centro
        }
        if (iBanner >= 0) { const nb = banners.slice(); nb[iBanner] = x; banners = nb }
        if (iCola >= 0) { const nc = cola.slice(); nc[iCola] = x; cola = nc }
        if (previo && previo.n !== x.n) _soltar(previo)      // el viejo, si ya no se ve en ninguna parte
        if (!_banner(x, iBanner >= 0 || iCola >= 0)) _soltar(x)   // sin banner ni centro, no queda en memoria
    }
    // ¿Va al banner? (ya visto: «×N» en el suyo; si no, uno nuevo o a la cola)
    function _banner(x, yaVisto) {
        if (x.antes) return false                            // venía de antes de recargar: solo al centro
        const rafaga = _rafaga(x.app)
        if (noMolestar && x.urgencia < 2) return false       // al centro, sin banner
        if (silenciadas.indexOf(x.app) >= 0 && x.urgencia < 2) return false   // app silenciada en Ajustes › Notificaciones
        if (x.veces > maxRepetidos) return false             // ya avisó 10 veces (aunque sea crítico): solo el contador
        if (rafaga && x.urgencia < 2) return yaVisto         // ráfaga de una app: al centro (los críticos pasan)
        const ahora = Date.now()
        if (x.app !== "Aunori" && x.urgencia > 0 && ahora - _ultimoSonido >= 1000) {     // los de baja urgencia, callados
            _ultimoSonido = ahora
            sonar(x.urgencia === 2 ? "dialog-error" : "message-new-instant")
        }
        if (yaVisto) return true
        if (banners.length < 3) { banners = banners.concat([x]); return true }
        const nc = cola.concat([x])
        cola = nc.slice(-maxCola)
        nc.slice(0, nc.length - cola.length).forEach(y => _soltar(y))   // los más viejos de la cola: solo en el centro
        return true
    }
    // Suelta el aviso de la app si ya no está en ninguna parte (así no queda en memoria sin verse). Por su id: el
    // banner entrega una copia, y buscando el objeto mismo no se hallaba en el centro y se cerraba con todo y botones
    function _soltar(y) {
        if (!y.n || lista.concat(banners, cola).some(b => b.id === y.id)) return
        y.n.expire()
    }
    // Un banner puede volver a dibujarse (cambió la pantalla, llegó repetido): el que ya había entrado no vuelve a deslizarse
    property var _entraron: ({})
    function entro(x) { const ya = _entraron[x.clave] === true; _entraron[x.clave] = true; return ya }
    function _sacarBanner(x) {
        delete _entraron[x.clave]
        banners = banners.filter(b => b.id !== x.id)
        if (cola.length && banners.length < 3) { banners = banners.concat([cola[0]]); cola = cola.slice(1) }
    }
    function descartar(x) {                                  // del banner (sigue en el centro)
        _sacarBanner(x)
        _soltar(x)                                           // efímero sin centro: se suelta
    }
    function borrar(x) {                                     // del centro: se va del todo
        _sacarBanner(x)
        cola = cola.filter(b => b.id !== x.id)
        lista = lista.filter(b => b.id !== x.id)
        if (x.n) x.n.dismiss()
    }
    function _quitarDe(n) {                                  // la app lo cerró: fuera de todas partes
        const x = lista.find(b => b.n === n) || banners.find(b => b.n === n) || cola.find(b => b.n === n)
        if (!x) return
        lista = lista.filter(b => b.id !== x.id)
        cola = cola.filter(b => b.id !== x.id)
        _sacarBanner(x)
    }
    function actuar(x, i) {
        const ac = x.acciones[i]
        if (ac && ac.hacer) ac.hacer()
        borrar(x)
    }
    property var _borrados: []
    function borrarTodo() {
        if (!lista.length && !banners.length && !cola.length) return
        _borrados = lista.map(x => Object.assign({}, x, { n: null }))
        const vistos = []
        lista.concat(banners, cola).forEach(x => { if (x.n && vistos.indexOf(x.n) < 0) { vistos.push(x.n); x.n.dismiss() } })
        lista = []; banners = []; cola = []; _entraron = ({})
        propio(Idioma.t("Avisos borrados."), Idioma.t("Deshacer"), () => { a.lista = a._borrados.concat(a.lista); a._borrados = [] })
        visto()
    }
    function visto() { _vistoHasta = _sig - 1 }   // el último id dado (los ids se dan con _sig++)
}
