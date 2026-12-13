// SPDX-License-Identifier: GPL-3.0-or-later
// Tarjeta de 176 px de la galería de widgets (09 §2.3): ícono, nombre, descripción, «Para <entorno>»
// si se recomienda, y «✓ En Inicio» o «+ Agregar».
import QtQuick
import qs.comun

Rectangle {
    id: t
    property string icono
    property string titulo
    property string detalle
    property string nota
    property string accion
    property bool hecho
    signal pulsado()
    activeFocusOnTab: true                 // teclado: Tab llega, Intro o Espacio agrega
    Keys.onReturnPressed: t.pulsado()
    Keys.onEnterPressed: t.pulsado()
    Keys.onSpacePressed: t.pulsado()
    AnilloFoco { radio: 18; mostrar: t.activeFocus; z: 10 }
    width: Tema.ancho(176); height: parent ? parent.height : 170
    radius: 18
    color: Tema.alfa(Tema.tinte, z.containsMouse && !hecho ? 0.12 : 0.06)
    border.width: 1; border.color: Tema.alfa(hecho ? Tema.acento : Tema.tinte, hecho ? 0.5 : (z.containsMouse ? 0.28 : 0.14))
    scale: z.pressed && !hecho ? 0.97 : (z.containsMouse && !hecho ? 1.02 : 1)
    Behavior on color { MovColor { clave: "hover" } }
    Behavior on border.color { MovColor { clave: "hover" } }
    Behavior on scale { Mov { clave: z.pressed ? "pulsar" : "hover"; curvaNombre: "entra" } }
    Rectangle {
        x: 12; y: 1; width: parent.width - 24; height: 1
        gradient: Gradient { orientation: Gradient.Horizontal
            GradientStop { position: 0; color: "transparent" }
            GradientStop { position: 0.5; color: Tema.alfa(Tema.especular, 0.32 * Tema.luz) }
            GradientStop { position: 1; color: "transparent" } }
    }
    Column {
        x: 14; y: 14; width: parent.width - 28; spacing: 6
        Icono { nombre: t.icono; lado: 26; resplandor: true }
        Texto { width: parent.width; elide: Text.ElideRight; text: t.titulo; estilo: "control"; font.weight: 700; color: Tema.textoFuerte }
        // lo que quepa sobre la acción de abajo (con texto grande, menos líneas, con «…»; nunca encimado)
        Texto { width: parent.width; wrapMode: Text.WordWrap; maximumLineCount: 3; elide: Text.ElideRight
                height: Math.min(implicitHeight, Math.max(0, accionT.y - 8 - 14 - y - (notaT.visible ? notaT.implicitHeight + 6 : 0)))
                visible: height >= font.pixelSize
                text: t.detalle; estilo: "meta"; color: Tema.textoSecundario }
        Texto { id: notaT; visible: t.nota !== ""; text: t.nota; estilo: "meta"; font.weight: 700; color: Tema.acento }
    }
    Texto { id: accionT; anchors { left: parent.left; bottom: parent.bottom; margins: 14 }
            text: t.accion; estilo: "control"; font.weight: 700; color: t.hecho ? Tema.exito : Tema.acento }
    MouseArea { id: z; anchors.fill: parent; hoverEnabled: true; cursorShape: t.hecho ? Qt.ArrowCursor : Qt.PointingHandCursor
                onClicked: t.pulsado() }
}
