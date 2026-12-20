// SPDX-License-Identifier: GPL-3.0-or-later
// Una tarjeta de «¿Qué haremos hoy?» (05 §19): un entorno (o Libre) en vidrio, con su ícono en un
// círculo de su color, su nombre y sus elementos. Entra en cascada (sube 14 px, de 0.98 a 1); al
// abrir su menú sube 9 px y crece a 1.04 mientras las demás se apagan. La lupa (como la del muelle)
// y la inclinación las pone Hoy cada cuadro en lupaS, lupaY, giroX y giroY.
import QtQuick
import qs.comun

Item {
    id: t
    property var entorno: null              // null: Escritorio libre
    property string subtitulo: ""
    property bool foco: false
    property bool elegida: false
    property bool apagada: false
    property bool ultimo: false
    property real aparecer: 0               // 0 → 1 al llegar (lo anima Hoy, en cascada)
    property real lupaS: 1; property real lupaY: 0; property real giroX: 0; property real giroY: 0
    readonly property bool sobre: zona.containsMouse
    readonly property real px: zona.mouseX / Math.max(1, width)
    readonly property real py: zona.mouseY / Math.max(1, height)
    signal pulsada()
    signal encima()
    readonly property color color: !entorno ? Tema.mezcla(Tema.encabezado, Tema.textoSecundario, 0.55)
        : entorno.retomar ? Tema.acento
        : (entorno.color && entorno.color.indexOf("#") === 0 ? Qt.color(entorno.color) : Tema.elemento(entorno.color))

    implicitHeight: col.implicitHeight + 22 + 17
    // estados (elegida, apagada) con su tiempo; la entrada, con el suyo (Hoy anima «aparecer»)
    property real estY: elegida ? -9 : 0
    property real estS: elegida ? 1.04 : apagada ? 0.965 : 1
    property real estA: apagada ? 0.42 : 1
    Behavior on estY { NumberAnimation { duration: Llegada.ms("estado"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") } }
    Behavior on estS { NumberAnimation { duration: Llegada.ms("estado"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") } }
    Behavior on estA { NumberAnimation { duration: Llegada.ms("estado"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") } }
    opacity: aparecer * estA
    transform: [
        Rotation { origin.x: t.width / 2; origin.y: t.height / 2; axis { x: t.giroX; y: t.giroY; z: 0 }
                   angle: Math.hypot(t.giroX, t.giroY) }
        , Scale { origin.x: t.width / 2; origin.y: t.height / 2; xScale: s; yScale: s
                  readonly property real s: (0.98 + 0.02 * t.aparecer) * t.estS * t.lupaS }
        , Translate { y: (1 - t.aparecer) * 14 + t.estY + t.lupaY }
    ]

    Vidrio {
        id: vidrio
        anchors.fill: parent
        radio: Tema.radios.panel
        elevado: true
        flotante: true
    }
    // el borde en el color del entorno cuando tiene el foco
    Rectangle {
        anchors.fill: parent
        radius: Tema.radios.panel
        color: "transparent"
        border.width: 1
        border.color: Tema.alfa(Tema.mezcla(t.color, Tema.blanco, 0.22), t.foco ? 0.62 : 0)
        Behavior on border.color { ColorAnimation { duration: Tema.tiempo("hover"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") } }
    }
    Column {
        id: col
        anchors { left: parent.left; right: parent.right; top: parent.top; topMargin: 22; leftMargin: 14; rightMargin: 14 }
        spacing: 0
        Rectangle {
            anchors.horizontalCenter: parent.horizontalCenter
            width: t.width < 150 ? 48 : 58; height: width; radius: width / 2
            scale: t.foco ? 1.04 : 1
            Behavior on scale { NumberAnimation { duration: Tema.tiempo("hover"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") } }
            gradient: Gradient {
                GradientStop { position: 0; color: Tema.mezcla(t.color, Tema.blanco, 0.42) }
                GradientStop { position: 0.55; color: t.color }
                GradientStop { position: 1; color: Tema.mezcla(t.color, Tema.velo, 0.3) }
            }
            border.width: 1
            border.color: Tema.alfa(Tema.blanco, 0.22)
            Icono { anchors.centerIn: parent; nombre: t.entorno ? (t.entorno.icono || "casa") : "ventana"; lado: Math.round(parent.width * 0.5); color: Tema.blanco }
        }
        Item { width: 1; height: 14 }
        Texto {
            width: parent.width; horizontalAlignment: Text.AlignHCenter; elide: Text.ElideRight
            estilo: "titulo_panel"; color: Tema.textoVivo
            text: t.entorno ? t.entorno.nombre : Idioma.t("Escritorio libre")
        }
        Item { width: 1; height: 4 }
        Texto {
            width: parent.width; horizontalAlignment: Text.AlignHCenter; elide: Text.ElideRight
            estilo: "meta"; color: Tema.textoSecundario
            text: t.subtitulo
        }
    }
    // «Último»: sobre el borde de arriba
    Rectangle {
        visible: t.ultimo
        anchors { horizontalCenter: parent.horizontalCenter; verticalCenter: parent.top }
        width: marca.implicitWidth + 18; height: marca.implicitHeight + 4; radius: height / 2
        color: Tema.alfa(Tema.vidrioElevado, 0.92)
        border.width: 1; border.color: Tema.alfa(Tema.bordeVidrio, 0.5)
        Texto { id: marca; anchors.centerIn: parent; estilo: "tecla"; font.capitalization: Font.AllUppercase; font.letterSpacing: 0.5
                color: Tema.brilloFin; text: (t.entorno && t.entorno.retomar) ? Idioma.t("Guardada") : Idioma.t("Último") }
    }
    MouseArea {
        id: zona
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onEntered: t.encima()
        onClicked: t.pulsada()
    }
}
