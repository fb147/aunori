// SPDX-License-Identifier: GPL-3.0-or-later
// Selector de entornos (05 §15, 06 §6.1): lista vertical de entornos con su ícono y color, que nace
// del selector de la barra. Con Super + ↑/↓ sostenido lo maneja Hyprland (submapa): aquí solo se
// marca el elegido y al soltar Super se entra con fundido. Con el ratón: clic para entrar; clic
// fuera o Esc para cerrar. Al pie: «Entorno nuevo…» y «Administrar entornos…».
import QtQuick
import Quickshell
import Quickshell.Wayland
import qs.comun
import qs.controles

PanelWindow {
    id: v
    required property var modelData
    screen: modelData
    readonly property bool abierto: Estado.selector === modelData.name
    onAbiertoChanged: if (abierto) Estado.contarJuegos()   // por si se instaló uno
    visible: abierto || panel.visible
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.namespace: "aunori-selector"
    WlrLayershell.keyboardFocus: abierto && !Estado.selectorTeclado ? (Estado.porHover ? WlrKeyboardFocus.OnDemand : WlrKeyboardFocus.Exclusive) : WlrKeyboardFocus.None
    exclusionMode: ExclusionMode.Ignore
    anchors { top: true; bottom: true; left: true; right: true }
    color: "transparent"
    // abierto al pasar el puntero: solo el panel recibe el puntero, para que la barra de debajo siga
    // sabiendo que está encima (si no, se cerraba y se volvía a abrir en bucle)
    Region { id: soloPanel; item: panel }
    // al cerrarse (se desvanece) ya no toma el puntero: el primer clic llega a lo de abajo
    mask: (!v.abierto || Estado.selectorTeclado) ? sinPuntero : Estado.porHover ? soloPanel : null
    Region { id: sinPuntero }

    readonly property var mapa: Estado.pantalla(modelData.name)
    readonly property int actual: mapa.entorno || 1
    function cerrar() { Estado.selector = ""; Estado.selectorTeclado = false }
    function entrar(x) {
        cerrar()
        if (x.numero !== actual) Estado.orden(["entorno", "entrar", x.id])
    }
    function cuantosTexto(n, plantilla) {
        if (plantilla === "juegos") return Estado.juegosInstalados === 0 ? Idioma.t("sin juegos") : Idioma.n(Estado.juegosInstalados, "1 juego", "{n} juegos")
        if (plantilla === "escuela") return n === 0 ? Idioma.t("sin materias") : Idioma.n(n, "1 materia", "{n} materias")
        if (plantilla === "trabajo") return n === 0 ? Idioma.t("sin proyectos") : Idioma.n(n, "1 proyecto", "{n} proyectos")
        if (plantilla === "medios") return n === 0 ? Idioma.t("sin colecciones") : Idioma.n(n, "1 colección", "{n} colecciones")
        return n === 0 ? Idioma.t("sin elementos") : Idioma.n(n, "1 elemento", "{n} elementos")
    }

    MouseArea { anchors.fill: parent; enabled: v.abierto && !Estado.selectorTeclado; onClicked: v.cerrar() }

    Emergente {
        id: panel
        HoverHandler { onHoveredChanged: Estado.hoverPanel(hovered) }
        // un clic dentro lo deja abierto aunque el puntero se vaya (pasa a ser como abierto con clic)
        MouseArea { anchors.fill: parent; z: 1000; onPressed: m => { Estado.porHover = false; m.accepted = false } }
        abierto: v.abierto
        familia: "barra"
        x: 16; y: 54
        width: Math.max(Tema.ancho(300), pieSel.implicitWidth + 28); height: caja.height
        origenX: 40; origenY: 0
        focus: v.abierto
        Keys.onEscapePressed: v.cerrar()
        // ↑/↓ recorren los entornos; Intro entra
        Keys.onPressed: ev => {
            const atras = ev.key === Qt.Key_Up || ev.key === Qt.Key_Left
            if (!atras && ev.key !== Qt.Key_Down && ev.key !== Qt.Key_Right) return
            const it = panel.Window.activeFocusItem
            const nx = (it && it !== panel ? it : panel).nextItemInFocusChain(!atras)
            if (nx) nx.forceActiveFocus(Qt.TabFocusReason)
            ev.accepted = true
        }
        Timer { id: primeroSel; interval: 120
                onTriggered: { const nx = panel.nextItemInFocusChain(true); if (nx) nx.forceActiveFocus(Qt.TabFocusReason) } }
        Connections { target: v; function onAbiertoChanged() { if (v.abierto && Estado.abiertoConTeclado) primeroSel.restart() } }

        Vidrio {
            id: caja
            width: parent.width
            height: col.implicitHeight + 20
            elevado: true; flotante: true
            radio: 22

            Column {
                id: col
                x: 10; y: 10
                width: parent.width - 20
                spacing: 4

                Texto { text: Idioma.t("Entornos"); estilo: "meta"; color: Tema.textoSecundario; leftPadding: 10; bottomPadding: 2 }

                Repeater {
                    model: Estado.activos
                    Item {
                        id: fila
                        required property var modelData
                        readonly property bool marcada: Estado.selectorTeclado ? Estado.selectorElegido === modelData.numero
                                                                               : zona.containsMouse
                        readonly property bool aqui: modelData.numero === v.actual
                        readonly property int cuantos: Estado.elementosDe(modelData.numero).length
                        width: col.width; height: 52
                        activeFocusOnTab: true
                        Toque { pulsado: zona.pressed; hundir: 0.98 }   // el toque de Aunori (04 §1.8)
                        Keys.onReturnPressed: v.entrar(modelData)
                        AnilloFoco { mostrar: fila.activeFocus; radio: 16 }
                        Rectangle {
                            anchors.fill: parent; radius: 16
                            color: Tema.alfa(Tema.tinte, fila.marcada ? 0.14 : 0)   // el actual lo dice la palomita, no un fondo
                            Behavior on color { MovColor { clave: "hover" } }
                        }
                        Rectangle {   // su color, como una ficha pequeña con su ícono
                            id: cara
                            x: 8; width: 36; height: 36; radius: 12
                            anchors.verticalCenter: parent.verticalCenter
                            scale: zona.pressed ? 0.94 : (fila.marcada ? 1.06 : 1)
                            Behavior on scale { Mov { clave: zona.pressed ? "pulsar" : "hover"; curvaNombre: zona.pressed ? "calma" : "rebote" } }
                            readonly property color c: Tema.elemento(fila.modelData.color)
                            gradient: Gradient {
                                GradientStop { position: 0; color: Tema.mezcla(cara.c, Tema.blanco, 0.30 * Tema.luz) }
                                GradientStop { position: 1; color: Tema.mezcla(cara.c, Tema.fondo, 0.25) }
                            }
                            border.width: 1; border.color: Tema.alfa(Tema.blanco, 0.28)
                            Icono { anchors.centerIn: parent; nombre: fila.modelData.icono || "casa"; lado: 18; color: Tema.blanco }
                        }
                        Column {
                            anchors { left: cara.right; leftMargin: 12; right: parent.right; rightMargin: 36; verticalCenter: parent.verticalCenter }
                            Texto { width: parent.width; elide: Text.ElideRight; text: fila.modelData.nombre; estilo: "control"; font.weight: fila.aqui ? 700 : 500; color: Tema.textoFuerte }
                            Texto {
                                width: parent.width; elide: Text.ElideRight
                                text: v.cuantosTexto(fila.cuantos, fila.modelData.plantilla)
                                estilo: "meta"; color: Tema.textoSecundario
                            }
                        }
                        Icono {
                            visible: fila.aqui
                            nombre: "hecho"; lado: 16
                            anchors { right: parent.right; rightMargin: 14; verticalCenter: parent.verticalCenter }
                        }
                        Onda { id: ondaSel; radio: 16; color: cara.c; fuerza: 0.24 }
                        MouseArea { id: zona; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                    onClicked: ev => { ondaSel.lanzar(ev.x, ev.y); v.entrar(fila.modelData) } }
                    }
                }

                Rectangle { width: col.width - 20; x: 10; height: 1; color: Tema.alfa(Tema.textoFuerte, 0.12)
                            visible: !Estado.selectorTeclado }
                Row {
                    id: pieSel
                    visible: !Estado.selectorTeclado
                    x: 4; spacing: 8; topPadding: 4; bottomPadding: 2
                    Boton { texto: Idioma.t("Entorno nuevo…"); icono: "mas"; tipo: "secundario"; mini: true
                            onPulsado: { Estado.formulario = { tipo: "entorno", pantalla: v.modelData.name }; v.cerrar() } }
                    Boton { texto: Idioma.t("Administrar…"); icono: "ajustes"; tipo: "secundario"; mini: true
                            onPulsado: { Estado.formulario = { tipo: "entornos", pantalla: v.modelData.name }; v.cerrar() } }
                }
            }
        }
    }
}
