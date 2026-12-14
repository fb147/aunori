// SPDX-License-Identifier: GPL-3.0-or-later
// Pista de primer uso: un globo de vidrio junto a una pieza, con una flecha hacia ella,
// lo que hace en una frase y «Entendido». Sale la primera vez que la pieza está a la vista (con un
// respiro de 1.2 s) y no vuelve después de cerrarla. Late tres veces para que se note, y se calma.
import QtQuick
import Quickshell
import qs.comun

PopupWindow {
    id: p
    property string clave
    property Item cerca: null
    property bool cuando: true                 // además: la pieza está a la vista
    property string titulo
    property string texto
    property string lado: "derecha"            // derecha · arriba
    property bool listo: false
    readonly property bool debe: !!cerca && cuando && Estado.pistaPendiente(clave)
    onDebeChanged: debe ? respiro.restart() : soltar()
    function soltar() { respiro.stop(); listo = false; if (Estado.pistaTurno === clave) Estado.pistaTurno = "" }
    // espera su turno: si otra pista está a la vista, vuelve a intentar
    Timer { id: respiro; interval: 1200; repeat: true
            onTriggered: { if (!p.debe) { stop(); return } if (Estado.pistaTurno === "" || Estado.pistaTurno === p.clave) { Estado.pistaTurno = p.clave; p.listo = true; stop() } } }
    visible: listo && debe && Estado.pistaTurno === clave
    // por si un clic no le llega (los PopupWindow de una capa no siempre lo reciben):
    // a los 15 s a la vista se da por leída y no vuelve
    Timer { running: p.visible; interval: 15000; onTriggered: Estado.pistaVista(p.clave) }
    anchor.item: cerca
    anchor.rect.x: lado === "derecha" ? (cerca ? cerca.width + 14 : 0) : (cerca ? (cerca.width - implicitWidth) / 2 : 0)
    anchor.rect.y: lado === "derecha" ? (cerca ? Math.max(0, (cerca.height - implicitHeight) / 2) : 0) : -implicitHeight - 14
    implicitWidth: 300; implicitHeight: cont.implicitHeight + 28 + 10
    color: "transparent"

    Item {
        id: globo
        anchors.fill: parent
        opacity: 0; scale: 0.94
        states: State { when: p.visible; PropertyChanges { globo.opacity: 1; globo.scale: 1 } }
        transitions: Transition { NumberAnimation { properties: "opacity,scale"; duration: Tema.tiempo("paneles"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") } }
        Rectangle {   // la flecha hacia la pieza
            width: 14; height: 14; rotation: 45
            x: p.lado === "derecha" ? 3 : parent.width / 2 - 7
            y: p.lado === "derecha" ? Math.min(parent.height / 2, 30) - 7 : parent.height - 10 - 14
            color: Tema.vidrioElevado; border.width: 1; border.color: Tema.alfa(Tema.acento2, 0.6)
        }
        Rectangle {
            x: p.lado === "derecha" ? 10 : 0; width: parent.width - (p.lado === "derecha" ? 10 : 0)
            height: parent.height - (p.lado === "derecha" ? 0 : 10); radius: 18
            gradient: Gradient {
                GradientStop { position: 0; color: Tema.mezcla(Tema.vidrioElevado, Tema.acento, 0.14) }
                GradientStop { position: 1; color: Tema.vidrioElevado }
            }
            border.width: 1; border.color: Tema.alfa(Tema.acento2, 0.6)
            Rectangle {   // el halo que late
                id: halo
                anchors.fill: parent; anchors.margins: -1; radius: 19
                color: "transparent"; border.width: 2; border.color: Tema.acento2; opacity: 0
                SequentialAnimation on opacity { running: p.visible && Tema.nivel !== "ninguno" && !Tema.reducido; loops: 3   // se nota y se calma: 0 % en reposo
                    NumberAnimation { to: 0.55; duration: Tema.tiempo("anillo") / 2; easing.type: Easing.InOutQuad }
                    NumberAnimation { to: 0; duration: Tema.tiempo("anillo") / 2; easing.type: Easing.InOutQuad }
                    PauseAnimation { duration: Tema.tiempo("anillo_pausa") } }
            }
            Column {
                id: cont
                x: 14; y: 14; width: parent.width - 28; spacing: 8
                Texto { width: parent.width; text: p.titulo; estilo: "control"; font.weight: 700; color: Tema.textoFuerte; wrapMode: Text.WordWrap }
                Texto { width: parent.width; text: p.texto; estilo: "meta"; color: Tema.texto; wrapMode: Text.WordWrap }
                Row { anchors.right: parent.right; spacing: 8
                    Boton { mini: true; tipo: "secundario"; texto: Idioma.t("Ver el recorrido"); onPulsado: { Estado.pistaVista(p.clave); Estado.recorrer() } }
                    Boton { mini: true; texto: Idioma.t("Entendido"); onPulsado: Estado.pistaVista(p.clave) } }
            }
        }
    }
}
