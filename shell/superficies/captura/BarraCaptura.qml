// SPDX-License-Identifier: GPL-3.0-or-later
// Barra de captura (Super + Impr Pant, 05 §12). Arriba, lo de siempre en grande: Zona,
// Ventana, Pantalla; al lado, Grabar, Texto o QR y Color. Debajo, las opciones: esperar (ya, 3 o
// 10 s, para abrir un menú antes), abrirla en Satty para marcarla y grabar también el micrófono. Al elegir, la barra se va y,
// cuando ya no se ve, el motor captura; luego sale su vista previa abajo a la derecha.
// Teclado: ←/→ o 1…6 eligen, Intro hace, Tab cambia la espera, E el «editar», M el micrófono, Esc cierra.
import QtQuick
import Quickshell
import Quickshell.Wayland
import qs.comun
import qs.controles

PanelWindow {
    id: c
    required property var modelData
    screen: modelData
    // se crea al pedirse (shell.qml, SuperficieDiferida): «abierto» espera a que exista, para que su
    // entrada se anime y sus preparativos (onAbiertoChanged) corran como siempre
    property bool _nacido: false
    Component.onCompleted: Qt.callLater(() => _nacido = true)
    readonly property bool abierto: _nacido && Estado.captura === modelData.name
    visible: abierto || caja.opacity > 0.01
    // al cerrarse sigue visible mientras se desvanece: ya no toma el puntero
    mask: abierto ? null : sinPuntero
    Region { id: sinPuntero }
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.namespace: "aunori-captura"
    WlrLayershell.keyboardFocus: abierto ? WlrKeyboardFocus.Exclusive : WlrKeyboardFocus.None
    exclusionMode: ExclusionMode.Ignore
    anchors { top: true; bottom: true; left: true; right: true }
    color: "transparent"

    readonly property var opciones: [
        { o: "zona", t: Idioma.t("Zona"), i: "recorte", grande: true }, { o: "ventana", t: Idioma.t("Ventana"), i: "ventana", grande: true },
        { o: "pantalla", t: Idioma.t("Pantalla"), i: "pantalla", grande: true },
        { o: "grabar", t: Grabacion.activa ? Idioma.t("Detener") : Idioma.t("Grabar"), i: Grabacion.activa ? "pausa" : "video" },
        { o: "texto", t: Idioma.t("Texto o QR"), i: "archivo" }, { o: "color", t: Idioma.t("Color"), i: "sol" }]
    readonly property var esperas: [0, 3, 10]
    property int elegido: -1     // nada marcado hasta el puntero o ←/→
    function mover(d) { elegido = elegido < 0 ? 0 : (elegido + d + 6) % 6 }
    property var pendiente: []
    onAbiertoChanged: if (abierto) { elegido = -1; teclas.forceActiveFocus() }
    function hacer(i) {
        const o = opciones[i].o
        pendiente = opciones[i].grande
            ? ["captura", o].concat(Estado.capturaEsperar ? ["esperar=" + Estado.capturaEsperar] : [], Estado.capturaEditar ? ["editar"] : [])
            : ["captura", o].concat(o === "grabar" && Estado.capturaMicro && !Grabacion.activa ? ["micro"] : [])
        Estado.captura = ""; espera.restart()
    }
    Timer { id: espera; interval: 320; onTriggered: Estado.orden(c.pendiente) }   // la barra ya no sale en la foto

    Item {
        id: teclas
        anchors.fill: parent
        focus: c.abierto
        Keys.onLeftPressed: c.mover(-1)
        Keys.onRightPressed: c.mover(1)
        Keys.onReturnPressed: if (c.elegido >= 0) c.hacer(c.elegido)
        Keys.onEnterPressed: if (c.elegido >= 0) c.hacer(c.elegido)
        Keys.onEscapePressed: Estado.captura = ""
        Keys.onTabPressed: Estado.capturaEsperar = c.esperas[(c.esperas.indexOf(Estado.capturaEsperar) + 1) % c.esperas.length]
        Keys.onPressed: ev => {
            if (ev.key >= Qt.Key_1 && ev.key <= Qt.Key_6) { c.hacer(ev.key - Qt.Key_1); ev.accepted = true }
            else if (ev.key === Qt.Key_E) { Estado.capturaEditar = !Estado.capturaEditar; ev.accepted = true }
            else if (ev.key === Qt.Key_M) { Estado.capturaMicro = !Estado.capturaMicro; ev.accepted = true }
        }
    }

    MouseArea { anchors.fill: parent; enabled: c.abierto; onClicked: Estado.captura = "" }

    Item {
        id: caja
        anchors.horizontalCenter: parent.horizontalCenter
        y: 60
        width: marco.width; height: marco.height
        // nace de la barra como los paneles (04 §5.1): baja creciendo y se asienta con un rebote medido
        opacity: c.abierto ? 1 : 0
        scale: c.abierto ? 1 : 0.90
        transformOrigin: Item.Top
        transform: Translate { y: c.abierto ? 0 : -14; Behavior on y { Mov { clave: c.abierto ? "paneles" : "cerrar_ventana"; curvaNombre: c.abierto ? "rebote" : "sale" } } }
        Behavior on scale { NumberAnimation { duration: c.abierto ? Tema.tiempo("paneles") * 1.3 : Tema.tiempo("cerrar_ventana") * 1.2
                            easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva(c.abierto ? "rebote" : "sale") } }
        Behavior on opacity { Mov { clave: c.abierto ? "contenido" : "cerrar_ventana"; curvaNombre: c.abierto ? "entra" : "sale" } }
        Vidrio { id: marco; width: col.implicitWidth + 36; height: col.implicitHeight + 32; radio: 28; elevado: true; flotante: true }
        MouseArea { anchors.fill: parent; hoverEnabled: false }
        Column {
            id: col
            x: 18; y: 16
            spacing: 14
            Row {
                id: filaOp
                spacing: 8
                Repeater {
                    model: c.opciones
                    Item {
                        id: op
                        required property var modelData
                        required property int index
                        readonly property bool marcada: c.elegido === index
                        width: modelData.grande ? 104 : 86; height: 92
                        scale: z.pressed ? 0.94 : (op.marcada || z.containsMouse ? 1.04 : 1)
                        Behavior on scale { Mov { clave: z.pressed ? "pulsar" : "hover"; curvaNombre: z.pressed ? "calma" : "rebote" } }
                        Rectangle {
                            anchors.fill: parent; radius: 20
                            color: op.marcada ? Tema.alfa(Tema.acento, 0.24) : Tema.alfa(Tema.tinte, z.containsMouse ? 0.10 : (op.modelData.grande ? 0.06 : 0.02))
                            border.width: op.marcada ? 1 : 0; border.color: Tema.alfa(Tema.acento2, 0.7)
                            Behavior on color { MovColor { clave: "hover" } }
                            Behavior on border.color { MovColor { clave: "hover" } }
                        }
                        Rectangle {   // separa lo de capturar de lo demás
                            visible: op.index === 3
                            x: -8; y: 16; width: 1; height: parent.height - 32
                            color: Tema.alfa(Tema.tinte, 0.18)
                        }
                        Icono { anchors.horizontalCenter: parent.horizontalCenter; y: op.modelData.grande ? 16 : 20
                                nombre: op.modelData.i; lado: op.modelData.grande ? 28 : 22 }
                        Texto { anchors.horizontalCenter: parent.horizontalCenter; y: 54; text: op.modelData.t; estilo: "control"
                                font.weight: op.marcada ? 700 : 500; color: Tema.textoFuerte }
                        Texto { anchors.horizontalCenter: parent.horizontalCenter; y: 74; text: op.index + 1; estilo: "meta"; color: Tema.textoTenue }
                        MouseArea { id: z; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                    onEntered: c.elegido = op.index; onExited: if (c.elegido === op.index) c.elegido = -1
                                    onClicked: c.hacer(op.index) }
                    }
                }
            }
            Row {
                spacing: 18
                Row {
                    spacing: 10
                    Texto { text: Idioma.t("Esperar"); estilo: "control"; color: Tema.textoSecundario; anchors.verticalCenter: parent.verticalCenter }
                    Segmentado { opciones: [Idioma.t("Ya"), Idioma.t("3 s"), Idioma.t("10 s")]; actual: c.esperas.indexOf(Estado.capturaEsperar)
                                 onElegido: i => { Estado.capturaEsperar = c.esperas[i]; teclas.forceActiveFocus() } }
                }
                Row {
                    spacing: 10
                    Texto { text: Idioma.t("Editar al terminar"); estilo: "control"; color: Tema.textoSecundario; anchors.verticalCenter: parent.verticalCenter }
                    Interruptor { encendido: Estado.capturaEditar; anchors.verticalCenter: parent.verticalCenter
                                  onCambiado: v => { Estado.capturaEditar = v; teclas.forceActiveFocus() } }
                }
                Row {
                    spacing: 10
                    Texto { text: Idioma.t("Micrófono al grabar"); estilo: "control"; color: Tema.textoSecundario; anchors.verticalCenter: parent.verticalCenter }
                    Interruptor { encendido: Estado.capturaMicro; anchors.verticalCenter: parent.verticalCenter
                                  onCambiado: v => { Estado.capturaMicro = v; teclas.forceActiveFocus() } }
                }
            }
            Texto {
                width: filaOp.width; wrapMode: Text.WordWrap
                text: Idioma.t("←/→ o 1…6 eligen · Intro hace · Tab: esperar · E: editar · M: micrófono · Esc cierra · las capturas quedan copiadas y en Imágenes/Capturas; las grabaciones, en Videos/Grabaciones, con el sonido del sistema")
                estilo: "meta"; color: Tema.textoTenue
            }
        }
    }
}
