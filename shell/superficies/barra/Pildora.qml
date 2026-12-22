// SPDX-License-Identifier: GPL-3.0-or-later
// Lo que baja de la isla (05 §2.2), en su propia ventana (dentro de la barra quedaba recortado bajo su borde):
// - píldora breve («Copiado»): se queda lo que tarda en leerse y se va sola;
// - modo del teclado («Cambiar el tamaño…»): mientras dura, para saber por qué las flechas hacen otra cosa;
// - oferta, al copiar un enlace, una fecha o una dirección: con su ícono; un clic la hace, ignorarla no hace nada.
import QtQuick
import Quickshell
import qs.comun

PopupWindow {
    id: v
    required property Item isla
    required property string pantalla       // solo en la pantalla donde estás, como el indicador de volumen
    readonly property string modo: Estado.modoTeclado === "aunori-redimensionar" && Estado.pantallaFoco === pantalla ? Idioma.t("Cambiar el tamaño con las flechas · Intro para terminar") : ""
    property var dato: ({ texto: "" })
    readonly property bool oferta: modo === "" && typeof dato.hacer === "function"
    anchor.item: isla
    anchor.rect.x: (isla.width - width) / 2
    anchor.rect.y: isla.height + 6
    implicitWidth: p.width; implicitHeight: p.height
    visible: p.opacity > 0.01
    color: "transparent"

    function ver() { sale.stop(); entra.restart(); if (modo === "") queda.restart(); else queda.stop() }
    onModoChanged: if (modo !== "") ver(); else { entra.stop(); sale.restart() }
    Connections {
        target: Estado
        function onPildoraDatoChanged() {
            const d = Estado.pildoraDato
            if (d && d.pantalla === v.pantalla) { v.dato = d; if (v.modo === "") v.ver() }
            else if (v.modo === "" && queda.running) { queda.stop(); sale.restart() }      // el siguiente mensaje salió en otra pantalla
        }
    }
    // una frase larga necesita más tiempo; con el puntero encima, espera
    Timer { id: queda; interval: v.dato.dura || Math.max(Tema.espera("isla_muestra"), v.dato.texto.length * Tema.espera("isla_letra"))
            running: false; onTriggered: if (!zona.containsMouse) sale.restart(); else restart() }

    Rectangle {
        id: p
        width: fila.implicitWidth + 28; height: 28; radius: 14; clip: true
        gradient: Gradient { orientation: Gradient.Horizontal
            GradientStop { position: 0; color: Tema.acento } GradientStop { position: 1; color: Tema.acento2 } }
        // baja apenas desde la isla y se aclara; se va subiendo un poco y desvaneciéndose (sin anillos)
        opacity: 0; scale: 0.86
        transform: Translate { id: baja; y: -10 }
        Rectangle {   // filo de luz arriba, como las cintas del fondo
            x: 12; y: 0; width: Math.max(0, parent.width - 24); height: 1
            gradient: Gradient { orientation: Gradient.Horizontal
                GradientStop { position: 0; color: "transparent" }
                GradientStop { position: 0.5; color: Tema.alfa(Tema.blanco, 0.45 * Tema.luz) }
                GradientStop { position: 1; color: "transparent" } }
        }
        Rectangle { anchors.fill: parent; radius: parent.radius; color: Tema.alfa(Tema.blanco, v.oferta && zona.containsMouse ? 0.14 : 0)
                    Behavior on color { MovColor { clave: "hover" } } }
        Row {
            id: fila
            anchors.centerIn: parent; spacing: 7
            Icono { visible: v.oferta && !!v.dato.icono; nombre: v.dato.icono || "adelante"; lado: 15; color: Tema.sobreAcento; anchors.verticalCenter: parent.verticalCenter }
            Texto { text: v.modo || v.dato.texto; estilo: "control"; font.weight: 700; color: Tema.sobreAcento; anchors.verticalCenter: parent.verticalCenter }
        }
        MouseArea {
            id: zona
            anchors.fill: parent; hoverEnabled: true; enabled: v.oferta
            cursorShape: Qt.PointingHandCursor
            onClicked: { queda.stop(); sale.restart(); v.dato.hacer() }
        }
        ParallelAnimation {
            id: entra
            NumberAnimation { target: p; property: "opacity"; to: 1; duration: Tema.tiempo("pildora_entra"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
            NumberAnimation { target: p; property: "scale"; to: 1.0; duration: Tema.tiempo("pildora_entra"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("rebote") }
            NumberAnimation { target: baja; property: "y"; to: 0; duration: Tema.tiempo("pildora_entra"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("rebote") }
        }
        SequentialAnimation {
            id: sale
            ParallelAnimation {
                NumberAnimation { target: p; property: "opacity"; to: 0; duration: Tema.tiempo("pildora_sale"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("sale") }
                NumberAnimation { target: baja; property: "y"; to: -4; duration: Tema.tiempo("pildora_sale"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("sale") }
            }
            PropertyAction { target: p; property: "scale"; value: 0.86 }
            PropertyAction { target: baja; property: "y"; value: -10 }
        }
    }
}
