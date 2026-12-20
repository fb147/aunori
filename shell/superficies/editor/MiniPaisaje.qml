// SPDX-License-Identifier: GPL-3.0-or-later
// Tarjeta de un tema (09 §2.3): su fondo de luz en miniatura, el nombre
// y su lema. Elegido: contorno en degradado y alto adaptable a escalaTexto.
import QtQuick
import Quickshell.Widgets
import qs.comun
import qs.superficies.fondo

Item {
    id: m
    property var datos: ({})
    property bool elegido
    property string estiloFondo: ""
    property string imagenVista: ""
    property bool sinImagen: false
    property string climaVista: ""
    property string paisajeId: ""          // el tema de la tarjeta (su aliento); vacío: el actual
    signal pulsado()
    activeFocusOnTab: true                 // teclado
    Keys.onReturnPressed: m.pulsado()
    Keys.onEnterPressed: m.pulsado()
    Keys.onSpacePressed: m.pulsado()
    implicitWidth: 150
    implicitHeight: vista.height + 6 + textos.implicitHeight + 2
    width: implicitWidth
    height: implicitHeight
    readonly property var dia: datos.dia || ({})

    Item {
        id: tarjeta
        width: parent.width; height: 104
        scale: z.pressed ? 0.96 : (z.containsMouse ? 1.03 : 1)
        Behavior on scale { Mov { clave: z.pressed ? "pulsar" : "hover"; curvaNombre: z.pressed ? "calma" : "rebote" } }
        Rectangle {
            visible: m.elegido && Tema.conEfectos
            anchors.fill: vista; anchors.margins: -2; radius: 18
            color: "transparent"; border.width: 2; border.color: Tema.alfa(Tema.acento, 0.28)
        }
        ClippingRectangle {
            id: vista
            anchors.fill: parent; radius: 16
            color: m.dia.fondo || Tema.fondo
            Image {
                anchors.fill: parent
                visible: m.imagenVista !== ""
                source: m.imagenVista !== "" ? "file://" + m.imagenVista : ""
                fillMode: Image.PreserveAspectCrop; smooth: true; mipmap: true; asynchronous: true
            }
            LuzViva {   // el mismo fondo de luz, con la paleta de ese tema, a mediodía y quieto
                anchors.fill: parent
                visible: m.imagenVista === "" && !m.sinImagen
                paleta: m.dia; vivo: false; rachas: false; sol: 45; clima: m.climaVista; minuto: 14 * 60; semillaDia: 5
                paisaje: m.paisajeId !== "" ? m.paisajeId : Tema.paisaje
                serenoActivo: true
                estiloNombre: m.estiloFondo !== "" ? m.estiloFondo : (Tema.estiloFondo === "imagen" ? "seda" : Tema.estiloFondo)
            }
            Item {
                anchors.fill: parent
                visible: m.sinImagen && m.imagenVista === ""
                Rectangle {
                    anchors.fill: parent
                    gradient: Gradient {
                        GradientStop { position: 0; color: Tema.alfa(Tema.acento, 0.14) }
                        GradientStop { position: 1; color: Tema.alfa(Tema.velo, 0.72) }
                    }
                }
                Rectangle {
                    anchors.centerIn: parent; width: 42; height: 42; radius: 13
                    color: Tema.alfa(Tema.vidrioElevado, 0.75)
                    border.width: 1; border.color: Tema.alfa(Tema.bordeVidrio, 0.25)
                    Icono { anchors.centerIn: parent; nombre: "carpeta"; lado: 20; color: Tema.acento }
                }
            }
            Rectangle {   // filo superior especular de vidrio
                visible: Tema.conEfectos
                x: 16; y: 1; width: Math.max(0, parent.width - 32); height: 1
                gradient: Gradient {
                    orientation: Gradient.Horizontal
                    GradientStop { position: 0; color: "transparent" }
                    GradientStop { position: 0.5; color: Tema.alfa(Tema.especular, m.elegido ? 0.45 : (z.containsMouse ? 0.35 : 0.20)) }
                    GradientStop { position: 1; color: "transparent" }
                }
            }
            Rectangle {
                anchors.fill: parent; radius: 16; color: "transparent"
                border.width: m.elegido ? 2 : 1
                border.color: m.elegido ? Tema.acento : Tema.alfa(Tema.bordeVidrio, z.containsMouse ? 0.35 : 0.16)
                Behavior on border.color { MovColor { clave: "hover" } }
            }
            // el foco, dentro de la miniatura: un anillo por fuera se recortaba en el editor
            AnilloFoco { radio: 14; mostrar: m.activeFocus; z: 10; anchors.margins: 2 }
        }
    }
    Column {
        id: textos
        anchors { top: tarjeta.bottom; topMargin: 6 }
        width: parent.width; spacing: 2
        Texto { width: parent.width; elide: Text.ElideRight; text: (m.elegido ? "● " : "") + Idioma.t(m.datos.nombre || ""); estilo: "control"; font.weight: 700; color: Tema.textoFuerte }
        Texto { width: parent.width; wrapMode: Text.WordWrap; maximumLineCount: 2; elide: Text.ElideRight; text: Idioma.t(m.datos.detalle || ""); estilo: "meta"; color: Tema.textoSecundario }
    }
    MouseArea { id: z; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: m.pulsado() }
}
