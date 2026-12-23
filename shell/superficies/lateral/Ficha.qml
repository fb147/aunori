// SPDX-License-Identifier: GPL-3.0-or-later
// Ficha de 44 px de un elemento (03 §9.4): degradado a 160° de su color (más claro → el color → más
// oscuro), sigla blanca 700, filo de luz arriba; la activa con anillo de acento2. Un punto si su
// grupo está abierto; arriba, cuántos pendientes tiene (con acento si uno es para hoy) y, en clase, una línea abajo
// que se llena con ella. Con el puntero, su nombre a la derecha; con la barra desplegada, el nombre y lo que tiene
// cerca van junto a la ficha y toda la fila responde.
import QtQuick
import Quickshell
import Quickshell.Widgets
import qs.comun

Item {
    id: f
    property string sigla
    property string nombre
    property string tono
    property bool activa: false
    property bool abierta: false
    property bool elegida: false            // marcada con el teclado (Super + Alt + ↑/↓)
    property bool conNombre: false          // barra desplegada: el nombre al lado, sin globo
    property real ancho: 44
    property bool descansa: false           // de vacaciones (06 §6.3)
    property bool atenuada: false           // una tienda sin instalar: apagada y con «↓»
    property string imagen: ""              // un juego: su ícono en lugar de la sigla
    property string detalle: ""             // «Hoy a las 10:00 · 2 pendientes»
    property int cuenta: 0                  // pendientes de la semana
    property bool urgente: false            // uno es para hoy (o ya se pasó)
    property real avance: -1                // en clase: cuánto lleva, de 0 a 1
    signal pulsado()
    signal menuPedido()
    implicitWidth: conNombre ? ancho : 44; implicitHeight: 44
    Rectangle {   // la fila resaltada al pasar el puntero (desplegada)
        anchors.fill: parent; anchors.margins: -3; radius: 16
        visible: f.conNombre
        color: Tema.alfa(Tema.tinte, f.elegida ? 0.16 : zona.containsMouse ? 0.10 : 0)
        Behavior on color { MovColor { clave: "hover" } }
    }
    readonly property color base: Tema.elemento(tono)

    Onda {
        id: ondaF
        anchors.fill: undefined
        x: cara.x; y: cara.y; width: cara.width; height: cara.height
        recortar: false
        color: Tema.mezcla(f.base, Tema.blanco, 0.35)
    }
    Rectangle {   // anillo suave cuando es la activa
        anchors.centerIn: cara; width: 50; height: 50; radius: 17
        color: "transparent"
        border.width: 2; border.color: Tema.alfa(Tema.acento2, f.activa && Tema.conEfectos ? 0.35 : 0)
        Behavior on border.color { MovColor { clave: "hover" } }
    }
    Rectangle {
        id: cara
        width: 44; height: 44
        radius: 14
        rotation: 0
        gradient: Gradient {
            GradientStop { position: 0; color: Tema.mezcla(f.base, Tema.blanco, 0.30 * Tema.luz) }
            GradientStop { position: 0.55; color: f.base }
            GradientStop { position: 1; color: Tema.mezcla(f.base, Tema.fondo, 0.35) }
        }
        border.width: f.activa || f.elegida ? 2 : 1
        border.color: f.elegida ? Tema.textoFuerte : f.activa ? Tema.acento2 : Tema.alfa(Tema.blanco, 0.30)
        Behavior on border.color { MovColor { clave: "hover" } }
        scale: zona.pressed ? 0.94 : (zona.containsMouse || f.elegida ? 1.05 : 1)
        opacity: zona.containsMouse ? 1 : f.atenuada ? 0.45 : f.descansa ? 0.65 : 1
        Behavior on opacity { Mov { clave: "hover" } }
        Behavior on scale { Mov { clave: zona.pressed ? "pulsar" : "hover"; curvaNombre: "entra" } }
        Rectangle {   // filo especular superior
            x: 10; y: 1; width: parent.width - 20; height: 1
            gradient: Gradient { orientation: Gradient.Horizontal
                GradientStop { position: 0; color: "transparent" }
                GradientStop { position: 0.5; color: Tema.alfa(Tema.especular, (f.activa || zona.containsMouse) ? 0.55 * Tema.luz : 0.35 * Tema.luz) }
                GradientStop { position: 1; color: "transparent" }
            }
        }
        Texto { visible: !img.visible; anchors.centerIn: parent; text: f.sigla.slice(0, 3).toUpperCase(); estilo: "control"; font.weight: 700; color: Tema.blanco }
        IconoImagen { id: img; anchors.centerIn: parent; width: 30; height: 30
                    visible: f.imagen !== "" && status === Image.Ready
                    source: f.imagen ? Quickshell.iconPath(f.imagen, true) : "" }
        Rectangle {   // la clase en curso
            visible: f.avance >= 0
            anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: 5 }
            width: 26; height: 3; radius: 1.5; color: Tema.alfa(Tema.blanco, 0.30)
            Rectangle { width: Math.max(3, parent.width * Math.min(1, f.avance)); height: 3; radius: 1.5; color: Tema.blanco }
        }
    }
    Rectangle {   // sus pendientes de la semana
        visible: f.cuenta > 0 && !f.atenuada
        x: 44 - width + 5; y: -5
        width: Math.max(18, cuantos.implicitWidth + 9); height: 18; radius: 9
        color: f.urgente ? Tema.acento : Tema.vidrioElevado
        border.width: 1; border.color: f.urgente ? Tema.alfa(Tema.blanco, 0.45) : Tema.alfa(Tema.bordeVidrio, 0.8)
        Texto { id: cuantos; anchors.centerIn: parent; text: f.cuenta > 9 ? "9+" : f.cuenta; estilo: "meta"; font.weight: 700
                color: f.urgente ? Tema.sobreAcento : Tema.textoFuerte }
    }
    Rectangle {   // sin instalar: «↓» en la esquina
        visible: f.atenuada
        width: 18; height: 18; radius: 9
        x: 44 - 13; y: 44 - 13
        color: Tema.acento
        border.width: 1; border.color: Tema.alfa(Tema.blanco, 0.5)
        Texto { anchors.centerIn: parent; text: "↓"; estilo: "meta"; font.weight: 700; color: Tema.blanco }
    }
    Rectangle {   // su grupo está abierto
        visible: f.abierta && !f.activa
        width: 6; height: 6; radius: 3
        anchors { left: parent.left; leftMargin: -4; verticalCenter: parent.verticalCenter }
        color: Tema.acento2
    }
    Column {
        x: 56; anchors.verticalCenter: parent.verticalCenter; width: f.ancho - 60
        opacity: f.conNombre ? 1 : 0; visible: opacity > 0.01
        Behavior on opacity { Mov { clave: "hover" } }
        Texto { width: parent.width; text: f.nombre; elide: Text.ElideRight; estilo: "control"; font.weight: f.activa ? 700 : 500; color: Tema.textoFuerte }
        Texto { width: parent.width; visible: f.detalle !== ""; text: f.detalle; elide: Text.ElideRight; estilo: "meta"; color: Tema.textoSecundario }
    }
    PopupWindow {   // su nombre, a la derecha de la barra lateral
        id: tipV
        readonly property bool mostrarTip: zona.containsMouse && f.nombre !== "" && !f.conNombre
        visible: globo.opacity > 0.01
        anchor.item: f
        anchor.rect.x: f.width + 18
        anchor.rect.y: (f.height - implicitHeight) / 2
        implicitWidth: et.implicitWidth + 20; implicitHeight: 28
        color: "transparent"
        Rectangle {
            id: globo
            anchors.fill: parent; radius: 14
            opacity: parent.mostrarTip ? 1 : 0
            scale: parent.mostrarTip ? 1 : 0.88
            transformOrigin: Item.Left
            Behavior on opacity { Mov { clave: "hover" } }
            Behavior on scale { Mov { clave: tipV.mostrarTip ? "paneles" : "hover"; curvaNombre: tipV.mostrarTip ? "rebote" : "sale" } }
            color: Tema.alfa(Tema.vidrioElevado, 0.96)
            border.width: 1; border.color: Tema.alfa(Tema.bordeVidrio, 0.6)
            Rectangle {
                x: 8; y: 1; width: Math.max(0, parent.width - 16); height: 1
                gradient: Gradient { orientation: Gradient.Horizontal
                    GradientStop { position: 0; color: "transparent" }
                    GradientStop { position: 0.5; color: Tema.alfa(Tema.especular, 0.4 * Tema.luz) }
                    GradientStop { position: 1; color: "transparent" } }
            }
            Texto { id: et; anchors.centerIn: parent; text: f.nombre; estilo: "meta"; color: Tema.textoFuerte }
        }
    }
    MouseArea { id: zona; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                acceptedButtons: Qt.LeftButton | Qt.RightButton
                onClicked: ev => { if (ev.button === Qt.RightButton) f.menuPedido(); else { ondaF.lanzar(); f.pulsado() } } }
}
