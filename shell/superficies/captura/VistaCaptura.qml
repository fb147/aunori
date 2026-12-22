// SPDX-License-Identifier: GPL-3.0-or-later
// Vista previa de la captura: al capturar, la miniatura sube abajo a la derecha, ya
// copiada y guardada en Imágenes/Capturas, con lo que se suele hacer después: Editar (Satty),
// Abrir, ver en su Carpeta o Borrar. Un clic en la miniatura la abre. Se va sola a los 7 s, salvo
// con el puntero encima; la siguiente captura la quita antes, para no salir en la foto.
// Al terminar una grabación, lo mismo con su primer cuadro, lo que dura y lo que pesa; «Copiar» en vez de Editar.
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
    // hasta la esquina de la pantalla, con el sitio de la sombra alrededor (03 §5.1): sin él se veía un recuadro
    implicitWidth: 28 + 320 + 28; implicitHeight: 18 + marco.height + 28
    color: "transparent"
    mask: abierto ? soloCaja : sinPuntero
    Region { id: soloCaja; item: caja }
    Region { id: sinPuntero }

    property string mostrado: ""
    property var video: null          // la grabación que se muestra (Grabacion.hecha); en una captura, nada
    onArchivoChanged: if (archivo) { mostrado = archivo; video = Grabacion.hecha && Grabacion.hecha.archivo === archivo ? Grabacion.hecha : null; vida.restart() }
    Timer { id: vida; interval: 7000; running: v.abierto && !encima.hovered; onTriggered: Estado.capturaHecha = "" }
    function cerrar() { Estado.capturaHecha = "" }
    function abrir() { Abrir.cosa(mostrado); cerrar() }

    Item {
        id: caja
        x: 28; y: 18; width: 320; height: marco.height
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
                    source: v.mostrado ? "file://" + (v.video ? v.video.foto : v.mostrado) : ""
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
                        Icono { nombre: v.video && v.video.cortada ? "video" : "hecho"; lado: 12; anchors.verticalCenter: parent.verticalCenter }
                        Texto { text: !v.video ? Idioma.t("Copiada y guardada") : v.video.cortada ? Idioma.t("Se cortó · {tiempo}", { tiempo: Medios.tiempo(v.video.segundos) })
                                    : Idioma.t("Guardado · {tiempo} · {megas} MB", { tiempo: Medios.tiempo(v.video.segundos), megas: Idioma.num(v.video.megas, v.video.megas < 10 ? 1 : 0) })
                                estilo: "meta"; color: Tema.textoFuerte } }
                }
                Rectangle {   // ▶ en un video
                    visible: v.video !== null; anchors.centerIn: parent
                    width: 46; height: 46; radius: 23; color: Tema.alfa(Tema.fondo, 0.6)
                    Icono { anchors.centerIn: parent; nombre: "reproducir"; lado: 20 }
                }
            }
            Row {
                spacing: 6
                anchors.horizontalCenter: parent.horizontalCenter
                Repeater {
                    model: [
                        v.video ? { t: Idioma.t("Copiar"), i: "copiar", h: () => {   // el archivo, para pegarlo en un chat o una carpeta
                            Abrir.app(["wl-copy", "--type", "text/uri-list", Abrir.uri(v.mostrado)]); Estado.pildora(Idioma.t("Video copiado")); v.cerrar() } }
                        : { t: Idioma.t("Editar"), i: "lapiz", h: () => { Estado.orden(["captura", "editar", v.mostrado]); v.cerrar() } },
                        { t: Idioma.t("Abrir"), i: "ventana", h: () => v.abrir() },
                        { t: Idioma.t("Carpeta"), i: "carpeta", h: () => { Abrir.carpetaDe(v.mostrado); v.cerrar() } },
                        { t: Idioma.t("Borrar"), i: "basura", h: () => { Quickshell.execDetached(["gio", "trash", v.mostrado]); Estado.pildora(v.video ? Idioma.t("Video a la papelera") : Idioma.t("Captura a la papelera")); v.cerrar() } }]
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
