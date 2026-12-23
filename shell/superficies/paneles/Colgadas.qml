// SPDX-License-Identifier: GPL-3.0-or-later
// Lo que se abre en una pantalla en Modo lite (03 §6.6): paneles, Todas las apps, el menú de clic derecho, el indicador y
// los avisos, en una sola ventana del tamaño justo que cuelga de la barra, en lugar de una capa cada uno. Hyprland repinta
// la pantalla entera cada vez que una capa sale, se va o cambia de tamaño; de una colgada, solo su caja. Al quitarla sí la
// repinta entera: por eso, cerrada se queda puesta, de 1 × 1 y vacía, hasta que la pantalla se repinta por otra cosa. Y es
// una sola porque cada ventana, aun vacía, ocupa memoria.
import QtQuick
import Quickshell
import Quickshell.Hyprland
import qs.comun
import qs.superficies.avisos
import qs.superficies.buscador
import qs.superficies.indicador
import "../menu"

PopupWindow {
    id: v
    required property var modelData
    readonly property bool turno: Lite.cuelga(modelData.name)
    readonly property var cosas: [panel, apps, menu, indicador, avisos]
    readonly property bool viva: cosas.some(c => c.vivo)
    property bool puesta: false
    onVivaChanged: if (viva) puesta = true
    onVisibleChanged: if (!visible) { _pintada = false; _pintado = ""; tapada = false; if (puesta) { puesta = false; if (viva) Qt.callLater(() => { v.puesta = v.viva }) } }   // la quitó Hyprland
    Connections {   // esto ya repinta toda la pantalla: quitarla ahora no cuesta
        target: Hyprland; enabled: v.puesta && !v.viva
        function onRawEvent(ev) { if (["workspace", "openwindow", "closewindow", "fullscreen"].indexOf(ev.name) >= 0) v.puesta = false }
    }

    // ── La caja: lo que ocupa lo abierto, con el aire de su sombra ──
    readonly property rect quiere: {
        let x0 = modelData.width, y0 = modelData.height, x1 = 0, y1 = 0
        for (const c of cosas) {
            if (!c.vivo) continue
            const aire = c.aire === undefined ? 24 : c.aire, alto = c === panel ? Math.max(_alto, c.height) : c.height
            const y = c === panel && c.deApp ? c.py + c.height - alto : c.py      // el del muelle crece hacia arriba
            x0 = Math.min(x0, Math.floor(c.px - aire)); y0 = Math.min(y0, Math.floor(y - aire))
            x1 = Math.max(x1, Math.ceil(c.px + c.width + aire)); y1 = Math.max(y1, Math.ceil(y + alto + aire))
        }
        x0 = Math.max(0, x0); y0 = Math.max(0, y0)
        return x1 > x0 ? Qt.rect(x0, y0, Math.min(modelData.width, x1) - x0, Math.min(modelData.height, y1) - y0) : Qt.rect(0, 0, 1, 1)
    }
    // un panel crece con su contenido y no se encoge hasta cerrarse; al abrirse otra vez nace ya de su alto: cambiar de
    // tamaño a media entrada cuesta más que lo que ahorra
    property var _altos: ({})
    property real _alto: 0
    Connections { target: panel
        function onVivoChanged() { v._alto = v._altos[panel.mostrado] || 0 }
        function onMostradoChanged() { v._alto = v._altos[panel.mostrado] || 0 }
        function onHeightChanged() { if (panel.abierto) { v._altos[panel.mostrado] = panel.height; v._alto = Math.max(v._alto, panel.height) } }
    }
    // Hyprland la cambia de sitio en el acto, todavía con el dibujo anterior: con algo a la vista, se vería saltar. Por eso
    // solo se mueve en blanco: al pasar de un panel a otro, o al abrir algo con un aviso ya puesto, antes sale un cuadro
    // vacío. Si algo se va y lo demás se queda, no se mueve
    readonly property point enPantalla: Qt.point(caja.x, caja.y)
    property rect caja: Qt.rect(0, 0, 1, 1)
    property bool tapada: false
    readonly property string este: apps.vivo ? "apps" : panel.vivo ? panel.mostrado + (panel.deGrupo ? panel.grupo.x : "") : ""
    property bool _pintada: false               // lo que llevaba el último cuadro: ¿algo?, ¿y cuál panel?
    property string _pintado: ""
    onEsteChanged: if (este && _pintado && este !== _pintado) tapada = true
    onQuiereChanged: {
        const q = quiere, c = caja
        if (tapada) return                      // en cuanto pase el cuadro vacío, con lo último que se quiera
        if (q.width <= 1) caja = Qt.rect(c.x, c.y, 1, 1)
        else if (!_pintada) caja = q
        else if (q.x < c.x || q.y < c.y) tapada = true
        else caja = Qt.rect(c.x, c.y, q.x + q.width - c.x, q.y + q.height - c.y)
    }
    function destapar() {
        const otro = este && este !== _pintado
        caja = viva ? quiere : Qt.rect(caja.x, caja.y, 1, 1); tapada = false
        if (otro) (apps.vivo ? apps : panel).reentrar()
    }
    contentItem.opacity: tapada ? 0 : 1
    Connections { target: nada.Window.window
        function onAfterAnimating() { v._pintada = v.viva && !v.tapada; if (!v.tapada) v._pintado = v.este }
        function onFrameSwapped() { if (v.tapada && !v._pintada) v.destapar() }
    }
    Timer { running: v.tapada; interval: 60; onTriggered: v.destapar() }      // por si no llega a dibujarse

    // dos cosas lejos una de otra (un aviso con Todas las apps) hacen una caja grande: ahí, de golpe
    readonly property bool junta: {
        const m = Math.max(...cosas.filter(c => c.vivo).map(c => (c.width + 48) * (c.height + 48)), 1)
        return caja.width * caja.height <= m * 1.3
    }

    readonly property var barra: Lite.barras[modelData.name] || null
    anchor.window: barra
    anchor.rect: Qt.rect(caja.x, caja.y, 1, 1)
    anchor.edges: Edges.Top | Edges.Left
    anchor.gravity: Edges.Bottom | Edges.Right
    anchor.adjustment: PopupAdjustment.None
    implicitWidth: caja.width
    implicitHeight: caja.height
    visible: puesta && !!barra
    color: "transparent"

    // ── El puntero y el teclado: el puntero, solo lo abierto; el clic fuera, que así no llega, lo dice Hyprland ──
    mask: Region {
        Region { item: panel.abierto ? panel : null }
        Region { item: apps.abierto ? apps : null }
        Region { item: menu.abierto ? menu : null }
        Region { item: avisos.abierto ? avisos.pila : null }
    }
    readonly property var arriba: menu.abierto ? menu : apps.abierto ? apps : panel.abierto && !Estado.porHover ? panel : null
    onArribaChanged: { if (arriba) arriba.tomarFoco(); else nada.forceActiveFocus(); _tomar() }
    function _tomar() { toma.active = !!arriba }
    HyprlandFocusGrab { id: toma; windows: [v]; onCleared: { if (v.arriba) v.arriba.cerrar(); Qt.callLater(v._tomar) } }
    Item { id: nada }                                          // cerrado, ningún campo se queda con el foco (ni con su cursor)

    CuerpoPanel { id: panel; pantalla: v.modelData; turno: v.turno && !apps.vivo; origen: v.enPantalla; enPasos: v.junta }
    CuerpoBuscador { id: apps; pantalla: v.modelData; turno: v.turno && !panel.vivo; origen: v.enPantalla; enPasos: v.junta }
    MouseArea { anchors.fill: parent; enabled: menu.abierto; hoverEnabled: true; acceptedButtons: Qt.LeftButton | Qt.RightButton
                onClicked: menu.cerrar() }                     // con el menú abierto, un clic en lo de abajo solo lo cierra
    CuerpoMenu { id: menu; pantalla: v.modelData; turno: v.turno; origen: v.enPantalla; enPasos: v.junta }
    CuerpoIndicador { id: indicador; readonly property real aire: 0; pantalla: v.modelData; turno: v.turno; origen: v.enPantalla; enPasos: v.junta }
    CuerpoBanners { id: avisos; readonly property real aire: 0; pantalla: v.modelData; turno: v.turno; origen: v.enPantalla; enPasos: v.junta }
}
