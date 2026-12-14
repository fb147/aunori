// SPDX-License-Identifier: GPL-3.0-or-later
// Aunori es el servidor de avisos del sistema (05 §5): no hay mako ni dunst.
//   banners    los que se ven arriba a la derecha (máximo 3; los demás esperan en «cola»)
//   lista      el centro de avisos: los que tienen botones o no son efímeros, los más nuevos arriba
//   noLeidos   llegados desde la última vez que se abrió el centro (el número de la campana)
// No molestar sale de ajustes.json (lo escribe el motor: aunori avisos no-molestar); los críticos
// pasan siempre. Los avisos propios de Aunori llevan su acción (Deshacer, Reintentar…).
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
    property bool pausa: false               // el puntero sobre un banner detiene el reloj de todos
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
        if (!_sonidos || noMolestar) return
        const wav = _dirSonidos + nombre + ".wav"
        const oga = "/usr/share/sounds/freedesktop/stereo/" + nombre + ".oga"
        const def = _dirSonidos + "message-new-instant.wav"
        Quickshell.execDetached(["sh", "-c", 'command -v pw-play >/dev/null || exit 0; f="$1"; [ -f "$f" ] || f="$2"; [ -f "$f" ] || f="$3"; [ -f "$f" ] && exec pw-play --volume 0.6 "$f"', "_", wav, oga, def])
    }
    readonly property string noMolestarHasta: noMolestar && _nm.hasta ? _nm.hasta.slice(11, 16) : ""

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
    function propio(texto, boton, hacer, titulo) {
        _llega({ id: _sig++, n: null, app: "Aunori", icono: "", titulo: titulo || "Aunori", texto: texto, urgencia: 1,
                 acciones: boton ? [{ texto: boton, hacer: hacer }] : [], efimero: !boton, hora: new Date() })
    }

    readonly property var silenciadas: ((Estado.ajustes.apps || {}).silenciadas) || []
    function _llega(x) {
        if (!x.efimero || x.acciones.length) lista = [x].concat(lista).slice(0, 200)
        if (x.antes) return
        if (noMolestar && x.urgencia < 2) return            // al centro, sin banner
        if (silenciadas.indexOf(x.app) >= 0 && x.urgencia < 2) return   // app silenciada en Ajustes › Notificaciones
        if (x.app !== "Aunori") sonar(x.urgencia === 2 ? "dialog-error" : "message-new-instant")
        if (banners.length < 3) banners = banners.concat([x])
        else cola = cola.concat([x])
    }
    function descartar(x) {                                  // del banner (sigue en el centro)
        banners = banners.filter(b => b.id !== x.id)
        if (cola.length && banners.length < 3) { banners = banners.concat([cola[0]]); cola = cola.slice(1) }
    }
    function borrar(x) {                                     // del centro: se va del todo
        descartar(x)
        cola = cola.filter(b => b.id !== x.id)
        lista = lista.filter(b => b.id !== x.id)
        if (x.n) x.n.dismiss()
    }
    function _quitarDe(n) {
        const x = lista.find(b => b.n === n) || banners.find(b => b.n === n) || cola.find(b => b.n === n)
        if (!x) return
        lista = lista.filter(b => b.id !== x.id)
        cola = cola.filter(b => b.id !== x.id)
        descartar(x)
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
        lista = []; banners = []; cola = []
        propio(Idioma.t("Avisos borrados."), Idioma.t("Deshacer"), () => { a.lista = a._borrados.concat(a.lista); a._borrados = [] })
        visto()
    }
    function visto() { _vistoHasta = _sig - 1 }   // el último id dado (los ids se dan con _sig++)
}
