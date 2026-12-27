// SPDX-License-Identifier: GPL-3.0-or-later
// Banners de avisos (05 §5): arriba a la derecha, bajo la barra, 360 px, hasta 3 apilados. Se van
// solos a los 5 s (los críticos se quedan); con el puntero sobre cualquiera, el reloj de todos se
// detiene. Arrastrar a la derecha descarta; hacia arriba lo guarda en el centro sin descartarlo.
// Solo en la pantalla con el foco. La ventana la pone Banners o, en Modo lite, Colgadas (superficies/paneles).
import QtQuick
import Quickshell
import qs.comun

Item {
    id: c
    required property var pantalla           // la pantalla (ShellScreen)
    property bool turno: true                // ¿es esta ventana la que los lleva ahora?
    property bool enPasos: false             // en pocos cuadros contados (Banner)
    property point origen: Qt.point(0, 0)    // dónde empieza en la pantalla la ventana que los lleva
    readonly property bool aqui: turno && (Estado.pantallaFoco === pantalla.name || Quickshell.screens.length === 1)
    readonly property bool abierto: aqui && Avisos.banners.length > 0
    readonly property bool vivo: abierto || (aqui && chispas.children.length > 0)
    readonly property alias pila: pila
    // sitio alrededor para la sombra amplia (03 §5.1): sin él, se cortaba contra el borde de la ventana
    width: Tema.ancho(360) + pila.x + 22; height: Math.max(1, pila.y + c.alto + 38)
    readonly property real px: pantalla.width - width
    readonly property real py: 58 - pila.y
    x: px - origen.x; y: py - origen.y
    // al crecer, en seguida; al achicarse, cuando los de abajo terminaron de subir (si no, se cortaban)
    property real alto: pila.implicitHeight
    Connections { target: pila; function onImplicitHeightChanged() {
        if (pila.implicitHeight >= c.alto) { achicar.stop(); c.alto = pila.implicitHeight } else achicar.restart() } }
    Timer { id: achicar; interval: Tema.tiempo("avisos") * 2; onTriggered: c.alto = pila.implicitHeight }

    Particulas { id: chispas; anchors.fill: parent }
    Column {
        id: pila
        x: 28; y: 18
        spacing: 12
        // al llegar o irse uno, los demás se reacomodan deslizándose, sin saltar
        move: Transition { NumberAnimation { properties: "y"; duration: Tema.tiempo("avisos") * 1.6
                                             easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") } }
        Repeater {
            // por su id: al llegar o irse uno, los demás siguen siendo los mismos, con el tiempo que les quedaba
            model: ScriptModel { values: c.turno ? Avisos.banners : []; objectProp: "id" }
            Banner { required property var modelData; aviso: modelData; width: Tema.ancho(360)
                     pantalla: c.pantalla; ventana: Qt.point(c.px, c.py); enPasos: c.enPasos
                     onEstalla: (x, y) => chispas.rafaga(x + pila.x, y + pila.y + mapToItem(pila, 0, 0).y, 16, "gesto", 1, -0.2) }
        }
    }
}
