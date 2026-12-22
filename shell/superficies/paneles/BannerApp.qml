// SPDX-License-Identifier: GPL-3.0-or-later
// Las ventanas de una app del muelle (05 §8): sale al dejar el puntero en su ícono. Cada ventana en vivo, con su
// título y dónde está. Un clic va a ella, aunque esté en otro entorno; la × (o el clic medio) la cierra.
import QtQuick
import Quickshell
import Quickshell.Wayland
import qs.comun

Column {
    id: b
    property string app
    property string nombre
    property bool vivo: true
    property real cabe: 1200                 // lo ancho de la pantalla
    spacing: 12
    // las usadas hace menos, primero
    readonly property var ventanas: Abiertas.de(app).sort((x, y) => ((x.lastIpcObject || {}).focusHistoryID || 0) - ((y.lastIpcObject || {}).focusHistoryID || 0))
    readonly property bool muchas: ventanas.length > 8
    readonly property real celda: muchas ? 150 : 200
    readonly property real alto: Math.round(celda * 0.62)
    readonly property int columnas: Math.max(1, Math.min(ventanas.length, muchas ? 6 : 4, Math.floor((cabe - 60) / (celda + 12))))
    readonly property real ideal: Math.max(celda, columnas * celda + (columnas - 1) * 12)
    Component.onCompleted: Abiertas.alDia()
    // se cerró la última: ya no hay nada que mostrar
    Timer { running: b.vivo && b.ventanas.length === 0; interval: Tema.espera("hover_abrir"); onTriggered: Estado.quitarHover("app") }

    Column {
        width: b.width; spacing: 1
        Texto { width: parent.width; elide: Text.ElideRight; estilo: "titulo_panel"; color: Tema.textoFuerte; text: b.nombre }
        Texto { width: parent.width; elide: Text.ElideRight; estilo: "meta"; color: Tema.textoSecundario; text: Idioma.n(b.ventanas.length, "1 ventana", "{n} ventanas") }
    }
    Grid {
        columns: b.columnas; spacing: 12
        Repeater {
            model: ScriptModel { values: b.ventanas }
            Column {
                id: c
                required property var modelData
                readonly property var o: modelData.lastIpcObject || ({})
                readonly property var tam: o.size || [16, 10]
                readonly property real k: Math.min(b.celda / Math.max(1, tam[0]), b.alto / Math.max(1, tam[1]))
                width: b.celda; spacing: 6
                Rectangle {
                    width: b.celda; height: b.alto; radius: 12; clip: true
                    color: Tema.alfa(Tema.fondo, 0.55)
                    border.width: z.containsMouse ? 2 : 1
                    border.color: z.containsMouse ? Tema.acento2 : Tema.alfa(Tema.blanco, 0.14)
                    Behavior on border.color { MovColor { clave: "hover" } }
                    ScreencopyView {
                        anchors.centerIn: parent
                        width: c.tam[0] * c.k - 6; height: c.tam[1] * c.k - 6
                        captureSource: b.vivo ? c.modelData.wayland : null
                        live: b.vivo
                    }
                    MouseArea {
                        id: z
                        anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                        acceptedButtons: Qt.LeftButton | Qt.MiddleButton
                        onClicked: ev => {
                            if (ev.button === Qt.MiddleButton) { c.cerrar(); return }
                            Estado.quitarHover("app"); Estado.hypr("AUNORI.escritorios.ir_a_ventana('" + c.dir + "')")
                        }
                    }
                    Rectangle {   // cerrar esa ventana
                        anchors { top: parent.top; right: parent.right; margins: 6 }
                        width: 24; height: 24; radius: 12
                        visible: z.containsMouse || zx.containsMouse
                        color: Tema.alfa(Tema.vidrioElevado, zx.containsMouse ? 1 : 0.85)
                        border.width: 1; border.color: Tema.alfa(zx.containsMouse ? Tema.error : Tema.bordeVidrio, 0.7)
                        Icono { anchors.centerIn: parent; nombre: "cerrar"; lado: 11 }
                        MouseArea { id: zx; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: c.cerrar() }
                    }
                }
                readonly property string dir: { const a = String(modelData.address || ""); return a.startsWith("0x") ? a : "0x" + a }
                function cerrar() { Estado.hypr("hl.dispatch(hl.dsp.window.close({ window = 'address:" + dir + "' }))") }
                Column {
                    width: parent.width
                    Texto { width: parent.width; elide: Text.ElideRight; text: c.modelData.title || c.o.class || ""; estilo: "meta"; font.weight: 600; color: Tema.textoFuerte }
                    Texto { width: parent.width; elide: Text.ElideRight; text: Abiertas.lugar(c.modelData); estilo: "meta"; color: Tema.textoTenue; visible: text !== "" }
                }
            }
        }
    }
}
