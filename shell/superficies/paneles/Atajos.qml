// SPDX-License-Identifier: GPL-3.0-or-later
// Panel de Atajos (09 §5.1–§5.2): cabecera con el total, búsqueda sin acentos, filtros, secciones y
// teclas dibujadas. «+ Agregar» abre los cuatro pasos: qué hace, cuál, la combinación (capturada con
// Hyprland en un submapa sin atajos) y el nombre. Todo lo guarda el motor (`aunori atajos …`).
import QtQuick
import Quickshell
import qs.comun
import qs.controles
import "teclas.js" as Teclas

Column {
    id: p
    spacing: 12
    property string busca: ""
    property int filtro: 0               // Todos · Propuestos · Propios · Sistema
    property bool agregando: Estado.atajosAgregar
    property string capturandoId: ""
    property bool confirmarRestaurar: false
    Timer { id: desarmarRest; interval: 4000; onTriggered: p.confirmarRestaurar = false }
    onCapturandoIdChanged: Estado.hypr("AUNORI.atajos.captura(" + (capturandoId !== "" ? "true" : "false") + ")")
    onAgregandoChanged: if (agregando) capturandoId = ""
    Component.onCompleted: { if (Estado.atajosAgregar) { p.agregando = true; Estado.atajosAgregar = false } }
    Component.onDestruction: if (capturandoId !== "") Estado.hypr("AUNORI.atajos.captura(false)")

    readonly property var todos: Estado.atajos
    readonly property int propios: todos.filter(a => a.origen === "propio").length
    function sinAcentos(s) { return (s || "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase() }
    readonly property var visibles: {
        const q = sinAcentos(busca)
        const origen = ["", "propuesto", "propio", "sistema"][filtro]
        return todos.filter(a => (!origen || a.origen === origen)
            && (!q || sinAcentos(a.nombre + " " + (a.detalle || "") + " " + a.teclas).indexOf(q) >= 0))
    }
    readonly property var secciones: {
        const orden = [], por = {}
        visibles.forEach(a => {
            const s = a.origen === "propio" ? "Propios" : a.categoria
            if (!(s in por)) { por[s] = []; orden.push(s) }
            por[s].push(a)
        })
        orden.sort((x, y) => (x === "Propios" ? -2 : x === "Propuestos" ? -1 : 0) - (y === "Propios" ? -2 : y === "Propuestos" ? -1 : 0))
        return orden.map(s => ({ nombre: s, filas: por[s] }))
    }

    // ── Cabecera ──
    Row {
        width: parent.width
        Column {
            width: parent.width - mas.width - (restaurar.visible ? restaurar.width + 6 : 0) - 6
            Texto { text: "Atajos"; estilo: "titulo_panel"; color: Tema.textoFuerte }
            Texto { width: parent.width; wrapMode: Text.WordWrap   // angosto (escala 2.0, texto grande): en dos líneas, no cortado
                    text: p.todos.length + " en total · " + p.propios + (p.propios === 1 ? " propio" : " propios") + " · clic en las teclas para cambiarlas"
                    estilo: "meta"; color: Tema.textoSecundario }
        }
        Boton { id: restaurar; visible: !p.agregando; mini: true
                tipo: p.confirmarRestaurar ? "peligro" : "secundario"
                texto: p.confirmarRestaurar ? "¿Confirmar?" : "Restaurar"
                onPulsado: { if (p.confirmarRestaurar) { p.confirmarRestaurar = false; Estado.orden(["atajos", "restaurar"]) }
                             else { p.confirmarRestaurar = true; desarmarRest.restart() } } }
        Item { width: 6; height: 1; visible: !p.agregando }
        Boton { id: mas; mini: true; texto: p.agregando ? "Cancelar" : "+ Agregar"; tipo: p.agregando ? "secundario" : "principal"
                onPulsado: p.agregando = !p.agregando }
    }

    NuevoAtajo { visible: p.agregando; width: parent.width; onListo: p.agregando = false }

    Campo { visible: !p.agregando; width: parent.width; icono: "buscar"; pista: "Buscar por nombre, detalle o tecla"
            onTextoChanged: p.busca = texto; Component.onCompleted: forceActiveFocus() }
    Row {
        visible: !p.agregando
        width: parent.width; spacing: 8
        Segmentado { id: seg; opciones: ["Todos", "Propuestos", "Propios", "Sistema"]; actual: p.filtro; onElegido: i => p.filtro = i }
    }

    Texto { visible: !p.agregando && p.visibles.length === 0; width: parent.width; wrapMode: Text.WordWrap
            estilo: "base"; color: Tema.textoSecundario
            text: p.todos.length ? "Ningún atajo coincide con «" + p.busca + "»." : "Los atajos aparecen cuando Hyprland termina de cargar." }

    Repeater {
        model: p.agregando ? [] : p.secciones
        Column {
            required property var modelData
            width: p.width; spacing: 2
            Texto { text: modelData.nombre; estilo: "meta"; font.weight: 700; color: Tema.textoSecundario; bottomPadding: 4; topPadding: 6 }
            Repeater {
                model: modelData.filas
                Fila { width: p.width }
            }
        }
    }

    component Fila: Rectangle {
        id: f
        required property var modelData
        readonly property bool propio: modelData.origen === "propio"
        readonly property bool propuesto: modelData.origen === "propuesto"
        readonly property bool rol: (modelData.id || "").indexOf("rol-") === 0
        // cambiar la tecla aquí mismo: clic en las teclas y pulsar la nueva; Esc no cambia nada.
        // Si otra ya la usa, lo dice; pulsarla otra vez la toma (y aquella queda sin tecla)
        readonly property bool capturando: p.capturandoId === modelData.id
        property string pendiente: ""
        property string error: ""
        function cambiar(t) {
            const args = ["atajos", "tecla", modelData.id, t].concat(t === pendiente ? ["reemplazar"] : [])
            Estado.ordenLuego(args, (ok, m) => {
                if (ok) { if (p.capturandoId === f.modelData.id) p.capturandoId = ""; f.pendiente = ""; f.error = "" }
                else { f.pendiente = t; f.error = m + (m.indexOf("ya la usa") >= 0 ? " Púlsala otra vez para quitársela." : "") }
            })
        }
        onCapturandoChanged: {
            if (capturando) cap.forceActiveFocus(); else { pendiente = ""; error = "" }
        }
        Item {
            id: cap
            focus: f.capturando
            onActiveFocusChanged: if (!activeFocus && p.capturandoId === f.modelData.id) p.capturandoId = ""
            Keys.onPressed: e => {
                e.accepted = true
                if (e.key === Qt.Key_Escape && !e.modifiers) { p.capturandoId = ""; return }
                const t = Teclas.combinacion(e, Qt)
                if (!t) return
                if (t.split(" + ").length < 2) { f.error = "Lleva al menos Super, Shift, Ctrl o Alt."; return }
                f.cambiar(t)
            }
        }
        height: f.capturando && f.error ? 62 : 44; radius: 12
        color: f.capturando ? Tema.alfa(Tema.acento, 0.12) : zf.containsMouse ? Tema.alfa(Tema.tinte, 0.09) : "transparent"
        border.width: f.capturando ? 1 : 0; border.color: Tema.alfa(Tema.acento, 0.6)
        opacity: modelData.activo === false ? 0.5 : 1
        Behavior on color { MovColor { clave: "hover" } }
        // los roles: su app se elige en Ajustes › Apps (sin app instalada, ahí se pone una)
        MouseArea { id: zf; anchors.fill: parent; hoverEnabled: true; cursorShape: f.rol ? Qt.PointingHandCursor : Qt.ArrowCursor
                    onClicked: if (f.rol) Estado.abrirAjustes("apps", "Apps predeterminadas") }
        Column {
            x: 10; anchors.verticalCenter: parent.verticalCenter
            width: parent.width - teclas.width - acciones.width - 30
            Texto { width: parent.width; elide: Text.ElideRight; text: f.modelData.nombre; estilo: "control"; color: Tema.textoFuerte }
            Texto { visible: text !== ""; width: parent.width; elide: Text.ElideRight; estilo: "meta"; color: Tema.textoSecundario
                    text: f.capturando && !f.error ? "Pulsa la nueva combinación · Esc: dejarla"
                        : (f.modelData.detalle || "") + (f.rol && (f.modelData.detalle || "").indexOf("sin app") >= 0 ? " · clic para elegir una" : "") }
            Texto { visible: f.capturando && f.error !== ""; width: parent.width; wrapMode: Text.WordWrap; maximumLineCount: 2; elide: Text.ElideRight
                    estilo: "meta"; color: Tema.error; text: f.error }
        }
        Row {
            id: teclas
            anchors { right: acciones.left; rightMargin: 8; verticalCenter: parent.verticalCenter }
            spacing: 3
            Repeater {
                model: f.capturando && f.pendiente ? f.pendiente.split(" + ") : f.capturando ? ["…"] : (f.modelData.teclas || "—").split(" + ")
                Tecla { required property var modelData; texto: modelData }
            }
        }
        MouseArea {   // las del sistema no se cambian
            anchors.fill: teclas; anchors.margins: -4
            visible: f.modelData.origen !== "sistema"
            cursorShape: Qt.PointingHandCursor
            onClicked: p.capturandoId = f.capturando ? "" : f.modelData.id
        }
        Row {
            id: acciones
            anchors { right: parent.right; rightMargin: 6; verticalCenter: parent.verticalCenter }
            spacing: 2
            opacity: zf.containsMouse || za.containsMouse || zb.containsMouse ? 1 : 0
            Behavior on opacity { Mov { clave: "hover" } }
            Item {
                visible: f.propuesto; width: 26; height: 26
                Icono { anchors.centerIn: parent; nombre: f.modelData.activo === false ? "hecho" : "apagado"; lado: 13 }
                MouseArea { id: za; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                            onClicked: Estado.orden(["atajos", "activar", f.modelData.id, f.modelData.activo === false ? "sí" : "no"]) }
            }
            Item {
                visible: f.propio; width: 26; height: 26
                Icono { anchors.centerIn: parent; nombre: "basura"; lado: 13 }
                MouseArea { id: zb; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                            onClicked: Estado.orden(["atajos", "quitar", f.modelData.id]) }
            }
        }
    }
}
