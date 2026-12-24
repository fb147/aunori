// SPDX-License-Identifier: GPL-3.0-or-later
// Lo que va dentro de un panel, un formulario o una tarjeta cuando puede no caber: se desplaza, el borde donde hay más se
// desvanece, y lo que toma el foco (con el teclado, o un campo que se abre abajo) queda a la vista. Se pone a «aire» de
// las orillas del vidrio y recorta un poco más afuera que su contenido: la luz de un botón en la orilla sale entera.
import QtQuick
import qs.comun

Item {
    id: h
    default property alias contenido: dentro.data
    property real aire: 20
    readonly property real _luz: Math.min(14, aire)
    readonly property alias hoja: hoja
    readonly property real alto: dentro.childrenRect.height         // de lo de dentro, sin el aire
    anchors { fill: parent; margins: aire - _luz; topMargin: aire }
    Flickable {
        id: hoja
        anchors.fill: parent
        contentHeight: h.alto + h._luz
        clip: true; boundsBehavior: Flickable.StopAtBounds
        layer.enabled: mascara.activa
        layer.effect: Desvanece { maskSource: mascara }
        Item { id: dentro; x: h._luz; width: hoja.width - 2 * h._luz; height: childrenRect.height }
        readonly property Item foco: Window.activeFocusItem
        onFocoChanged: asoma.restart()
        // un instante después: lo que se abre abajo ya tiene su sitio
        Timer { id: asoma; interval: 90; onTriggered: hoja.asomar(hoja.foco) }
        function asomar(it) {
            let p = it
            while (p && p !== dentro) p = p.parent
            if (!p || it.height > height) return
            const y = it.mapToItem(contentItem, 0, 0).y, aire = 24, tope = Math.max(0, contentHeight - height)
            const a = y - aire < contentY ? y - aire : y + it.height + aire * 2 > contentY + height ? y + it.height + aire * 2 - height : contentY
            if (Math.abs(a - contentY) > 1) { sube.to = Math.max(0, Math.min(tope, a)); sube.restart() }
        }
        Mov { id: sube; target: hoja; property: "contentY"; clave: "paneles"; curvaNombre: "calma" }
        onMovementStarted: sube.stop()
        Rueda { onEmpieza: sube.stop() }
    }
    MascaraBordes { id: mascara; hoja: hoja; anchors.fill: parent; abajoPx: 46 }
}
