// SPDX-License-Identifier: GPL-3.0-or-later
// Agregar un atajo en 4 pasos (09 §5.2): 1 qué hace · 2 cuál · 3 la combinación · 4 el nombre.
// La caja de captura pone a Hyprland en el submapa «aunori-captura» (sin atajos) mientras tiene el
// foco, para que la combinación llegue aquí. Choques: se ofrece Reemplazar o elegir otra.
import QtQuick
import Quickshell
import qs.comun
import qs.controles
import "teclas.js" as Teclas

Column {
    id: n
    spacing: 12
    signal listo()
    property int tipo: 0                                   // app · carpeta · web · accion
    readonly property var tipos: ["app", "carpeta", "web", "accion"]
    property string valor: ""
    property string tecla: ""
    property string nombre: ""
    property string valorVisto: ""

    readonly property var acciones: [
        ["portapapeles", Idioma.t("Portapapeles")], ["captura", Idioma.t("Captura de zona")], ["centro", Idioma.t("Centro de control")],
        ["calendario", Idioma.t("Calendario")], ["no-molestar", Idioma.t("Alternar No molestar")], ["luz-nocturna", Idioma.t("Alternar luz nocturna")],
        ["editar-inicio", Idioma.t("Editar Inicio")], ["siguiente-paisaje", Idioma.t("Siguiente paisaje")], ["ajustes", Idioma.t("Abrir Ajustes")],
        ["bloquear", Idioma.t("Bloquear la pantalla")]]

    // ── Validación ──
    readonly property string errorValor: tipo === 2 && valor && /\s/.test(valor) ? Idioma.t("Escribe la dirección de la página, por ejemplo wikipedia.org.") : ""
    function _alias(k) {
        const m = { espacio: "space", esc: "escape", "impr pant": "print", "←": "left", "→": "right", "↑": "up", "↓": "down",
                    supr: "delete", intro: "return", backtab: "tab", coma: "comma", punto: "period" }
        return m[k] || k
    }
    function _set(t) { return t.toLowerCase().split("+").map(x => _alias(x.trim())).filter(x => x).sort().join("+") }
    function _expandir(t) {
        if (t.indexOf("1…9") >= 0) return [1,2,3,4,5,6,7,8,9].map(k => t.replace("1…9", String(k)))
        if (t.indexOf("1…3") >= 0) return [1,2,3].map(k => t.replace("1…3", String(k)))
        if (t.indexOf("flechas") >= 0) return ["left","right","up","down"].map(k => t.replace("flechas", k))
        if (t.indexOf("←/→") >= 0) return ["left","right"].map(k => t.replace("←/→", k))
        if (t.indexOf("↑/↓") >= 0) return ["up","down"].map(k => t.replace("↑/↓", k))
        return [t]
    }
    readonly property var choque: {
        if (!tecla) return null
        const k = _set(tecla)
        for (const a of Estado.atajos) {
            if (a.activo === false) continue
            const raw = a.raw && a.raw.length ? a.raw : []
            if (raw.length) {
                for (const t of raw) if (t && _set(t) === k) return a
            } else {
                for (const t of (a.teclas || "").split(" · ")) for (const ex of _expandir(t)) if (ex && _set(ex) === k) return a
            }
        }
        return null
    }
    property bool enviando: false
    property string errorGuardar: ""
    readonly property bool listoParaGuardar: !enviando && valor !== "" && !errorValor && tecla !== "" && tecla.split(" + ").length >= 2 && nombre.trim() !== ""
                                             && (!choque || choque.origen !== "sistema")
    function ponerNombre(v) { n.nombre = v; if (cNombre.texto !== v) cNombre.texto = v }

    function guardar() {
        if (!listoParaGuardar) return
        const args = ["atajos", "agregar", tipos[tipo], valor, tecla, nombre.trim().slice(0, 48)]
        if (choque) args.push("reemplazar")
        enviando = true; errorGuardar = ""
        // se limpia y se cierra solo si quedó guardado; si no, todo sigue escrito y dice por qué
        Estado.ordenLuego(args, (ok, m) => {
            n.enviando = false
            if (ok) { n.valor = ""; n.tecla = ""; n.valorVisto = ""; cValor.texto = ""; n.ponerNombre(""); n.listo() }
            else n.errorGuardar = m
        })
    }

    // 1. Qué hace
    Texto { text: Idioma.t("1 · ¿Qué debe hacer?"); estilo: "meta"; font.weight: 700; color: Tema.textoSecundario }
    Segmentado { opciones: [Idioma.t("App"), Idioma.t("Carpeta"), Idioma.t("Página"), Idioma.t("Acción")]; actual: n.tipo
                 onElegido: i => { n.tipo = i; n.valor = ""; n.valorVisto = ""; cValor.texto = "" } }

    // 2. Cuál
    Texto { text: [Idioma.t("2 · ¿Qué app?"), Idioma.t("2 · ¿Qué carpeta?"), Idioma.t("2 · ¿Qué página?"), Idioma.t("2 · ¿Qué acción?")][n.tipo]
            estilo: "meta"; font.weight: 700; color: Tema.textoSecundario }
    Campo {
        id: cValor
        visible: n.tipo !== 3
        width: parent.width
        icono: ["apps", "carpeta", "estrella", ""][n.tipo]
        pista: [Idioma.t("Busca una app"), Idioma.t("~/Documentos/…"), "wikipedia.org", ""][n.tipo]
        error: n.errorValor
        onTextoChanged: { if (n.tipo !== 0) n.valor = texto.trim(); n.valorVisto = texto }
    }
    Flow {
        visible: n.tipo === 0 && n.valorVisto.length > 0
        width: parent.width; spacing: 6
        Repeater {
            model: n.tipo === 0 && n.valorVisto ? DesktopEntries.applications.values
                .filter(a => !a.noDisplay && a.name.toLowerCase().indexOf(n.valorVisto.toLowerCase()) >= 0).slice(0, 8) : []
            Chip {
                required property var modelData
                texto: modelData.name
                elegido: n.valor === n._orden(modelData)
                onPulsado: { n.valor = n._orden(modelData); if (!n.nombre) n.ponerNombre(modelData.name) }
            }
        }
    }
    function _orden(app) { return (app.command || []).filter(x => x.indexOf("%") !== 0).join(" ") }
    Flow {
        visible: n.tipo === 3
        width: parent.width; spacing: 6
        Repeater {
            model: n.tipo === 3 ? n.acciones : []
            Chip { required property var modelData; texto: modelData[1]; elegido: n.valor === modelData[0]
                   onPulsado: { n.valor = modelData[0]; if (!n.nombre) n.ponerNombre(modelData[1]) } }
        }
    }

    // 3. La combinación
    Texto { text: Idioma.t("3 · Pulsa la combinación"); estilo: "meta"; font.weight: 700; color: Tema.textoSecundario }
    Rectangle {
        id: caja
        width: parent.width; height: 64; radius: 16
        activeFocusOnTab: true
        color: Tema.alfa(Tema.tinte, activeFocus ? 0.12 : 0.07)
        border.width: activeFocus ? 2 : 1
        border.color: !n.tecla ? (activeFocus ? Tema.acento : Tema.alfa(Tema.tinte, 0.2))
                     : n.choque ? Tema.error : Tema.exito
        Behavior on color { MovColor { clave: "hover" } }
        onActiveFocusChanged: Estado.hypr("AUNORI.atajos.captura(" + (activeFocus ? "true" : "false") + ")")
        Component.onDestruction: if (activeFocus) Estado.hypr("AUNORI.atajos.captura(false)")
        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: caja.forceActiveFocus() }
        Row {
            anchors.centerIn: parent; spacing: 5
            visible: n.tecla !== ""
            Repeater { model: n.tecla ? n.tecla.split(" + ") : []; Tecla { required property var modelData; texto: modelData; grande: true } }
        }
        Texto { anchors.centerIn: parent; visible: n.tecla === ""; estilo: "base"; color: Tema.textoSecundario
                text: caja.activeFocus ? Idioma.t("Pulsa las teclas juntas…") : Idioma.t("Clic aquí y pulsa la combinación") }
        Keys.onPressed: e => {
            e.accepted = true
            if (e.key === Qt.Key_Escape && !e.modifiers) { caja.focus = false; return }
            const t = Teclas.combinacion(e, Qt)
            if (t) n.tecla = t
        }
    }
    Texto {
        width: parent.width; wrapMode: Text.WordWrap; estilo: "meta"
        visible: n.tecla !== ""
        color: n.choque ? Tema.error : Tema.exito
        text: !n.choque ? Idioma.t("Libre.")
            : n.choque.origen === "sistema" ? Idioma.t("Es de «{nombre}», del sistema. Elige otra.", { nombre: n.choque.nombre })
            : Idioma.t("La usa «{nombre}». Al guardar, ese se queda sin tecla.", { nombre: n.choque.nombre })
    }
    Texto {
        width: parent.width; wrapMode: Text.WordWrap; estilo: "meta"; color: Tema.error
        visible: n.tecla !== "" && n.tecla.split(" + ").length < 2
        text: Idioma.t("Lleva al menos Super, Shift, Ctrl o Alt.")
    }

    // 4. Nombre y resumen
    Texto { text: Idioma.t("4 · Nombre"); estilo: "meta"; font.weight: 700; color: Tema.textoSecundario }
    Campo { id: cNombre; width: parent.width; pista: Idioma.t("Cómo se llama (hasta 48 letras)")
            onTextoChanged: n.nombre = texto; onAceptado: n.guardar() }
    Texto {
        visible: n.tecla !== "" && n.valor !== ""
        width: parent.width; wrapMode: Text.WordWrap; estilo: "base"; color: Tema.texto
        text: {
            const destino = n.tipo === 3 ? (n.acciones.find(a => a[0] === n.valor) || ["", n.valor])[1] : n.valor
            return n.tipo === 1 ? Idioma.t("{tecla} → abre la carpeta {valor}", { tecla: n.tecla, valor: destino })
                 : n.tipo === 3 ? Idioma.t("{tecla} → {valor}", { tecla: n.tecla, valor: destino })
                 : Idioma.t("{tecla} → abre {valor}", { tecla: n.tecla, valor: destino })
        }
    }
    Texto { visible: n.errorGuardar !== ""; width: parent.width; wrapMode: Text.WordWrap; estilo: "meta"; color: Tema.error; text: n.errorGuardar }
    Row {
        anchors.right: parent.right; spacing: 8
        Boton { mini: true; texto: n.enviando ? Idioma.t("Guardando…") : n.choque && n.choque.origen !== "sistema" ? Idioma.t("Reemplazar y guardar") : Idioma.t("Guardar")
                enabled: n.listoParaGuardar; onPulsado: n.guardar() }
    }
}
