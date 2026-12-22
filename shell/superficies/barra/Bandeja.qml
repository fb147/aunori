// SPDX-License-Identifier: GPL-3.0-or-later
// Bandeja de apps (05 §2.3, StatusNotifierItem): clic activa, clic derecho abre su menú. Lo dibuja Aunori
// con su vidrio y su teclado: el del sistema (QsMenuAnchor) pide arrancar el shell con QtWidgets, y sin
// eso no abría nada. A la vista van «maximo»; las demás y las que se declaran inactivas, en el menú «Más»
// de la barra (Derecha), cada una con su nombre.
import QtQuick
import Quickshell
import Quickshell.Services.SystemTray
import Quickshell.Widgets
import qs.comun
import qs.controles

Row {
    id: b
    property var ventana
    property int maximo: 99
    readonly property var activas: SystemTray.items.values.filter(x => x && x.status !== Status.Passive)
    readonly property var vistas: activas.slice(0, maximo)
    readonly property int total: SystemTray.items.values.length
    readonly property var guardadas: activas.slice(maximo).concat(SystemTray.items.values.filter(x => x && x.status === Status.Passive))
    function ancho(maximo) { const n = Math.min(activas.length, maximo); return n > 0 ? 28 * n + spacing * (n - 1) : 0 }
    function nombreDe(x) { return x.title || x.tooltipTitle || x.id || Idioma.t("Una app") }
    spacing: 2
    visible: vistas.length > 0
    MenuVidrio { id: menu; lado: "abajo" }
    property Item _item: null          // el ícono que lo pidió, hasta que su app entregue las opciones
    property var _niveles: []          // el menú y los submenús por los que se entró: el último es el que se ve
    property var _antes: null          // si se entró desde el menú «Más», la app: «Atrás» vuelve a él
    property var _mas: () => []        // las opciones de ese menú, siempre las de ahora
    Component {
        id: nivel
        QsMenuOpener {
            readonly property var filas: children ? children.values : []
            onFilasChanged: b._llego(this)
        }
    }
    function pedir(item, entrada, app) {   // siempre de nuevo: hay apps que lo cambian al abrirlo
        _soltar(0)
        _item = item
        _antes = app || null
        _entrar(entrada)
    }
    // El menú «Más»: las apps guardadas y, después, lo que la barra le agregue («otras»)
    function abrirMas(item, otras) {
        _mas = () => {
            const ops = b.guardadas.map(x => ({ texto: b.nombreDe(x).slice(0, 60), imagen: x.icon, sub: x.hasMenu,
                                                hacer: () => { if (x.hasMenu) b.pedir(item, x.menu, x); else x.activate() } }))
            const mas = otras()
            return ops.concat(ops.length && mas.length ? ["-"] : [], mas)
        }
        _soltar(0)
        menu.abrir(item, _mas())
    }
    function _entrar(entrada) { const n = nivel.createObject(b, { menu: entrada }); _niveles = _niveles.concat([n]); _llego(n) }
    function _soltar(desde) { const viejos = _niveles.slice(desde); _niveles = _niveles.slice(0, desde); viejos.reverse().forEach(n => n.destroy()) }
    function _volver() {
        _soltar(_niveles.length - 1)
        if (_niveles.length) mostrar()
        else menu.abrir(_item, _mas())
    }
    function _llego(n) { if (n === _niveles[_niveles.length - 1] && n.filas.length && !menu.visible) mostrar() }
    function mostrar() {
        const n = _niveles[_niveles.length - 1]
        if (!n || !_item) return
        const ops = _niveles.length > 1 || _antes ? [{ texto: Idioma.t("Atrás"), icono: "atras", hacer: () => b._volver() }, "-"] : []
        const app = _antes                 // guardada en «Más» no hay dónde darle un clic: abrirla va aquí
        if (_niveles.length === 1 && app && !app.onlyMenu) ops.push({ texto: Idioma.t("Abrir {nombre}", { nombre: nombreDe(app) }), imagen: app.icon, hacer: () => app.activate() }, "-")
        for (const f of n.filas) {
            if (f.isSeparator) { if (ops.length && ops[ops.length - 1] !== "-") ops.push("-") }
            else if (f.text) ops.push({ texto: f.text.slice(0, 60), icono: f.checkState === Qt.Checked ? "hecho" : "", apagado: !f.enabled, sub: f.hasChildren,
                                        // si la app lo cambió mientras estaba abierto, ya no existe
                                        hacer: () => { if (n.filas.indexOf(f) < 0) return; if (f.hasChildren) b._entrar(f); else f.triggered() } })
        }
        if (ops[ops.length - 1] === "-") ops.pop()
        if (ops.length) menu.abrir(_item, ops)
    }
    Repeater {
        model: ScriptModel { values: b.vistas }
        Item {
            id: elem
            required property SystemTrayItem modelData
            width: 28; height: 28
            Toque { pulsado: zona.pressed; hundir: 0.94 }   // el toque de Aunori: se hunde y sube con un rebote medido (04 §1.8)
            Rectangle { anchors.fill: parent; radius: 14; color: Tema.alfa(Tema.tinte, zona.containsMouse ? 0.12 : 0)
                        Behavior on color { MovColor { clave: "hover" } } }
            IconoImagen { anchors.centerIn: parent; implicitSize: 18; source: elem.modelData.icon }
            MouseArea {
                id: zona
                anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                acceptedButtons: Qt.LeftButton | Qt.RightButton | Qt.MiddleButton
                onClicked: ev => {
                    if (ev.button === Qt.RightButton || elem.modelData.onlyMenu) { if (elem.modelData.hasMenu) b.pedir(elem, elem.modelData.menu) }
                    else if (ev.button === Qt.MiddleButton) elem.modelData.secondaryActivate()
                    else elem.modelData.activate()
                }
            }
        }
    }
}
