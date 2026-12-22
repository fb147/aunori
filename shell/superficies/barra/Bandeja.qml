// SPDX-License-Identifier: GPL-3.0-or-later
// Bandeja de apps (05 §2.3, StatusNotifierItem): clic activa, clic derecho abre su menú. Lo dibuja Aunori
// con su vidrio y su teclado: el del sistema (QsMenuAnchor) pide arrancar el shell con QtWidgets, y sin
// eso no abría nada.
import QtQuick
import Quickshell
import Quickshell.Services.SystemTray
import Quickshell.Widgets
import qs.comun
import qs.controles

Row {
    id: b
    property var ventana
    spacing: 2
    MenuVidrio { id: menu; lado: "abajo" }
    property Item _item: null          // el ícono que lo pidió, hasta que su app entregue las opciones
    property var _niveles: []          // el menú y los submenús por los que se entró: el último es el que se ve
    Component {
        id: nivel
        QsMenuOpener {
            readonly property var filas: children ? children.values : []
            onFilasChanged: b._llego(this)
        }
    }
    function pedir(item, entrada) {    // siempre de nuevo: hay apps que lo cambian al abrirlo
        _soltar(0)
        _item = item
        _entrar(entrada)
    }
    function _entrar(entrada) { const n = nivel.createObject(b, { menu: entrada }); _niveles = _niveles.concat([n]); _llego(n) }
    function _soltar(desde) { const viejos = _niveles.slice(desde); _niveles = _niveles.slice(0, desde); viejos.reverse().forEach(n => n.destroy()) }
    function _volver() { _soltar(_niveles.length - 1); mostrar() }
    function _llego(n) { if (n === _niveles[_niveles.length - 1] && n.filas.length && !menu.visible) mostrar() }
    function mostrar() {
        const n = _niveles[_niveles.length - 1]
        if (!n || !_item) return
        const ops = _niveles.length > 1 ? [{ texto: Idioma.t("Atrás"), icono: "atras", hacer: () => b._volver() }, "-"] : []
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
        model: SystemTray.items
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
