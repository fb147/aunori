// SPDX-License-Identifier: GPL-3.0-or-later
// Vista previa de la captura: al capturar, la miniatura sube abajo a la derecha, ya
// copiada y guardada en Imágenes/Capturas, con lo que se suele hacer después: Editar (Satty),
// Abrir, ver en su Carpeta o Borrar. Un clic en la miniatura la abre. Se va sola a los 7 s, salvo
// con el puntero encima; la siguiente captura la quita antes, para no salir en la foto.
import QtQuick
import Quickshell
import Quickshell.Wayland
import Quickshell.Widgets
import qs.comun

PanelWindow {
    id: v
    required property var modelData
    screen: modelData
    readonly property string archivo: Estado.capturaHecha
    // se crea al pedirse (shell.qml, SuperficieDiferida): «abierto» espera a que exista, para que su
    // entrada se anime y sus preparativos (onAbiertoChanged) corran como siempre
    property bool _nacido: false
    Component.onCompleted: Qt.callLater(() => _nacido = true)
    readonly property bool abierto: _nacido && archivo !== "" && (Estado.capturaPantalla || Estado.pantallaFoco) === modelData.name
    visible: abierto || caja.opacity > 0.01
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.namespace: "aunori-vista-captura"
    exclusionMode: ExclusionMode.Ignore
    anchors { bottom: true; right: true }
    margins { bottom: 18; right: 18 }
    implicitWidth: 340; implicitHeight: marco.height + 20
    color: "transparent"
    mask: abierto ? soloCaja : sinPuntero
    Region { id: soloCaja; item: caja }
    Region { id: sinPuntero }

    property string mostrado: ""
    onArchivoChanged: if (archivo) { mostrado = archivo; vida.restart() }
    Timer { id: vida; interval: 7000; running: v.abierto && !encima.hovered; onTriggered: Estado.capturaHecha = "" }
    function cerrar() { Estado.capturaHecha = "" }
    function abrir() { Quickshell.execDetached(["gio", "open", mostrado]); cerrar() }

    Item {
        id: caja
        anchors.fill: parent
        anchors.margins: 10
        // entra desde la orilla creciendo y se asienta con un rebote medido, como los paneles (04 §5.1)
        opacity: v.abierto ? 1 : 0
        scale: v.abierto ? 1 : 0.92
        transformOrigin: Item.Right
        transform: Translate { x: v.abierto ? 0 : 40
            Behavior on x { Mov { clave: v.abierto ? "paneles" : "cerrar_ventana"; curvaNombre: v.abierto ? "rebote" : "sale" } } }
        Behavior on scale { NumberAnimation { duration: v.abierto ? Tema.tiempo("paneles") * 1.3 : Tema.tiempo("cerrar_ventana") * 1.2
                            easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva(v.abierto ? "rebote" : "sale") } }
        Behavior on opacity { Mov { clave: v.abierto ? "contenido" : "cerrar_ventana"; curvaNombre: v.abierto ? "entra" : "sale" } }
        HoverHandler { id: encima }

        Vidrio { id: marco; width: parent.width; height: col.implicitHeight + 24; radio: 24; elevado: true; flotante: true }
        Column {
            id: col
            x: 12; y: 12; width: parent.width - 24
            spacing: 10
            ClippingRectangle {
                width: parent.width; height: Math.min(200, Math.max(110, width * (foto.implicitHeight / Math.max(1, foto.implicitWidth))))
                Behavior on height { Mov { clave: "crecer"; curvaNombre: "entra" } }
                radius: 16
                color: Tema.alfa(Tema.tinte, 0.08)
                Image {
                    id: foto
                    anchors.fill: parent
                    source: v.mostrado ? "file://" + v.mostrado : ""
                    fillMode: Image.PreserveAspectCrop
                    asynchronous: true; cache: false
                    sourceSize.width: 640
                    scale: zf.containsMouse ? 1.03 : 1
                    Behavior on scale { Mov { clave: "hover"; curvaNombre: "rebote" } }
                }
                MouseArea { id: zf; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: v.abrir() }
                Rectangle {   // listo: copiada y guardada
                    anchors { left: parent.left; bottom: parent.bottom; margins: 8 }
                    width: et.implicitWidth + 18; height: 24; radius: 12
                    color: Tema.alfa(Tema.fondo, 0.72)
                    Row { id: et; anchors.centerIn: parent; spacing: 5
                        Icono { nombre: "hecho"; lado: 12; anchors.verticalCenter: parent.verticalCenter }
                        Texto { text: Idioma.t("Copiada y guardada"); estilo: "meta"; color: Tema.textoFuerte } }
                }
            }
            Row {
                spacing: 6
                anchors.horizontalCenter: parent.horizontalCenter
                Repeater {
                    model: [
                        { t: Idioma.t("Editar"), i: "lapiz", h: () => { Estado.orden(["captura", "editar", v.mostrado]); v.cerrar() } },
                        { t: Idioma.t("Abrir"), i: "ventana", h: () => v.abrir() },
                        { t: Idioma.t("Carpeta"), i: "carpeta", h: () => {
                            Quickshell.execDetached(["sh", "-c", 'command -v dolphin >/dev/null && exec dolphin --select "$1" || exec gio open "$(dirname "$1")"', "_", v.mostrado]); v.cerrar() } },
                        { t: Idioma.t("Borrar"), i: "basura", h: () => { Quickshell.execDetached(["gio", "trash", v.mostrado]); Estado.pildora(Idioma.t("Captura a la papelera")); v.cerrar() } }]
                    Rectangle {
                        required property var modelData
                        width: 72; height: 52; radius: 14
                        scale: zb.pressed ? 0.94 : (zb.containsMouse ? 1.04 : 1)
                        Behavior on scale { Mov { clave: zb.pressed ? "pulsar" : "hover"; curvaNombre: zb.pressed ? "calma" : "rebote" } }
                        color: Tema.alfa(Tema.tinte, zb.pressed ? 0.18 : zb.containsMouse ? 0.12 : 0.05)
                        Behavior on color { MovColor { clave: "hover" } }
                        Icono { anchors.horizontalCenter: parent.horizontalCenter; y: 8; nombre: modelData.i; lado: 17 }
                        Texto { anchors.horizontalCenter: parent.horizontalCenter; y: 30; text: modelData.t; estilo: "meta"; color: Tema.textoFuerte }
                        MouseArea { id: zb; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: modelData.h() }
                    }
                }
            }
        }
        Item {   // ×
            anchors { right: parent.right; top: parent.top; margins: 18 }
            width: 26; height: 26
            Toque { pulsado: zx.pressed; hundir: 0.90 }   // el toque de Aunori (04 §1.8)
            Rectangle { anchors.fill: parent; radius: 13; color: Tema.alfa(Tema.fondo, zx.containsMouse ? 0.85 : 0.6)
                        Behavior on color { MovColor { clave: "hover" } } }
            Icono { anchors.centerIn: parent; nombre: "cerrar"; lado: 11 }
            MouseArea { id: zx; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: v.cerrar() }
        }
    }
}
