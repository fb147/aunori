// SPDX-License-Identifier: GPL-3.0-or-later
// Ficha del editor (09 §2.3): una app del muelle o un elemento de la barra lateral, con (−) y
// flechas para ordenar. Con «app», su ícono; con «sigla», el cuadro de color del elemento; con
// «icono», un widget de Inicio (y «detalle», su tamaño: un clic o Espacio lo cambia).
// Teclado: Tab llega; ←/→ pasan a la vecina; Ctrl + ←/→ la mueven; Supr la quita.
import QtQuick
import Quickshell
import qs.comun

Item {
    id: f
    property string texto
    property string app
    property string sigla
    property color colorFicha: Tema.acento
    property string icono
    property string detalle
    property bool primero
    property bool ultimo
    property bool quiereFoco: false        // tras moverla o quitar la vecina, el foco vuelve aquí (una vez)
    signal tomoFoco()
    signal quitar()
    signal mover(int d)
    signal tamano()
    activeFocusOnTab: true
    onQuiereFocoChanged: if (quiereFoco) { forceActiveFocus(); tomoFoco() }
    Component.onCompleted: if (quiereFoco) { forceActiveFocus(); tomoFoco() }
    Keys.onPressed: ev => {
        const ctrl = ev.modifiers & Qt.ControlModifier
        if (ev.key === Qt.Key_Delete) { f.quitar(); ev.accepted = true }
        else if (ctrl && ev.key === Qt.Key_Left && !f.primero) { f.mover(-1); ev.accepted = true }
        else if (ctrl && ev.key === Qt.Key_Right && !f.ultimo) { f.mover(1); ev.accepted = true }
        else if (!ctrl && (ev.key === Qt.Key_Left || ev.key === Qt.Key_Right)) {
            const nx = f.nextItemInFocusChain(ev.key === Qt.Key_Right)
            if (nx) nx.forceActiveFocus(Qt.TabFocusReason)
            ev.accepted = true
        }
        else if (f.detalle !== "" && (ev.key === Qt.Key_Space || ev.key === Qt.Key_Return || ev.key === Qt.Key_Enter)) { f.tamano(); ev.accepted = true }
    }
    width: Tema.ancho(96); height: Tema.ancho(132)   // crecen con el texto grande de Accesibilidad
    readonly property bool encima: z.containsMouse || zq.containsMouse || za.containsMouse || zd.containsMouse

    Rectangle {
        id: cara
        anchors.horizontalCenter: parent.horizontalCenter
        y: 10; width: 60; height: 60; radius: 18
        color: Tema.alfa(Tema.tinte, f.encima ? 0.13 : 0.08)
        Behavior on color { MovColor { clave: "hover" } }
        border.width: 1; border.color: Tema.alfa(Tema.tinte, f.encima ? 0.28 : 0.16)
        Behavior on border.color { MovColor { clave: "hover" } }
        scale: z.pressed ? 0.94 : (f.encima ? 1.04 : 1)
        Behavior on scale { Mov { clave: z.pressed ? "pulsar" : "hover"; curvaNombre: z.pressed ? "calma" : "rebote" } }
        Image {
            visible: f.app !== ""
            anchors.centerIn: parent; width: 42; height: 42; sourceSize: Qt.size(84, 84)
            source: f.app ? Quickshell.iconPath((DesktopEntries.byId(f.app) || DesktopEntries.heuristicLookup(f.app) || { icon: f.app }).icon, "application-x-executable") : ""
        }
        Icono { visible: f.icono !== ""; anchors.centerIn: parent; nombre: f.icono; lado: 28; resplandor: true }
        Rectangle {
            visible: f.app === "" && f.icono === ""
            anchors.fill: parent; radius: 18
            gradient: Gradient {
                GradientStop { position: 0; color: Tema.mezcla(f.colorFicha, Tema.blanco, 0.3 * Tema.luz) }
                GradientStop { position: 1; color: Tema.mezcla(f.colorFicha, Tema.fondo, 0.25) }
            }
            Texto { anchors.centerIn: parent; text: f.sigla; estilo: "control"; font.weight: 700; color: Tema.blanco }
        }
        MouseArea { id: z; anchors.fill: parent; hoverEnabled: true; cursorShape: f.detalle ? Qt.PointingHandCursor : Qt.ArrowCursor
                    onClicked: if (f.detalle) f.tamano() }
        AnilloFoco { radio: 18; mostrar: f.activeFocus; z: 10 }
    }
    Rectangle {   // (−)
        x: cara.x - 8; y: cara.y - 8
        width: 22; height: 22; radius: 11
        color: Tema.error
        border.width: 1; border.color: Tema.alfa(Tema.blanco, 0.35)
        scale: zq.pressed ? 0.90 : (zq.containsMouse ? 1.10 : 1)
        Behavior on scale { Mov { clave: zq.pressed ? "pulsar" : "hover"; curvaNombre: zq.pressed ? "calma" : "rebote" } }
        Icono { anchors.centerIn: parent; nombre: "menos"; lado: 11; color: Tema.blanco }
        MouseArea { id: zq; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: f.quitar() }
    }
    Texto { id: nombreFicha; anchors { horizontalCenter: parent.horizontalCenter; top: cara.bottom; topMargin: 6 }
            width: parent.width; horizontalAlignment: Text.AlignHCenter; elide: Text.ElideRight
            wrapMode: Text.WrapAtWordBoundaryOrAnywhere; maximumLineCount: f.detalle === "" ? 2 : 1; lineHeight: 0.9
            text: f.texto; estilo: "meta"; color: Tema.texto }
    Texto { visible: f.detalle !== ""; anchors { horizontalCenter: parent.horizontalCenter; top: nombreFicha.bottom }
            text: f.detalle; estilo: "meta"; color: Tema.textoTenue }
    Row {
        anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom }
        spacing: 6
        opacity: f.encima || f.activeFocus ? 1 : 0.35
        Behavior on opacity { Mov { clave: "hover" } }
        Item { width: 26; height: 22; opacity: f.primero ? 0.25 : 1
               scale: za.pressed ? 0.88 : (za.containsMouse ? 1.10 : 1)
               Behavior on scale { Mov { clave: za.pressed ? "pulsar" : "hover"; curvaNombre: za.pressed ? "calma" : "rebote" } }
               Icono { anchors.centerIn: parent; nombre: "atras"; lado: 13 }
               MouseArea { id: za; anchors.fill: parent; hoverEnabled: true; enabled: !f.primero; cursorShape: Qt.PointingHandCursor; onClicked: f.mover(-1) } }
        Item { width: 26; height: 22; opacity: f.ultimo ? 0.25 : 1
               scale: zd.pressed ? 0.88 : (zd.containsMouse ? 1.10 : 1)
               Behavior on scale { Mov { clave: zd.pressed ? "pulsar" : "hover"; curvaNombre: zd.pressed ? "calma" : "rebote" } }
               Icono { anchors.centerIn: parent; nombre: "adelante"; lado: 13 }
               MouseArea { id: zd; anchors.fill: parent; hoverEnabled: true; enabled: !f.ultimo; cursorShape: Qt.PointingHandCursor; onClicked: f.mover(1) } }
    }
}
