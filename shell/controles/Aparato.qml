// SPDX-License-Identifier: GPL-3.0-or-later
// Una fila para elegir por dónde suena o escucha el equipo (05 §4): su ícono, su nombre y, en el elegido, la
// palomita. Un clic lo pone; mientras el sistema lo confirma, el ícono late.
import QtQuick
import qs.comun

Rectangle {
    id: a
    property string icono
    property string imagen: ""             // el ícono de una app, en vez de uno de Aunori
    property string nombre
    property string detalle: ""
    property bool elegido: false
    property bool conMarca: true           // la palomita del elegido
    property bool pulsable: true           // sin nada que hacer, solo informa
    signal pulsado()
    property bool _pedido: false
    onElegidoChanged: _pedido = false
    Timer { id: olvido; interval: 6000; onTriggered: a._pedido = false }
    function pedir() { if (!pulsable || (elegido && conMarca)) return; if (conMarca) { _pedido = true; olvido.restart(); Avisos.sonar("toggle-click") }; pulsado() }

    width: parent ? parent.width : 300
    height: Math.max(44, textos.implicitHeight + 16); radius: 14
    color: Tema.alfa(a.elegido || a._pedido ? Tema.acento : Tema.tinte, a.elegido ? 0.16 : zona.containsMouse && a.pulsable ? 0.10 : 0.05)
    Behavior on color { MovColor { clave: "hover" } }
    activeFocusOnTab: pulsable
    Keys.onReturnPressed: { toque.tocar(); a.pedir() }
    Keys.onSpacePressed: { toque.tocar(); a.pedir() }
    AnilloFoco { radio: a.radius; mostrar: a.activeFocus; z: 10 }
    Toque { id: toque; pulsado: zona.pressed && a.pulsable; hundir: 0.98 }

    Icono {
        id: ic
        visible: a.imagen === ""; x: 13; anchors.verticalCenter: parent.verticalCenter; nombre: a.icono; lado: 18
        SequentialAnimation on scale {
            running: a._pedido && !Tema.reducido; loops: Animation.Infinite
            NumberAnimation { to: 1.10; duration: Tema.tiempo("anillo") / 2; easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
            NumberAnimation { to: 1.0; duration: Tema.tiempo("anillo") / 2; easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
            onRunningChanged: if (!running) ic.scale = 1
        }
    }
    IconoImagen { visible: a.imagen !== ""; x: 11; anchors.verticalCenter: parent.verticalCenter; implicitSize: 22; source: a.imagen }
    Column {
        id: textos
        x: 42; anchors.verticalCenter: parent.verticalCenter; width: parent.width - 42 - (marca.visible ? 40 : 14)
        Texto { width: parent.width; elide: Text.ElideRight; text: a.nombre; estilo: "control"; font.weight: a.elegido ? 700 : 500; color: Tema.textoFuerte }
        Texto { visible: text !== ""; width: parent.width; wrapMode: Text.WordWrap; text: a.detalle; estilo: "meta"; color: Tema.textoSecundario }
    }
    Icono { id: marca; visible: a.elegido && a.conMarca; nombre: "hecho"; lado: 16; anchors { right: parent.right; rightMargin: 14; verticalCenter: parent.verticalCenter } }
    MouseArea { id: zona; anchors.fill: parent; hoverEnabled: true; cursorShape: a.pulsable ? Qt.PointingHandCursor : Qt.ArrowCursor; onClicked: a.pedir() }
}
