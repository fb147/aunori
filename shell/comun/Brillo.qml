// SPDX-License-Identifier: GPL-3.0-or-later
// El brillo de cada pantalla (05 §4). El de la laptop lo da el núcleo y avisa si algo lo mueve; el de un monitor va por
// su cable (DDC/CI): el motor encuentra su canal (motor/aunori/brillo.py) y se lee al conectarlo y al abrir donde se ve,
// porque también se cambia con sus botones. Al arrastrar y con las teclas se aplica directo, de uno en uno y siempre el
// último pedido; el valor final de un deslizador va además por el motor, que lo anota y lo puede deshacer.
pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io

Singleton {
    id: b
    // ── la de la laptop ──
    property string aparato: ""             // el que elige brightnessctl («nvidia_0»)
    property int tope: 0
    property int valor: 0                   // 1–100
    Process {
        running: true
        command: ["brightnessctl", "-m", "-c", "backlight"]    // «nvidia_0,backlight,50,50%,100»; sin «-c» podría ser un LED
        stdout: StdioCollector { onStreamFinished: {
            const d = text.trim().split("\n")[0].split(",")
            if (d.length < 5) return
            b.tope = parseInt(d[4]) || 0; b.valor = parseInt(d[3]) || 0; b.aparato = d[0]
        } }
    }
    FileView {
        path: b.aparato && b.tope > 0 ? "/sys/class/backlight/" + b.aparato + "/brightness" : ""
        watchChanges: true; printErrors: false
        onFileChanged: reload()
        onLoaded: { const n = parseInt(text()); if (!isNaN(n)) b.valor = Math.round(n * 100 / b.tope) }
    }
    // ── los monitores que contestan: salida → { canal, tope, valor } ──
    property var monitores: ({})
    property var tercos: []                 // salidas que contestan y no obedecen: se dice, no se ofrece
    readonly property var _salidas: Quickshell.screens.map(s => s.name)
    readonly property bool _hayMonitor: _salidas.some(s => !Monitores.interna(s))
    property real _leido: 0                 // cuándo contestaron
    function releer(probar) { if (_hayMonitor && !lee.running) { lee.command = ["aunori", "pantalla", "brillos"].concat(probar ? ["probar"] : [], ["--json"]); lee.running = true } }
    // al abrir donde se ve, por si lo movieron con sus botones. Preguntarlo cuesta más que dibujar el panel: vale lo de hace un minuto
    function alAbrir() { if (Date.now() - _leido > 60000) releer() }
    on_SalidasChanged: conecta.restart()
    Timer { id: conecta; interval: 2000; running: true; onTriggered: b.releer() }       // recién conectado aún no contesta
    Process {
        id: lee
        stdout: StdioCollector { onStreamFinished: {
            let d; try { d = JSON.parse(text).datos } catch (e) { return }
            const m = {}
            b._leido = Date.now()
            b.tercos = (d.tercos || []).map(x => x.pantalla)
            d.brillos.forEach(x => { if (x.canal !== null) m[x.pantalla] = { canal: x.canal, tope: x.tope, valor: x.valor } })
            b.monitores = m
        } }
    }
    function _apuntar(salida, v) { const m = monitores[salida]; if (m && m.valor !== v) monitores = Object.assign({}, monitores, { [salida]: Object.assign({}, m, { valor: v }) }) }
    function dijo(salida, v) { if (salida) _apuntar(salida, v) }         // lo cambió el motor

    // ── por pantalla ──
    function _luz(salida) { return aparato !== "" && tope > 0 && (Monitores.interna(salida) || !_salidas.some(s => Monitores.interna(s))) }
    function puede(salida) { return !!monitores[salida] || _luz(salida) }
    // la que se cambia estando en «salida»: ella misma o, si no se deja, la de la laptop («» si ninguna)
    function cual(salida) { return puede(salida) ? salida : _salidas.find(s => _luz(s)) || "" }
    function hay(salida) { return cual(salida) !== "" }
    function de(salida) { const m = monitores[salida]; return m ? m.valor : valor }
    readonly property var lista: _salidas.filter(s => puede(s))

    function poner(v, salida) {
        v = Math.max(1, Math.min(100, Math.round(v)))                    // nunca 0: parecería apagada
        const m = monitores[salida]
        if (!m) { mandaLuz.pedir(["brightnessctl", "-q", "-d", aparato, "set", v + "%"]); return }
        _apuntar(salida, v)
        const o = ordenes.objectAt(Object.keys(monitores).indexOf(salida))
        if (o) o.pedir(["ddcutil", "--noverify", "--skip-ddc-checks", "--bus", String(m.canal), "setvcp", "10", String(Math.max(1, Math.round(v * m.tope / 100)))])
    }
    UltimaOrden { id: mandaLuz }
    Instantiator { id: ordenes; model: Object.keys(b.monitores).length; UltimaOrden {} }     // cada monitor, su fila
    // las teclas: la pantalla que se usa, desde el último pedido y no desde lo que se alcanzó a leer
    property int _meta: -1
    property string _metaDe: ""
    Timer { id: seguidas; interval: Tema.espera("asentar"); onTriggered: b._meta = -1 }
    function paso(n) {
        const s = cual(Estado.pantallaFoco)
        if (!s) { Estado.pildora(Idioma.t("El brillo de esta pantalla se cambia con sus botones")); return }
        _meta = Math.max(1, Math.min(100, (_meta >= 0 && _metaDe === s ? _meta : de(s)) + n)); _metaDe = s; seguidas.restart()
        poner(_meta, s); Estado.indicar("brillo", _meta)
    }
}
