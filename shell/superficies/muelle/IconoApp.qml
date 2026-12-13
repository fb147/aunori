// SPDX-License-Identifier: GPL-3.0-or-later
// Una app del muelle (05 §8): crece con la lupa (la calcula el muelle: coseno, radio 140, hasta
// 138 %), etiqueta de vidrio encima, y un punto por ventana abierta (hasta 3). Clic: abrir aquí o
// enfocar (el mismo atajo del rol); clic medio: otra ventana. «carpeta»: la del elemento activo.
// La imagen es siempre de 44 y se escala en la gráfica; se decodifica a 44 × la densidad de la pantalla
// (88 px en escala 2.0) y sin mipmap: así queda píxel a píxel en reposo, en 1.6, 2.0 o cualquier escala;
// al pulsar se hunde a 0.88 y al abrir da un salto corto.
import QtQuick
import QtQuick.Window
import Quickshell
import Quickshell.Hyprland
import Quickshell.Widgets
import qs.comun

Item {
    id: a
    property string app
    property string nombre
    property string idAtajo
    property bool carpeta: false
    property var juego: null                // un juego del entorno Juegos
    property real escala: 1                 // la lupa, del muelle
    readonly property int pixeles: Math.round(44 * (Screen.devicePixelRatio > 0 ? Screen.devicePixelRatio : 1))

    readonly property var entrada: Estado.entrada(app)
    readonly property string clase: app.split(" ")[0].toLowerCase()
    readonly property int ventanas: {
        if (carpeta || juego || !app) return 0
        let n = 0
        const ts = Hyprland.toplevels.values
        for (let i = 0; i < ts.length; i++) {
            const o = ts[i].lastIpcObject || {}
            const c = (o.class || "").toLowerCase()
            if (c === clase || c.indexOf(clase) >= 0 || (entrada && c === (entrada.startupClass || "").toLowerCase())) n++
        }
        return n
    }
    width: 44 * escala; height: 44 * escala

    property real hundido: zona.pressed ? 0.88 : 1
    Behavior on hundido { Mov { clave: "pulsar" } }
    ClippingRectangle {   // las carátulas de juegos llevan esquinas; los íconos, no
        id: imagen
        width: 44; height: 44
        anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom }
        radius: a.juego ? 10 : 0
        color: "transparent"
        transformOrigin: Item.Bottom
        scale: a.escala * a.hundido
        transform: Translate { id: salto; y: 0 }
        Image {
            anchors.fill: parent
            source: a.juego ? Estado.iconoJuego(a.juego)
                  : a.carpeta ? Quickshell.iconPath("folder-documents", "folder")
                             : Quickshell.iconPath(a.entrada ? a.entrada.icon : a.clase, "application-x-executable")
            sourceSize: Qt.size(a.pixeles, a.pixeles)
            fillMode: a.juego ? Image.PreserveAspectCrop : Image.PreserveAspectFit
            smooth: true
            asynchronous: true
        }
    }
    SequentialAnimation {
        id: brinco
        Mov { target: salto; property: "y"; to: -10; clave: "capas"; curvaNombre: "sale" }
        Mov { target: salto; property: "y"; to: 0; clave: "paneles"; curvaNombre: "entra" }
    }
    Row {
        anchors { horizontalCenter: parent.horizontalCenter; top: parent.bottom; topMargin: 2 }
        spacing: 3
        Repeater {
            model: Math.min(3, a.ventanas)
            Rectangle { width: 4; height: 4; radius: 2; color: Tema.acento }
        }
    }
    // etiqueta de vidrio con el puntero: sube 6 px y crece de 0.9 a 1 mientras aparece
    Rectangle {
        id: etiqueta
        readonly property bool ver: zona.containsMouse || a.elegidaTeclado
        anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.top; bottomMargin: 6 }
        width: et.implicitWidth + 16; height: 24; radius: 12
        color: Tema.alfa(Tema.vidrioElevado, 0.95)
        border.width: 1; border.color: Tema.alfa(Tema.bordeVidrio, 0.6)
        opacity: ver ? 1 : 0
        visible: opacity > 0.01
        scale: ver ? 1 : 0.9
        transformOrigin: Item.Bottom
        transform: Translate { y: etiqueta.ver ? 0 : 6; Behavior on y { Mov { clave: "hover"; curvaNombre: "entra" } } }
        Behavior on opacity { Mov { clave: "hover"; curvaNombre: "entra" } }
        Behavior on scale { Mov { clave: "hover"; curvaNombre: "entra" } }
        Rectangle {   // filo especular
            x: 12; y: 0; width: parent.width - 24; height: 1
            gradient: Gradient { orientation: Gradient.Horizontal
                GradientStop { position: 0; color: "transparent" }
                GradientStop { position: 0.5; color: Tema.alfa(Tema.especular, 0.35) }
                GradientStop { position: 1; color: "transparent" } }
        }
        Texto { id: et; anchors.centerIn: parent; text: a.nombre; estilo: "meta"; color: Tema.textoFuerte }
    }
    property var tienda: null   // un lanzador de Juegos: abre su tienda como su elemento
    signal menuPedido()
    // lo mismo que un clic (también con el teclado, Super + W e Intro)
    function activar() {
        if (!Tema.reducido) brinco.restart()
        if (a.juego) Estado.jugar(a.juego)
        else if (a.tienda) { if ((a.tienda.elementos || []).length) Estado.irA(a.tienda.elementos[0]); else Estado.abrir(a.tienda.lanzar) }
        else if (a.carpeta) Estado.orden(["elemento", "carpeta"])
        else if (!a.idAtajo) Estado.abrir(a.app)
        else Estado.atajo(a.idAtajo)
    }
    property bool elegidaTeclado: false
    MouseArea {
        id: zona
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        acceptedButtons: Qt.LeftButton | Qt.MiddleButton | Qt.RightButton
        onClicked: ev => {
            if (ev.button === Qt.RightButton) { a.menuPedido(); return }
            if (ev.button === Qt.MiddleButton && !a.carpeta && !a.juego && !a.tienda) Estado.nueva(a.app); else a.activar()
        }
    }
}
