// SPDX-License-Identifier: GPL-3.0-or-later
// Lo que comparten las piezas del Modo lite (03 §6.6): la barra de cada pantalla, de la que cuelga lo que se abre
// (Colgadas.qml), y el fondo de cada una ya chico y borroso, para el vidrio (VidrioLite.qml).
pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Hyprland

Singleton {
    id: l
    property var barras: ({})       // nombre de la pantalla → la ventana de su barra
    property var borrosos: ({})     // nombre de la pantalla → la dirección de su fondo borroso
    function _con(mapa, nombre, x) { const m = Object.assign({}, mapa); if (x) m[nombre] = x; else delete m[nombre]; return m }
    function ponerBarra(nombre, v) { barras = _con(barras, nombre, v) }
    function ponerBorroso(nombre, url) { borrosos = _con(borrosos, nombre, url) }

    // ¿lo que se abre en esta pantalla cuelga de su barra? Con algo a pantalla completa, no: Hyprland esconde la barra y
    // lo que cuelga de ella, y entonces sale en su capa de siempre
    function cuelga(nombre) {
        if (!Tema.modoLite || !barras[nombre]) return false
        const m = Hyprland.monitors.values.find(x => x.name === nombre), e = m ? m.activeWorkspace : null
        return !(e && e.hasFullscreen)
    }

    // una ventana dentro de su pantalla, de 0 a 1: dónde empieza y cuánto ocupa. Una ventana suelta (Ajustes) puede estar en
    // cualquier parte: se le da el fondo entero
    function zona(w) {
        const s = w ? w.screen : null
        if (!s || !(w.enPantalla || w.anchors)) return Qt.vector4d(0, 0, 1, 1)
        const o = origen(w, s)
        return Qt.vector4d(o.x / s.width, o.y / s.height, w.width / s.width, w.height / s.height)
    }
    // dónde empieza una ventana en su pantalla: las colgadas lo saben; el de una capa sale de sus anclas y márgenes
    function origen(w, s) {
        if (w.enPantalla) return w.enPantalla
        const a = w.anchors || {}, g = w.margins || {}
        return Qt.point(a.left ? (g.left || 0) : a.right ? s.width - w.width - (g.right || 0) : (s.width - w.width) / 2,
                        a.top ? (g.top || 0) : a.bottom ? s.height - w.height - (g.bottom || 0) : (s.height - w.height) / 2)
    }
}
