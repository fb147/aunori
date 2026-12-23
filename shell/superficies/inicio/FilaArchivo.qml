// SPDX-License-Identifier: GPL-3.0-or-later
// Un archivo en un widget: su miniatura si es una imagen (o su ícono), su nombre, dónde está y hace cuánto se tocó.
// Clic: abrirlo. Clic derecho, o el botón de la carpeta: verlo en su carpeta.
import QtQuick
import Quickshell.Widgets
import qs.comun
import qs.controles

Rectangle {
    id: f
    property var archivo: ({})            // { nombre, ruta, donde, cuando (segundos) }
    readonly property string ext: (archivo.nombre || "").split(".").pop().toLowerCase()
    readonly property bool esImagen: ["png", "jpg", "jpeg", "webp", "gif", "bmp", "svg"].indexOf(ext) >= 0
    readonly property string icono: ["mp4", "mkv", "webm", "mov", "avi", "m4v"].indexOf(ext) >= 0 ? "video"
        : ["mp3", "flac", "ogg", "opus", "wav", "m4a"].indexOf(ext) >= 0 ? "musica" : ["pdf", "epub", "djvu"].indexOf(ext) >= 0 ? "libro" : "archivo"
    height: 44; radius: 12
    Toque { pulsado: z.pressed; hundir: 0.98 }
    color: Tema.alfa(Tema.tinte, z.containsMouse || verlo.encima ? 0.12 : 0.05)
    Behavior on color { MovColor { clave: "hover" } }
    Icono { x: 13; anchors.verticalCenter: parent.verticalCenter; visible: !mini.visible; nombre: f.icono; lado: 18 }
    ClippingRectangle {
        id: mini
        x: 8; anchors.verticalCenter: parent.verticalCenter
        width: 28; height: 28; radius: 7; color: "transparent"
        visible: f.esImagen && foto.status === Image.Ready
        Image { id: foto; anchors.fill: parent; asynchronous: true; fillMode: Image.PreserveAspectCrop; sourceSize: Qt.size(64, 64)
                source: f.esImagen && f.archivo.ruta ? Abrir.uri(f.archivo.ruta) : "" }
    }
    Column {
        anchors { left: parent.left; leftMargin: 44; right: parent.right; rightMargin: verlo.visible ? 40 : 12; verticalCenter: parent.verticalCenter }
        Texto { width: parent.width; elide: Text.ElideMiddle; text: f.archivo.nombre || ""; estilo: "control"; color: Tema.textoFuerte }
        Texto { width: parent.width; elide: Text.ElideRight; estilo: "meta"; color: Tema.textoSecundario
                text: (f.archivo.donde ? f.archivo.donde + " · " : "") + Fechas.hace(f.archivo.cuando || 0) }
    }
    MouseArea { id: z; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; acceptedButtons: Qt.LeftButton | Qt.RightButton
                onClicked: e => e.button === Qt.RightButton ? Abrir.carpetaDe(f.archivo.ruta) : Abrir.cosa(f.archivo.ruta) }
    BotonIcono { id: verlo; visible: z.containsMouse || encima; icono: "carpeta"; lado: 28
                   anchors { right: parent.right; rightMargin: 8; verticalCenter: parent.verticalCenter }
                   onPulsado: Abrir.carpetaDe(f.archivo.ruta) }
}
