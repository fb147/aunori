// SPDX-License-Identifier: GPL-3.0-or-later
// Lo que hay en un grupo de la barra (05 §2.4): su nombre y sus escritorios en miniatura, en vivo. Sale al
// dejar el puntero sobre el grupo; un clic en un escritorio va a él. Un grupo en punto también dice así cuál es.
import QtQuick
import Quickshell.Hyprland
import qs.comun
import qs.superficies.barra
import qs.superficies.vista

Column {
    id: b
    property var ventana                     // la pantalla (ShellScreen)
    property int posicion: -1
    property bool vivo: true
    spacing: 12
    Component.onCompleted: Abiertas.alDia()
    readonly property var mapa: Estado.pantalla(ventana ? ventana.name : "")
    readonly property var grupo: Medidas.lista(mapa.grupos).find(g => g.posicion === posicion) || null
    readonly property var el: posicion > 0 ? Estado.elementoEn(mapa.entorno || 1, posicion) : null
    readonly property var escritorios: grupo ? Medidas.lista(grupo.escritorios) : []
    readonly property var lugar: mapa.lugar || ({})
    readonly property int columnas: Math.max(1, Math.min(3, escritorios.length))
    readonly property real celda: 168
    readonly property real ideal: Math.max(200, columnas * celda + (columnas - 1) * 10 + 8)
    function idDe(n) { return Estado.id(mapa.indice || 0, mapa.entorno || 1, posicion, n) }
    readonly property int ventanas: escritorios.reduce((s, n) => { const w = Hyprland.workspaces.values.find(x => x.id === b.idDe(n)); return s + (w ? w.toplevels.values.length : 0) }, 0)

    Column {
        width: b.width; spacing: 1
        Texto { width: parent.width; elide: Text.ElideRight; estilo: "titulo_panel"; color: Tema.textoFuerte
                text: b.posicion === 0 ? Idioma.t("Libre") : b.el ? b.el.nombre : b.grupo ? String(b.grupo.sigla || "").toUpperCase() : "" }
        Texto { width: parent.width; elide: Text.ElideRight; estilo: "meta"; color: Tema.textoSecundario
                text: b.ventanas === 0 ? Idioma.t("Sin ventanas") : Idioma.n(b.ventanas, "1 ventana", "{n} ventanas") }
    }
    Grid {
        x: 4; columns: b.columnas; spacing: 10   // el que está a la vista crece un poco: que no se corte
        Repeater {
            model: b.escritorios
            Miniatura {
                id: mini
                required property int modelData
                idEscritorio: b.idDe(modelData); pantalla: b.ventana; vivo: b.vivo
                width: b.celda
                actual: zm.containsMouse || (b.lugar.posicion === b.posicion && b.lugar.tipo !== "inicio" && b.lugar.escritorio === modelData)
                Texto { anchors { left: parent.left; bottom: parent.bottom; margins: 7 }
                        text: mini.modelData === 0 ? Idioma.t("Inicio") : mini.modelData; estilo: "meta"; font.weight: 700; color: Tema.textoVivo }
                MouseArea { id: zm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                            onClicked: { Estado.quitarHover("grupo"); Estado.ir(mini.idEscritorio) } }
            }
        }
    }
}
