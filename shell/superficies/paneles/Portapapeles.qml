// SPDX-License-Identifier: GPL-3.0-or-later
// Portapapeles: un panel de la barra. Lo copiado de más
// nuevo a más viejo; las imágenes con su miniatura, los textos con hasta tres renglones. Clic o Intro
// lo copia de nuevo; la × o Supr lo borra; «Vaciar» pide confirmar. Busca mientras escribes.
// Historial de cliphist (nunca guarda contraseñas: los gestores las marcan y cliphist las salta).
// Cada cosa es una tarjeta con su clase (texto, enlace con su sitio, color con su muestra, imagen) y
// llegan en cascada al abrir; al copiar, la tarjeta se enciende antes de cerrarse.
import QtQuick
import QtQuick.Effects
import Quickshell
import Quickshell.Io
import Quickshell.Widgets
import qs.comun
import qs.controles

Column {
    id: p
    spacing: 12
    property var lineas: []
    property int elegido: 0
    property bool teclado: false    // marcado solo tras ↑/↓ o bajo el puntero; Intro usa el primero igual
    property bool confirmar: false
    property bool cargado: false
    property var _listos: ({})
    property var _colaDecod: []
    property var _colaBorra: []
    readonly property string dir: (Quickshell.env("XDG_RUNTIME_DIR") || "/tmp") + "/aunori/portapapeles"
    readonly property var vista: {
        const q = campo.texto.trim().toLowerCase()
        return lineas.filter(x => !q || (x.imagen ? Idioma.t("Imagen") : (x.texto || x.detalle || "")).toLowerCase().indexOf(q) >= 0)
    }
    onVistaChanged: elegido = Math.min(elegido, Math.max(0, vista.length - 1))
    Component.onCompleted: { leer.running = true; foco.start() }
    Timer { id: foco; interval: 80; onTriggered: campo.enfocar() }

    // Lista rápida primero; miniaturas se decodifican bajo demanda y se podan archivos viejos
    Process {
        id: leer
        command: ["sh", "-c", 'mkdir -p "$1" && cliphist list', "_", p.dir]
        stdout: StdioCollector { onStreamFinished: {
            const vistos = {}, todas = [], vivos = {}
            text.split("\n").filter(x => x).forEach(l => {
                const i = l.indexOf("\t"), t = l.slice(i + 1)
                const esBin = t.startsWith("[[ binary")
                const img = /^\[\[ binary data .*\b(png|jpe?g|webp|gif|bmp)\b/i.test(t)
                if (!esBin && vistos[t]) { vistos[t].copias.push(l); return }
                const id = l.slice(0, i)
                if (img) vivos[id] = true
                const x = { id: id, linea: l, imagen: img, binario: esBin && !img, texto: esBin ? (img ? "" : p.detalle(t)) : t,
                            detalle: esBin ? p.detalle(t) : "", copias: [l] }
                if (!esBin) vistos[t] = x
                todas.push(x)
            })
            p.lineas = todas
            p.cargado = true
            p._podar(Object.keys(vivos))
        } }
    }
    function _podar(ids) {
        const set = {}
        ids.forEach(id => { set[id] = true })
        const cmd = ['d="$1"; shift; [ -d "$d" ] || exit 0; for f in "$d"/*; do [ -e "$f" ] || continue; b=$(basename "$f"); keep=0; for k in "$@"; do [ "$b" = "$k" ] && { keep=1; break; }; done; [ "$keep" = 0 ] && rm -f "$f"; done', "_", p.dir].concat(ids)
        Quickshell.execDetached(["sh", "-c"].concat(cmd))
    }
    function asegurarImg(x) {
        if (!x || !x.imagen || _listos[x.id] || _colaDecod.some(k => k.id === x.id) || (decod.actual && decod.actual.id === x.id)) return
        if (decod.running) _colaDecod = _colaDecod.concat([x])
        else { decod.actual = x; decod.command = ["sh", "-c", '[ -s "$2" ] || printf "%s\\n" "$1" | cliphist decode > "$2" 2>/dev/null', "_", x.linea, p.dir + "/" + x.id]; decod.running = true }
    }
    Process {
        id: decod
        property var actual: null
        onExited: {
            if (actual) { const m = Object.assign({}, p._listos); m[actual.id] = true; p._listos = m; actual = null }
            if (p._colaDecod.length) {
                const sig = p._colaDecod[0]; p._colaDecod = p._colaDecod.slice(1)
                actual = sig; command = ["sh", "-c", '[ -s "$2" ] || printf "%s\\n" "$1" | cliphist decode > "$2" 2>/dev/null', "_", sig.linea, p.dir + "/" + sig.id]; running = true
            }
        }
    }
    // la clase de un texto: enlace (con su sitio), color (con su muestra) o texto
    function clase(x) {
        if (x.imagen) return { n: Idioma.t("Imagen"), i: "archivo" }
        if (x.binario) return { n: Idioma.t("Archivo"), i: "archivo" }
        const t = (x.texto || "").trim()
        const u = t.match(/^https?:\/\/([^\/\s?#]+)\S*$/i)
        if (u) return { n: u[1].replace(/^www\./, ""), i: "adelante", enlace: true }
        if (/^#([0-9a-f]{3}|[0-9a-f]{6}|[0-9a-f]{8})$/i.test(t)) return { n: Idioma.t("Color"), i: "", color: t }
        const n = t.split("\n").length
        return { n: n > 1 ? Idioma.n(n, "1 renglón", "{n} renglones") : Idioma.t("Texto"), i: "lapiz" }
    }
    property bool _cascada: true
    Timer { running: p.cargado && p._cascada; interval: Tema.tiempo("paneles") + 10 * Tema.tiempo("apagado_escalon"); onTriggered: p._cascada = false }
    // «[[ binary data 194 KiB png 963x672 ]]» → «PNG · 963 × 672 · 194 KiB»
    function detalle(t) {
        const m = t.match(/binary data (\S+ \S+) (\w+)(?: (\d+)x(\d+))?/)
        return m ? m[2].toUpperCase() + (m[3] ? " · " + m[3] + " × " + m[4] : "") + " · " + m[1] : ""
    }
    function copiar(i) {
        const x = vista[i]
        if (!x) return
        Quickshell.execDetached(["sh", "-c", 'printf "%s\\n" "$1" | cliphist decode | wl-copy', "_", x.linea])
        Estado.pildora(x.imagen ? Idioma.t("Imagen copiada") : Idioma.t("Copiado"))
        cerrarLuego.restart()   // se ve encenderse la tarjeta y luego se cierra
    }
    Timer { id: cerrarLuego; interval: Tema.tiempo("pulsar") + Tema.tiempo("hover"); onTriggered: Estado.panel = null }
    function borrar(i) {
        const x = vista[i]
        if (!x) return
        const cmd = ["sh", "-c", 'printf "%s\\n" "$1" | cliphist delete; rm -f "$2"', "_", x.copias.join("\n"), p.dir + "/" + x.id]
        p.lineas = p.lineas.filter(item => item.id !== x.id)
        if (borra.running) p._colaBorra = p._colaBorra.concat([cmd])
        else { borra.command = cmd; borra.running = true }
    }
    Process {
        id: borra
        onExited: {
            if (p._colaBorra.length) { const sig = p._colaBorra[0]; p._colaBorra = p._colaBorra.slice(1); command = sig; running = true }
            else leer.running = true
        }
    }
    Process { id: vacia; command: ["sh", "-c", 'cliphist wipe; rm -rf "$1"', "_", p.dir]
              onExited: { p._listos = {}; leer.running = true; Estado.pildora(Idioma.t("Portapapeles vacío")) } }

    Row {
        width: parent.width; spacing: 12
        Rectangle {
            width: 44; height: 44; radius: 14
            gradient: Gradient { GradientStop { position: 0; color: Tema.alfa(Tema.acento, 0.55) } GradientStop { position: 1; color: Tema.alfa(Tema.acento2, 0.45) } }
            Icono { anchors.centerIn: parent; nombre: "copiar"; lado: 22; color: Tema.sobreAcento }
        }
        Column {
            anchors.verticalCenter: parent.verticalCenter
            width: parent.width - 56 - (vaciar.visible ? vaciar.width + 8 : 0)
            Texto { text: Idioma.t("Portapapeles"); estilo: "titulo_panel"; color: Tema.textoFuerte }
            Texto { text: Idioma.n(p.lineas.length, "1 cosa copiada", "{n} cosas copiadas"); estilo: "meta"; color: Tema.textoSecundario }
        }
        Boton {
            id: vaciar
            visible: p.lineas.length > 0
            anchors.verticalCenter: parent.verticalCenter
            mini: true; tipo: p.confirmar ? "peligro" : "secundario"
            texto: p.confirmar ? Idioma.t("¿Vaciar todo?") : Idioma.t("Vaciar")
            onPulsado: { if (p.confirmar) { vacia.running = true; p.confirmar = false } else { p.confirmar = true; desarmar.restart() } }
            Timer { id: desarmar; interval: 4000; onTriggered: p.confirmar = false }
        }
    }

    Campo {
        id: campo
        width: parent.width
        icono: "buscar"
        pista: Idioma.t("Buscar en lo copiado")
        onAceptado: p.copiar(p.elegido)
        alTeclear: ev => {
            if (ev.key === Qt.Key_Down) { if (p.teclado || campo.texto !== "") p.elegido = Math.min(p.vista.length - 1, p.elegido + 1); p.teclado = true; ev.accepted = true }
            else if (ev.key === Qt.Key_Up) { p.elegido = Math.max(0, p.elegido - 1); p.teclado = true; ev.accepted = true }
            // Supr borra la elegida sin buscar (aunque uses ratón); Shift + Supr, también buscando
            else if (ev.key === Qt.Key_Delete && p.vista.length > 0 && (!campo.texto || (ev.modifiers & Qt.ShiftModifier))) { p.borrar(p.elegido); ev.accepted = true }
            else if (ev.key === Qt.Key_Escape) { Estado.panel = null; ev.accepted = true }
        }
    }

    ListView {
        id: lista
        width: parent.width
        height: Math.min(contentHeight, 470)
        clip: true
        spacing: 6
        model: p.vista
        currentIndex: p.elegido
        highlightMoveDuration: 120
        boundsBehavior: Flickable.StopAtBounds
        layer.enabled: mascaraP.activa
        layer.effect: MultiEffect { maskEnabled: true; maskSource: mascaraP; maskSpreadAtMin: 1 }
        delegate: Rectangle {
            id: fila
            required property var modelData
            required property int index
            readonly property var cl: p.clase(modelData)
            width: lista.width
            height: modelData.imagen ? 112 : Math.max(58, txt.implicitHeight + 40)
            radius: 16
            // llega en cascada al abrir (05 §5.2): sube 8 px y aparece
            property real _entra: p._cascada ? 0 : 1
            NumberAnimation on _entra { running: p._cascada; from: 0; to: 1; duration: Tema.tiempo("paneles") + Math.min(fila.index, 10) * Tema.tiempo("apagado_escalon")
                                        easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") }
            opacity: _entra
            transform: Translate { y: (1 - fila._entra) * 8 }
            Component.onCompleted: if (modelData.imagen) p.asegurarImg(modelData)
            onModelDataChanged: if (modelData && modelData.imagen) p.asegurarImg(modelData)
            readonly property bool marcada: ((p.teclado || campo.texto !== "") && p.elegido === index) || z.containsMouse || zx.containsMouse
            color: marcada ? Tema.alfa(Tema.acento, 0.16) : Tema.alfa(Tema.tinte, 0.06)
            border.width: 1
            border.color: p.teclado && p.elegido === index ? Tema.alfa(Tema.acento2, 0.6) : Tema.alfa(Tema.bordeVidrio, marcada ? 0.22 : 0.12)
            Toque { id: toqueF; pulsado: z.pressed; hundir: 0.98 }   // el toque de Aunori (04 §1.8)
            Behavior on color { MovColor { clave: "hover" } }
            Behavior on border.color { MovColor { clave: "hover" } }
            Rectangle {   // filo de luz arriba, como el vidrio
                x: 16; y: 0; width: parent.width - 32; height: 1
                gradient: Gradient { orientation: Gradient.Horizontal
                    GradientStop { position: 0; color: "transparent" }
                    GradientStop { position: 0.5; color: Tema.alfa(Tema.especular, fila.marcada ? 0.40 : 0.18) }
                    GradientStop { position: 1; color: "transparent" } }
            }
            Rectangle {   // la marcada lleva una barrita de luz a la izquierda
                x: 0; anchors.verticalCenter: parent.verticalCenter
                width: 3; height: fila.marcada ? parent.height - 28 : 0; radius: 1.5
                Behavior on height { Mov { clave: "hover"; curvaNombre: "rebote" } }
                gradient: Gradient { GradientStop { position: 0; color: Tema.acento2 } GradientStop { position: 1; color: Tema.acento } }
            }
            Onda { id: luzF; radio: 16; color: Tema.brilloFin; fuerza: 0.30 }
            ClippingRectangle {
                visible: fila.modelData.imagen
                x: 8; y: 8; width: 150; height: parent.height - 16; radius: 11
                color: Tema.alfa(Tema.tinte, 0.08)
                Image {
                    anchors.fill: parent
                    source: fila.modelData.imagen && p._listos[fila.modelData.id] ? "file://" + p.dir + "/" + fila.modelData.id : ""
                    fillMode: Image.PreserveAspectCrop
                    asynchronous: true; cache: false
                    sourceSize.width: 300
                }
            }
            Column {
                visible: fila.modelData.imagen
                x: 170; anchors.verticalCenter: parent.verticalCenter; width: parent.width - 170 - 40
                Texto { text: Idioma.t("Imagen"); estilo: "control"; font.weight: 600; color: Tema.textoFuerte }
                Texto { width: parent.width; text: fila.modelData.detalle; elide: Text.ElideRight; estilo: "meta"; color: Tema.textoSecundario }
            }
            Row {   // su clase: enlace con su sitio, color con su muestra, o cuántos renglones
                visible: !fila.modelData.imagen
                x: 14; y: 10; spacing: 6; height: 14
                Rectangle { visible: !!fila.cl.color; width: 12; height: 12; radius: 4; anchors.verticalCenter: parent.verticalCenter
                            color: fila.cl.color || "transparent"; border.width: 1; border.color: Tema.alfa(Tema.textoFuerte, 0.3) }
                Icono { visible: !!fila.cl.i; nombre: fila.cl.i || "lapiz"; lado: 12; anchors.verticalCenter: parent.verticalCenter
                        color: fila.cl.enlace ? Tema.enlace : Tema.textoTenue }
                Texto { text: fila.cl.n; estilo: "meta"; color: fila.cl.enlace ? Tema.enlace : Tema.textoTenue; anchors.verticalCenter: parent.verticalCenter }
            }
            Texto {
                id: txt
                visible: !fila.modelData.imagen
                x: 14; y: 29; width: parent.width - 14 - 40
                text: (fila.modelData.binario && !fila.modelData.texto ? Idioma.t("Archivo binario") : fila.modelData.texto).replace(/\s+/g, " ").slice(0, 400)
                wrapMode: Text.Wrap; maximumLineCount: 3; elide: Text.ElideRight
                estilo: "control"; color: Tema.textoFuerte
            }
            MouseArea { id: z; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                        onEntered: { p.elegido = fila.index; p.teclado = false } onClicked: ev => { luzF.lanzar(ev.x, ev.y); p.copiar(fila.index) } }
            Item {   // la ×: borrar solo esta
                opacity: fila.marcada ? 1 : 0
                visible: opacity > 0.01
                Behavior on opacity { Mov { clave: "hover" } }
                anchors { right: parent.right; rightMargin: 8; top: parent.top; topMargin: 8 }
                width: 26; height: 26
                Rectangle { anchors.fill: parent; radius: 13; color: Tema.alfa(Tema.tinte, zx.containsMouse ? 0.18 : 0.08)
                            Behavior on color { MovColor { clave: "hover" } } }
                Icono { anchors.centerIn: parent; nombre: "cerrar"; lado: 11 }
                MouseArea { id: zx; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: p.borrar(fila.index) }
            }
        }
    }

    MascaraBordes { id: mascaraP; hoja: lista; width: lista.width; height: lista.height; arribaPx: 22; abajoPx: 30 }   // solo su textura: no ocupa sitio
    Texto {
        visible: p.cargado && p.vista.length === 0
        width: parent.width; horizontalAlignment: Text.AlignHCenter; topPadding: 12; bottomPadding: 12
        text: p.lineas.length ? Idioma.t("Nada coincide.") : Idioma.t("Aún no has copiado nada. Lo que copies aparece aquí.")
        wrapMode: Text.WordWrap; estilo: "base"; color: Tema.textoSecundario
    }
    Texto {
        width: parent.width; wrapMode: Text.WordWrap
        text: Idioma.t("Clic o Intro: copiar · Supr (o Shift + Supr buscando): borrar · Super + V abre y cierra")
        estilo: "meta"; color: Tema.textoTenue
    }
}
