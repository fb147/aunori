// SPDX-License-Identifier: GPL-3.0-or-later
// Vista de grupos (05 §15): capa encima de todo con los grupos de esta pantalla y miniaturas en vivo
// de sus escritorios. Con Super + Tab la maneja Hyprland (submapa: Tab avanza, Shift+Tab retrocede,
// soltar Super o Intro entra); aquí se marca el elegido. Con el ratón: clic en un escritorio entra,
// la × cierra el grupo (sus ventanas), clic fuera cierra la vista.
import QtQuick
import Quickshell
import Quickshell.Hyprland
import Quickshell.Wayland
import qs.comun

PanelWindow {
    id: v
    required property var modelData
    screen: modelData
    readonly property bool abierto: Estado.vista === modelData.name
    visible: abierto || velo.opacity > 0.01
    mask: abierto ? null : sinPuntero
    Region { id: sinPuntero }
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.namespace: "aunori-vista"
    exclusionMode: ExclusionMode.Ignore
    anchors { top: true; bottom: true; left: true; right: true }
    color: "transparent"

    readonly property var mapa: Estado.pantalla(modelData.name)
    readonly property int k: mapa.indice || 0
    readonly property int numero: mapa.entorno || 1
    readonly property var grupos: mapa.grupos || []
    readonly property real escala: 0.16                     // miniatura: 16 % de la pantalla
    readonly property real mw: modelData.width * escala
    readonly property real mh: modelData.height * escala
    readonly property int orilla: 48                        // alrededor de las tarjetas: su sombra y lo que crece la marcada
    readonly property int filas: Math.max(1, Math.floor((height - 2 * orilla - 64 + 10) / (mh + 10)))   // escritorios a lo alto; los demás, en otra columna

    onAbiertoChanged: if (abierto) Abiertas.alDia()
    function cerrar() { Estado.vista = "" }      // su modo del teclado lo suelta Ordenes
    function ir(p, n) { Estado.ir(Estado.id(v.k, v.numero, p, n)); cerrar() }

    Rectangle {
        id: velo
        anchors.fill: parent
        color: Tema.velo
        opacity: v.abierto ? 0.62 : 0
        Behavior on opacity { Mov { clave: "paneles"; curvaNombre: v.abierto ? "entra" : "sale" } }
        MouseArea { anchors.fill: parent; enabled: v.abierto; onClicked: v.cerrar() }
    }

    Emergente {
        abierto: v.abierto
        familia: "centrada"
        anchors.centerIn: parent
        width: Math.min(v.width, lista.implicitWidth + 2 * v.orilla); height: Math.min(v.height, lista.implicitHeight + 2 * v.orilla)

        Texto { visible: v.grupos.length === 0; anchors.centerIn: parent; estilo: "titulo_vacio"; color: Tema.textoVivo
                text: Idioma.t("No hay grupos abiertos en {entorno}", { entorno: Estado.entorno(v.numero).nombre }) }

        Flickable {
            id: rollo
            anchors.fill: parent
            // con muchos grupos: el marcado siempre a la vista, el borde por donde siguen se desvanece y la rueda recorre
            layer.enabled: mascara.activa
            layer.effect: Desvanece { maskSource: mascara }
            function ver(i, ya) {
                const f = grupos.itemAt(i); if (!f || width <= 0) return
                const x = Math.max(0, Math.min(contentWidth - width, v.orilla + f.x + f.width / 2 - width / 2))
                if (ya) contentX = x; else if (Math.abs(x - contentX) > 1) { correr.to = x; correr.restart() }
            }
            NumberAnimation { id: correr; target: rollo; property: "contentX"; duration: Tema.tiempo("paneles"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") }
            Connections { target: Estado; function onVistaElegidoChanged() { if (v.abierto) rollo.ver(Estado.vistaElegido - 1, false) } }
            Connections { target: v; function onAbiertoChanged() { if (v.abierto) Qt.callLater(() => rollo.ver(Math.max(0, Estado.vistaElegido - 1), true)) } }
            WheelHandler { acceptedDevices: PointerDevice.Mouse | PointerDevice.TouchPad
                           onWheel: ev => { const d = ev.angleDelta.x || ev.angleDelta.y
                                            rollo.contentX = Math.max(0, Math.min(Math.max(0, rollo.contentWidth - rollo.width), rollo.contentX - d)) } }
            contentWidth: lista.implicitWidth + 2 * v.orilla
            contentHeight: lista.implicitHeight + 2 * v.orilla
            clip: true
            boundsBehavior: Flickable.StopAtBounds
            MouseArea { width: rollo.contentWidth; height: rollo.contentHeight; onClicked: v.cerrar() }   // entre las tarjetas: también es fuera
            Row {
                id: lista
                x: v.orilla; y: v.orilla
                spacing: 18
                Repeater {
                    id: grupos
                    model: v.grupos
                    Vidrio {
                        id: tarjeta
                        required property var modelData
                        required property int index
                        readonly property var el: modelData.posicion === 0 ? null : Estado.elementoEn(v.numero, modelData.posicion)
                        readonly property bool marcado: Estado.vistaElegido === index + 1
                        readonly property bool aqui: (v.mapa.lugar || {}).posicion === modelData.posicion
                                                       && (v.mapa.lugar || {}).tipo !== "inicio"
                        width: Math.max(v.mw + 28, cols.implicitWidth + 28)
                        height: cols.implicitHeight + 64
                        elevado: true; flotante: true
                        activo: marcado
                        radio: 24
                        property bool confirmarCerrar: false
                        Timer { id: resetCerrar; interval: 2500; onTriggered: tarjeta.confirmarCerrar = false }
                        Connections { target: v; function onAbiertoChanged() { if (!v.abierto) tarjeta.confirmarCerrar = false } }
                        HoverHandler { id: zh }
                        scale: tarjeta.marcado ? 1.025 : (zh.hovered ? 1.01 : 1)
                        Behavior on scale { Mov { clave: "hover"; curvaNombre: "rebote" } }

                        Row {
                            x: 16; y: 14; spacing: 10
                            Rectangle {
                                id: sello
                                width: 26; height: 26; radius: 9
                                readonly property color c: tarjeta.el ? Tema.elemento(tarjeta.el.color) : Tema.acento
                                gradient: Gradient {
                                    GradientStop { position: 0; color: Tema.mezcla(sello.c, Tema.blanco, 0.3 * Tema.luz) }
                                    GradientStop { position: 1; color: Tema.mezcla(sello.c, Tema.fondo, 0.25) }
                                }
                                Texto { anchors.centerIn: parent; text: tarjeta.el ? tarjeta.el.sigla.slice(0, 2) : Idioma.t("Libre").slice(0, 2)
                                        estilo: "meta"; font.weight: 700; color: Tema.blanco }
                            }
                            Texto { anchors.verticalCenter: parent.verticalCenter; estilo: "control"; font.weight: 700; color: Tema.textoFuerte
                                    text: tarjeta.el ? tarjeta.el.nombre : Idioma.t("Libre") }
                        }
                        Rectangle {   // × cierra el grupo (2 clics para confirmar)
                            width: tarjeta.confirmarCerrar ? txCerrar.implicitWidth + 16 : 28; height: 28; radius: 14
                            anchors { right: parent.right; rightMargin: 10; top: parent.top; topMargin: 10 }
                            color: Tema.alfa(tarjeta.confirmarCerrar ? Tema.error : Tema.tinte, tarjeta.confirmarCerrar ? 0.22 : (zx.containsMouse ? 0.14 : 0))
                            Behavior on width { Mov { clave: "hover"; curvaNombre: "entra" } }
                            Behavior on color { MovColor { clave: "hover" } }
                            Icono { visible: !tarjeta.confirmarCerrar; anchors.centerIn: parent; nombre: "cerrar"; lado: 13; opacity: zx.containsMouse ? 1 : 0.55 }
                            Texto { id: txCerrar; visible: tarjeta.confirmarCerrar; anchors.centerIn: parent; text: Idioma.t("¿Cerrar?"); estilo: "meta"; font.weight: 700; color: Tema.error }
                            MouseArea {
                                id: zx; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                onClicked: {
                                    if (!tarjeta.confirmarCerrar) { tarjeta.confirmarCerrar = true; resetCerrar.restart(); return }
                                    tarjeta.confirmarCerrar = false
                                    Estado.hypr("AUNORI.escritorios.cerrar_grupo(" + v.numero + ", " + tarjeta.modelData.posicion + ", " + v.k + ")")
                                    if (v.grupos.length <= 1) v.cerrar()
                                }
                            }
                        }

                        Grid {
                            id: cols
                            x: 14; y: 50; spacing: 10
                            columns: Math.max(1, Math.ceil((tarjeta.modelData.escritorios || []).length / v.filas))
                            Item {
                                visible: (tarjeta.modelData.escritorios || []).length === 0
                                width: v.mw; height: v.mh
                                Rectangle {
                                    anchors.fill: parent; radius: 10
                                    color: Tema.alfa(Tema.fondo, 0.45)
                                    border.width: 1; border.color: Tema.alfa(Tema.bordeVidrio, zlibre.containsMouse ? 0.55 : 0.22)
                                    Behavior on border.color { MovColor { clave: "hover" } }
                                    Texto { anchors.centerIn: parent; text: Idioma.t("Libre (vacío)"); estilo: "meta"; color: Tema.textoSecundario }
                                }
                                MouseArea { id: zlibre; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                            onClicked: v.ir(tarjeta.modelData.posicion, 1) }
                            }
                            Repeater {
                                model: tarjeta.modelData.escritorios
                                Miniatura {   // un escritorio en miniatura, con sus ventanas en vivo
                                    id: mini
                                    required property int modelData
                                    idEscritorio: Estado.id(v.k, v.numero, tarjeta.modelData.posicion, modelData)
                                    pantalla: v.modelData
                                    width: v.mw
                                    vivo: v.abierto
                                    actual: zm.containsMouse || ((v.mapa.lugar || {}).escritorio === modelData && tarjeta.aqui)
                                    Icono { visible: mini.modelData === 0; anchors.centerIn: parent; nombre: "casa"; lado: 26; opacity: 0.32 }
                                    Texto { anchors { left: parent.left; bottom: parent.bottom; margins: 8 }
                                            text: mini.modelData === 0 ? Idioma.t("Inicio") : mini.modelData; estilo: "meta"; font.weight: 700; color: Tema.textoVivo }
                                    MouseArea { id: zm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                                onClicked: v.ir(tarjeta.modelData.posicion, mini.modelData) }
                                }
                            }
                        }
                    }
                }
            }
        }
        MascaraBordes { id: mascara; horizontal: true; hoja: rollo; anchors.fill: rollo; arribaPx: 60; abajoPx: 60 }
    }
}
