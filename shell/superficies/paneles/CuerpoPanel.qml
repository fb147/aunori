// SPDX-License-Identifier: GPL-3.0-or-later
// Un panel de la barra (05 §4, §5, §9): Centro de control, micrófono y centro de avisos nacen en la esquina
// derecha; el calendario, en el centro. Uno a la vez, en la pantalla desde la que se pidió; Esc lo cierra.
// Crecen desde su origen (04 §5.1, familia «barra»). La ventana la pone Paneles o, en Modo lite, Colgadas.
import QtQuick
import qs.comun
import qs.controles

Emergente {
    id: caja
    required property var pantalla           // la pantalla (ShellScreen)
    property bool turno: true                // ¿es esta ventana la que lo lleva ahora? (Paneles o Colgadas)
    property point origen: Qt.point(0, 0)    // dónde empieza en la pantalla la ventana que lo lleva
    readonly property string panel: turno && Estado.panel && Estado.panel.pantalla === pantalla.name ? Estado.panel.nombre : ""
    property string mostrado: ""
    onPanelChanged: if (panel) mostrado = panel
    readonly property bool vivo: abierto || visible
    function cerrar() { Estado.panel = null }
    function tomarFoco() { alcance.forceActiveFocus() }

    readonly property bool centro: mostrado === "calendario" || mostrado === "medios" || mostrado === "misiones"
    // lo de un grupo de la barra sale bajo él, y las ventanas de una app, sobre su ícono del muelle; se mueve si el puntero pasa a otro
    readonly property bool deApp: mostrado === "app"
    readonly property bool deGrupo: mostrado === "grupo" || deApp
    property var grupo: ({ posicion: -1, x: 0 })
    readonly property var _datos: (panel === "grupo" || panel === "app") ? Estado.panel.datos : null
    on_DatosChanged: if (_datos) grupo = _datos
    readonly property int ancho: deGrupo ? (carga.item && carga.item.ideal ? carga.item.ideal + 40 : 240)
                               : ({ estado: 300, calendario: 420, atajos: 440, portapapeles: 440, misiones: 400, medios: 400 })[mostrado] || 380

    HoverHandler { onHoveredChanged: Estado.hoverPanel(hovered) }
    // un clic dentro lo deja abierto aunque el puntero se vaya (pasa a ser como abierto con clic)
    MouseArea { anchors.fill: parent; z: 1000; onPressed: m => { Estado.porHover = false; m.accepted = false } }
    abierto: panel !== ""
    familia: deApp ? "muelle" : "barra"
    width: Math.min(pantalla.width - 20, deGrupo ? ancho : Tema.ancho(ancho)); height: marco.height
    // su sitio en la pantalla
    property real px: deGrupo ? Math.max(10, Math.min(pantalla.width - width - 10, grupo.x - width / 2)) : centro ? (pantalla.width - width) / 2 : pantalla.width - width - 10
    readonly property real py: deApp ? pantalla.height - 84 - height : 54
    x: px - origen.x; y: py - origen.y
    origenX: deGrupo ? grupo.x - px : centro ? width / 2 : width - 30
    Behavior on px { enabled: caja.deGrupo && caja.abierto && alcance._listoAlt; Mov { clave: "paneles"; curvaNombre: "entra" } }
    Behavior on width { enabled: caja.deGrupo && caja.abierto && alcance._listoAlt; Mov { clave: "paneles"; curvaNombre: "entra" } }
    FocusScope {
        id: alcance
        anchors.fill: parent
        focus: caja.abierto
        Keys.onEscapePressed: ev => {
            const it = carga.item
            if (it && it.detalle !== undefined && it.detalle !== "") { it.detalle = ""; ev.accepted = true; return }
            if (it && it.capturandoId !== undefined && it.capturandoId !== "") { it.capturandoId = ""; ev.accepted = true; return }
            if (it && it.agregando !== undefined && it.agregando) { it.agregando = false; ev.accepted = true; return }
            caja.cerrar()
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
        Connections { target: caja; function onAbiertoChanged() {
            if (caja.abierto) { tListoAlt.restart(); if (Estado.abiertoConTeclado) primero.restart() }
            else { tListoAlt.stop(); alcance._listoAlt = false }
        } }
        Vidrio {
            id: marco
            width: parent.width
            height: Math.min(caja.pantalla.height - 54 - 90, carga.implicitHeight + 40)
            Behavior on height { enabled: caja.abierto && alcance._listoAlt; Mov { clave: "paneles"; curvaNombre: "entra" } }
            elevado: true; flotante: true; radio: 26
            pantalla: caja.pantalla; abierto: caja.abierto
            MouseArea { anchors.fill: parent; hoverEnabled: false }   // un clic dentro no cierra sin robar Halo
            Hoja {                                      // aire alrededor: 20 (03 §7)
                opacity: caja.contenido                 // lo de dentro llega un instante después del vidrio (04 §5.1)
                transform: Translate { y: 6 * (1 - caja.contenido) }
                Loader {
                    id: carga
                    width: parent.width
                    active: caja.vivo
                    sourceComponent: caja.mostrado === "avisos" ? cAvisos : caja.mostrado === "centro" ? cCentro
                                   : caja.mostrado === "calendario" ? cCalendario
                                   : caja.mostrado === "medios" ? cMedios
                                   : caja.mostrado === "atajos" ? cAtajos
                                   : caja.mostrado === "portapapeles" ? cPortapapeles
                                   : caja.mostrado === "juegos" ? cJuegos
                                   : caja.mostrado === "misiones" ? cMisiones
                                   : caja.mostrado === "microfono" ? cMicrofono : caja.mostrado === "bluetooth" ? cBluetooth
                                   : caja.mostrado === "app" ? cApp : caja.mostrado === "grupo" ? cGrupo : caja.mostrado === "estado" ? cEstado
                                   : caja.mostrado === "rendimiento" ? cRendimiento : null
                }
            }
        }
    }
    Component { id: cAvisos; CentroAvisos { } }
    Component { id: cCentro; CentroControl { pantalla: caja.pantalla.name } }
    Component { id: cCalendario; Calendario { } }
    Component { id: cMedios; BannerMedios { } }
    Component { id: cAtajos; Atajos { } }
    Component { id: cPortapapeles; Portapapeles { } }
    Component { id: cJuegos; ModoJuegos { } }
    Component { id: cMisiones; MisionesJuego { } }
    Component { id: cRendimiento; Rendimiento { } }
    Component { id: cGrupo; BannerGrupo { ventana: caja.pantalla; posicion: caja.grupo.posicion; vivo: caja.abierto } }
    Component { id: cApp; BannerApp { app: caja.deApp ? String(caja.grupo.posicion) : ""; nombre: caja.grupo.nombre || ""; vivo: caja.abierto; cabe: caja.pantalla.width } }
    Component { id: cEstado; BannerEstado { } }
    Component { id: cBluetooth; Column { width: parent.width; spacing: 10
                                         Texto { text: "Bluetooth"; estilo: "titulo_panel"; color: Tema.textoFuerte }
                                         DispositivosBt { width: parent.width; activo: caja.abierto } } }
    Component { id: cMicrofono; DetalleMicrofono { conTitulo: true; activo: caja.abierto } }
}
