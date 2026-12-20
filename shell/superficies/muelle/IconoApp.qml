// SPDX-License-Identifier: GPL-3.0-or-later
// Una app del muelle (05 §8): crece con la lupa (la calcula el muelle: coseno, radio 140, hasta
// 138 %), etiqueta de vidrio encima, y un punto por ventana abierta (hasta 3). Clic: abrir aquí o
// enfocar (el mismo atajo del rol); clic medio: otra ventana. «carpeta»: la del elemento activo.
// La imagen es siempre de 44 y se escala en la gráfica; se decodifica a un múltiplo potencia de dos
// (176 = 44 × 4, o 352 si DPR > 2) con mipmap: así QIcon siempre elige el ícono de 128/256 px (nunca
// uno de 32 px estirado), el mipmap cae exacto en 44 y 88 px, y no pierde nitidez con la lupa al 138 %
// ni en escalas fraccionarias como 1.6. Solo las carátulas de juegos usan capa para redondear esquinas.
// Al pulsar se hunde a 0.88 y al abrir da un salto corto.
import QtQuick
import QtQuick.Effects
import QtQuick.Window
import Quickshell
import Quickshell.Hyprland
import qs.comun

Item {
    id: a
    property string pantalla: ""
    property string app
    property string nombre
    property string idAtajo
    property bool carpeta: false
    property var juego: null                // un juego del entorno Juegos
    property real escala: 1                 // la lupa, del muelle
    readonly property int pixeles: 44 * (Screen.devicePixelRatio > 2 ? 8 : 4)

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
    Behavior on hundido { Mov { clave: "pulsar"; curvaNombre: zona.pressed ? "calma" : (Tema.modoSereno ? "suave" : "calma") } }
    readonly property real flote: Tema.modoSereno ? -(a.escala - 1) * 16 : 0
    Rectangle {   // máscara redondeada solo para carátulas de juegos (sin FBO en los íconos normales)
        id: mascara
        width: 44; height: 44; radius: 10
        color: Tema.blanco
        visible: false
        layer.enabled: !!a.juego
        layer.smooth: true
        layer.mipmap: true
        layer.textureSize: Qt.size(a.pixeles, a.pixeles)
    }
    Image {
        id: imagen
        width: 44; height: 44
        anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom }
        transformOrigin: Item.Bottom
        scale: a.escala * a.hundido
        transform: [
            Translate { id: salto; y: 0 },
            Translate { y: a.flote; Behavior on y { Mov { clave: "lupa"; curvaNombre: "calma" } } }
        ]
        source: a.juego ? Estado.iconoJuego(a.juego)
              : a.carpeta ? Quickshell.iconPath("folder-documents", "folder")
                         : Quickshell.iconPath(a.entrada ? a.entrada.icon : a.clase, "application-x-executable")
        sourceSize: Qt.size(a.pixeles, a.pixeles)
        fillMode: a.juego ? Image.PreserveAspectCrop : Image.PreserveAspectFit
        clip: !!a.juego
        smooth: true
        mipmap: true
        asynchronous: true
        layer.enabled: !!a.juego
        layer.smooth: true
        layer.mipmap: true
        layer.textureSize: Qt.size(a.pixeles, a.pixeles)
        layer.effect: MultiEffect {
            maskEnabled: true
            maskSource: mascara
            maskThresholdMin: 0.5
            maskSpreadAtMin: 1.0
        }
    }
    // Una sola onda circular serena + salto breve al abrir (nunca se queda animando después)
    Rectangle {
        id: ondaApp
        anchors.centerIn: imagen
        width: 44; height: 44; radius: 22
        color: Tema.alfa(Tema.brilloFin, 0.20)
        border.width: 1.5; border.color: Tema.alfa(Tema.brilloFin, 0.78)
        opacity: 0; visible: opacity > 0.01
    }
    ParallelAnimation {
        id: ondaAppAnim
        NumberAnimation { target: ondaApp; property: "scale"; from: 0.75; to: 1.75; duration: Tema.tiempo("onda"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
        NumberAnimation { target: ondaApp; property: "opacity"; from: 0.85; to: 0; duration: Tema.tiempo("onda"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
    }
    SequentialAnimation {
        id: brinco
        NumberAnimation { target: salto; property: "y"; to: -10; duration: Tema.tiempo("golpe"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
        NumberAnimation { target: salto; property: "y"; to: 0; duration: Tema.tiempo("brinco_vuelve"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
    }
    Row {
        anchors { horizontalCenter: parent.horizontalCenter; top: parent.bottom; topMargin: 2 }
        spacing: 3
        Repeater {
            model: Math.min(3, a.ventanas)
            Rectangle {
                width: Tema.modoSereno ? 7 : 4; height: 4; radius: 2
                color: Tema.modoSereno ? Tema.enlace : Tema.acento
            }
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
    function pulsoLanzar() {
        if (Tema.reducido) return
        brinco.restart()
        if (Tema.conEfectos) ondaAppAnim.restart()
    }
    function _enPantalla(lua) {
        const pref = a.pantalla ? "hl.dispatch(hl.dsp.focus({ monitor = " + JSON.stringify(a.pantalla) + " })); " : ""
        Estado.hypr(pref + lua)
    }
    function activar() {
        pulsoLanzar()
        if (a.juego) { if (a.pantalla) Estado.hypr("hl.dispatch(hl.dsp.focus({ monitor = " + JSON.stringify(a.pantalla) + " }))"); Estado.jugar(a.juego) }
        else if (a.tienda) { if ((a.tienda.elementos || []).length) Estado.irA(a.tienda.elementos[0], a.pantalla); else _enPantalla("AUNORI.atajos.abrir(" + JSON.stringify(a.tienda.lanzar) + ")") }
        else if (a.carpeta) { if (a.pantalla) Estado.hypr("hl.dispatch(hl.dsp.focus({ monitor = " + JSON.stringify(a.pantalla) + " }))"); Estado.orden(["elemento", "carpeta"]) }
        else if (!a.idAtajo) _enPantalla("AUNORI.atajos.abrir(" + JSON.stringify(a.app) + ")")
        else _enPantalla("AUNORI.atajos.correr(" + JSON.stringify(a.idAtajo) + ")")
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
            if (ev.button === Qt.MiddleButton && !a.carpeta && !a.juego && !a.tienda) { a.pulsoLanzar(); a._enPantalla("AUNORI.atajos.nueva(" + JSON.stringify(a.app) + ")") } else a.activar()
        }
    }
}
