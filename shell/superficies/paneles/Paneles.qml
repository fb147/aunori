// SPDX-License-Identifier: GPL-3.0-or-later
// Paneles que nacen de la barra (05 §4, §5, §9): Centro de control, micrófono y centro de avisos desde la
// esquina derecha, calendario desde el centro. Uno a la vez, en la pantalla desde la que se pidió;
// clic fuera o Esc lo cierra. Crecen desde su origen (04 §5.1, familia «barra»).
import QtQuick
import Quickshell
import Quickshell.Wayland
import qs.comun
import qs.controles

PanelWindow {
    id: v
    required property var modelData
    screen: modelData
    readonly property string panel: Estado.panel && Estado.panel.pantalla === modelData.name ? Estado.panel.nombre : ""
    property string mostrado: ""
    onPanelChanged: if (panel) mostrado = panel
    readonly property bool abierto: panel !== ""
    visible: abierto || caja.visible
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.namespace: "aunori-paneles"
    // abierto con clic o teclado: el panel recibe el teclado (Esc o un clic fuera lo cierran); al pasar el
    // puntero, no se lo quita a la ventana de abajo
    WlrLayershell.keyboardFocus: abierto ? (Estado.porHover ? WlrKeyboardFocus.OnDemand : WlrKeyboardFocus.Exclusive) : WlrKeyboardFocus.None
    exclusionMode: ExclusionMode.Ignore
    anchors { top: true; bottom: true; left: true; right: true }
    color: "transparent"
    // abierto al pasar el puntero: solo el panel recibe el puntero, para que la barra de debajo siga
    // sabiendo que está encima (si no, se cerraba y se volvía a abrir en bucle)
    Region { id: soloPanel; item: caja }
    // al cerrarse (se desvanece) ya no toma el puntero: el primer clic llega a lo de abajo
    mask: !v.abierto ? sinPuntero : Estado.porHover ? soloPanel : null
    Region { id: sinPuntero }

    function cerrar() { Estado.panel = null }
    readonly property bool centro: mostrado === "calendario" || mostrado === "medios" || mostrado === "misiones"
    // lo de un grupo de la barra sale bajo él, y las ventanas de una app, sobre su ícono del muelle; se mueve si el puntero pasa a otro
    readonly property bool deApp: mostrado === "app"
    readonly property bool deGrupo: mostrado === "grupo" || deApp
    property var grupo: ({ posicion: -1, x: 0 })
    readonly property var _datos: Estado.panel && Estado.panel.pantalla === modelData.name && (Estado.panel.nombre === "grupo" || Estado.panel.nombre === "app") ? Estado.panel.datos : null
    on_DatosChanged: if (_datos) grupo = _datos
    readonly property int ancho: deGrupo ? (carga.item && carga.item.ideal ? carga.item.ideal + 40 : 240) : mostrado === "estado" ? 300 : mostrado === "calendario" ? 420 : mostrado === "atajos" ? 440 : mostrado === "portapapeles" ? 440 : mostrado === "misiones" ? 400 : (mostrado === "medios" ? 400 : 380)

    MouseArea { anchors.fill: parent; enabled: v.abierto; onClicked: v.cerrar() }

    Emergente {
        id: caja
        HoverHandler { onHoveredChanged: Estado.hoverPanel(hovered) }
        // un clic dentro lo deja abierto aunque el puntero se vaya (pasa a ser como abierto con clic)
        MouseArea { anchors.fill: parent; z: 1000; onPressed: m => { Estado.porHover = false; m.accepted = false } }
        abierto: v.abierto
        familia: v.deApp ? "muelle" : "barra"
        width: Math.min(v.width - 20, v.deGrupo ? v.ancho : Tema.ancho(v.ancho)); height: marco.height
        x: v.deGrupo ? Math.max(10, Math.min(v.width - width - 10, v.grupo.x - width / 2)) : v.centro ? (v.width - width) / 2 : v.width - width - 10
        y: v.deApp ? v.height - 84 - height : 54
        origenX: v.deGrupo ? v.grupo.x - x : v.centro ? width / 2 : width - 30
        Behavior on x { enabled: v.deGrupo && v.abierto && alcance._listoAlt; Mov { clave: "paneles"; curvaNombre: "entra" } }
        Behavior on width { enabled: v.deGrupo && v.abierto && alcance._listoAlt; Mov { clave: "paneles"; curvaNombre: "entra" } }
        FocusScope {
            id: alcance
            anchors.fill: parent
            focus: v.abierto
            Keys.onEscapePressed: ev => {
                const it = carga.item
                if (it && it.detalle !== undefined && it.detalle !== "") { it.detalle = ""; ev.accepted = true; return }
                if (it && it.capturandoId !== undefined && it.capturandoId !== "") { it.capturandoId = ""; ev.accepted = true; return }
                if (it && it.agregando !== undefined && it.agregando) { it.agregando = false; ev.accepted = true; return }
                v.cerrar()
            }
            // flechas que ningún control usó: recorren los controles (↑/← atrás, ↓/→ adelante)
            Keys.onPressed: ev => {
                const atras = ev.key === Qt.Key_Up || ev.key === Qt.Key_Left
                if (!atras && ev.key !== Qt.Key_Down && ev.key !== Qt.Key_Right) return
                const it = alcance.Window.activeFocusItem
                if (it && it.cursorPosition !== undefined) return
                const nx = (it && it !== alcance ? it : alcance).nextItemInFocusChain(!atras)
                if (nx) nx.forceActiveFocus(Qt.TabFocusReason)
                ev.accepted = true
            }
            property bool _listoAlt: false
            Timer { id: tListoAlt; interval: 60; onTriggered: alcance._listoAlt = true }
            Timer { id: primero; interval: 120
                    onTriggered: { const nx = alcance.nextItemInFocusChain(true); if (nx) nx.forceActiveFocus(Qt.TabFocusReason) } }
            Connections { target: v; function onAbiertoChanged() {
                if (v.abierto) { tListoAlt.restart(); if (Estado.abiertoConTeclado) primero.restart() }
                else { tListoAlt.stop(); alcance._listoAlt = false }
            } }
            Vidrio {
                id: marco
                width: parent.width
                height: Math.min(v.height - 54 - 90, carga.implicitHeight + 40)
                Behavior on height { enabled: v.abierto && alcance._listoAlt; Mov { clave: "paneles"; curvaNombre: "entra" } }
                elevado: true; flotante: true; radio: 26
                MouseArea { anchors.fill: parent; hoverEnabled: false }   // un clic dentro no cierra sin robar Halo
                Flickable {
                    anchors { fill: parent; margins: 20 }   // aire alrededor (03 §7)
                    opacity: caja.contenido                 // lo de dentro llega un instante después del vidrio (04 §5.1)
                    transform: Translate { y: 6 * (1 - caja.contenido) }
                    contentHeight: carga.implicitHeight
                    clip: true
                    boundsBehavior: Flickable.StopAtBounds
                    Loader {
                        id: carga
                        width: parent.width
                        active: v.visible
                        sourceComponent: v.mostrado === "avisos" ? cAvisos : v.mostrado === "centro" ? cCentro
                                       : v.mostrado === "calendario" ? cCalendario
                                       : v.mostrado === "medios" ? cMedios
                                       : v.mostrado === "atajos" ? cAtajos
                                       : v.mostrado === "portapapeles" ? cPortapapeles
                                       : v.mostrado === "juegos" ? cJuegos
                                       : v.mostrado === "misiones" ? cMisiones
                                       : v.mostrado === "microfono" ? cMicrofono : v.mostrado === "bluetooth" ? cBluetooth
                                       : v.mostrado === "app" ? cApp : v.mostrado === "grupo" ? cGrupo : v.mostrado === "estado" ? cEstado
                                       : v.mostrado === "rendimiento" ? cRendimiento : null
                    }
                }
            }
        }
    }
    Component { id: cAvisos; CentroAvisos { } }
    Component { id: cCentro; CentroControl { pantalla: v.modelData.name } }
    Component { id: cCalendario; Calendario { } }
    Component { id: cMedios; BannerMedios { } }
    Component { id: cAtajos; Atajos { } }
    Component { id: cPortapapeles; Portapapeles { } }
    Component { id: cJuegos; ModoJuegos { } }
    Component { id: cMisiones; MisionesJuego { } }
    Component { id: cRendimiento; Rendimiento { } }
    Component { id: cGrupo; BannerGrupo { ventana: v.modelData; posicion: v.grupo.posicion; vivo: v.abierto } }
    Component { id: cApp; BannerApp { app: v.deApp ? String(v.grupo.posicion) : ""; nombre: v.grupo.nombre || ""; vivo: v.abierto; cabe: v.width } }
    Component { id: cEstado; BannerEstado { } }
    Component { id: cBluetooth; Column { width: parent.width; spacing: 10
                                         Texto { text: "Bluetooth"; estilo: "titulo_panel"; color: Tema.textoFuerte }
                                         DispositivosBt { width: parent.width; activo: v.abierto } } }
    Component { id: cMicrofono; DetalleMicrofono { conTitulo: true; activo: v.abierto } }
}
