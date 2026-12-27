// SPDX-License-Identifier: GPL-3.0-or-later
// Todas las apps (05 §12): toque corto de Super. Una cuadrícula de íconos con la
// búsqueda con foco al abrir. Sin escribir, por grupos (Recientes, Todas, Internet…; Ctrl + ←/→ o un
// clic los cambian); escribiendo, la mejor coincidencia primero. Las flechas recorren la cuadrícula,
// Intro abre, Ctrl + Intro o clic derecho › Fijar la ponen en el muelle, Esc cierra.
// Al escribir, después de las que tienes salen las que se llaman así y no están: «Instalar Discord». Clic derecho en una
// que sí está › «Quitar del equipo…». Las dos cosas se hacen a la vista, en una terminal (13 §5.11).
// Solo apps; el portapapeles es de la barra (Super + V).
// La ventana la pone Buscador o, en Modo lite, Colgadas (superficies/paneles).
import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Widgets
import qs.comun
import qs.controles

Emergente {
    id: b
    required property var pantalla           // la pantalla (ShellScreen)
    property bool turno: true                // ¿es esta ventana la que lo lleva ahora?
    property point origen: Qt.point(0, 0)    // dónde empieza en la pantalla la ventana que lo lleva
    readonly property bool vivo: abierto || visible
    abierto: turno && !!Estado.buscador && Estado.buscador.pantalla === pantalla.name
    familia: "centrada"
    readonly property real px: Math.round((pantalla.width - width) / 2)
    readonly property real py: Math.round(pantalla.height * 0.12)
    x: px - origen.x; y: py - origen.y
    width: Math.min(pantalla.width - 40, Tema.ancho(780)); height: caja.implicitHeight + 40

    property int elegido: 0
    // marcado solo tras usar las flechas o al escribir (Intro abre ese); al abrir, nada marcado
    property bool teclado: false
    function mover(i) { if (teclado) elegido = Math.max(0, Math.min(resultados.length - 1, i)); teclado = true }
    property string grupo: ""                 // Recientes · Todas · una categoría (solo sin escribir)

    function cerrar() { Estado.buscador = null }
    function tomarFoco() { campo.enfocar() }
    onAbiertoChanged: if (abierto) empezar()
    function empezar() { campo.texto = ""; grupo = recientes.length ? "Recientes" : "Todas"; elegido = 0; teclado = false; campo.enfocar(); recRead.reload(); buscar() }

    // ── Apps ──
    // seis grupos que no se pisan: Gráficos va en Multimedia, Educación en Oficina y Utilidades en Sistema
    readonly property var cats: [["Internet", ["Network"]], ["Multimedia", ["AudioVideo", "Audio", "Video", "Graphics"]], ["Oficina", ["Office", "Education"]],
                                 ["Juegos", ["Game"]], ["Desarrollo", ["Development"]], ["Sistema", ["System", "Utility", "Settings"]]]
    function categoria(a) { const c = a.categories || []; if (c.indexOf("Game") >= 0) return "Juegos"; const x = cats.find(k => k[1].some(n => c.indexOf(n) >= 0)); return x ? x[0] : "Otras" }   // Game antes que todo: Steam también es «Network»
    // las apps, y los juegos que no tienen su acceso (Epic): se abren en su tienda
    readonly property var todas: {
        const apps = DesktopEntries.applications.values.filter(a => !a.noDisplay)
        const nombres = apps.map(a => a.name.toLowerCase())
        const juegos = Estado.juegos.filter(j => nombres.indexOf(j.nombre.toLowerCase()) < 0)
            .map(j => ({ id: "juego:" + j.id, name: j.nombre, genericName: Idioma.t("Juego de {origen}", { origen: j.origen }), categories: ["Game"], keywords: [], juego: j }))
        return apps.concat(juegos).sort((x, y) => x.name.localeCompare(y.name))
    }
    // un juego dice de qué tienda es y cuándo lo jugaste, en el idioma de Aunori, no el «Play this game on Steam»
    // de su acceso
    function subJuego(a) {
        const n = a.name.toLowerCase(), j = a.juego || Estado.juegos.find(x => x.nombre.toLowerCase() === n)
        if (!j) return ""
        const origen = j.origen || Idioma.t("tu biblioteca")
        const m = j.ultimo ? Math.round((Date.now() / 1000 - j.ultimo) / 60) : -1
        if (m < 0) return Idioma.t("Juego de {origen}", { origen: origen })
        if (m < 60) return Idioma.t("Juego de {origen} · jugado hace {n} min", { origen: origen, n: Math.max(1, m) })
        if (m < 1440) return Idioma.t("Juego de {origen} · jugado hace {n} h", { origen: origen, n: Math.round(m / 60) })
        if (m < 2880) return Idioma.t("Juego de {origen} · jugado ayer", { origen: origen })
        const dias = Math.round(m / 1440)
        return Idioma.n(dias, "Juego de {origen} · jugado hace 1 día", "Juego de {origen} · jugado hace {n} días", { origen: origen })
    }
    // los grupos que tienen apps, en el orden de cats; las que no caben en ninguno están en Todas
    readonly property var grupos: {
        const hay = {}
        todas.forEach(a => hay[categoria(a)] = true)
        return (recientes.length ? ["Recientes"] : []).concat(["Todas"], cats.map(k => k[0]).filter(k => hay[k]))
    }
    // Recientes: las últimas 12 abiertas desde aquí, en $XDG_STATE_HOME/aunori/apps-recientes
    readonly property string rutaRecientes: (Quickshell.env("XDG_STATE_HOME") || Quickshell.env("HOME") + "/.local/state") + "/aunori/apps-recientes"
    FileView { id: recRead; path: b.rutaRecientes; printErrors: false; watchChanges: true; onFileChanged: reload() }
    readonly property var recientes: {
        const ids = (recRead.text() || "").split("\n").filter(x => x)
        return ids.map(id => todas.find(a => a.id === id)).filter(a => !!a)
    }
    function recordar(a) {
        Quickshell.execDetached(["sh", "-c", 'f="$1"; mkdir -p "$(dirname "$f")"; { printf "%s\n" "$2"; grep -vxF -- "$2" "$f" 2>/dev/null | head -11; } > "$f.n" && mv "$f.n" "$f"',
                                 "_", rutaRecientes, a.id])
    }
    function puntos(a, q) {
        const n = a.name.toLowerCase()
        if (n.startsWith(q)) return 3
        if (n.split(/[\s-]/).some(p => p.startsWith(q))) return 2
        if (n.indexOf(q) >= 0 || (a.genericName || "").toLowerCase().indexOf(q) >= 0) return 1
        if ((a.keywords || []).some(k => k.toLowerCase().indexOf(q) >= 0)) return 0.5
        return 0
    }
    function fijar(i) {   // fija la app en el muelle de este entorno (09 §3)
        const r = resultados[i]
        if (!r || !r.app || r.app.juego) return
        const n = Estado.pantalla(pantalla.name).entorno || 1
        Estado.ordenes([["entorno", "editar", String(n), "muelle", "+" + r.app.id]], true)
    }
    readonly property int columnas: 6
    function moverGrupo(d) {
        const i = grupos.indexOf(grupo)
        grupo = grupos[(Math.max(0, i) + d + grupos.length) % grupos.length]
        buscar()
    }

    // ── Las que no están: se le preguntan al motor cuando se deja de escribir ──
    property var paraInstalar: []; property string _pedido: ""
    Timer { id: pausaInstalar; interval: 180; onTriggered: { b._pedido = campo.texto.trim(); if (b._pedido.length > 1 && !buscaInstalar.running) buscaInstalar.running = true } }
    Process {
        id: buscaInstalar
        command: ["aunori", "apps", "disponibles", b._pedido, "--json"]
        stdout: StdioCollector { onStreamFinished: {
            let l = []
            try { l = JSON.parse(text).datos.apps || [] } catch (x) { }
            const ahora = campo.texto.trim()
            if (ahora !== b._pedido) { if (ahora.length > 1) pausaInstalar.restart(); return }
            b.paraInstalar = l; b.buscar(true)
        } }
    }

    // ── Resultados: [{ titulo, sub, app }] y, al final, [{ titulo, sub, instalar }] ──
    property var resultados: []
    function buscar(llego) {
        if (!llego) { paraInstalar = []; if (campo.texto.trim().length > 1) pausaInstalar.restart(); else pausaInstalar.stop() }
        const q = campo.texto.trim().toLowerCase()
        // empate: primero las que abres seguido
        const rec = a => { const i = recientes.indexOf(a); return i < 0 ? 99 : i }
        const l = q ? todas.map(a => ({ a: a, p: puntos(a, q) })).filter(x => x.p > 0).sort((x, y) => (y.p - x.p) || (rec(x.a) - rec(y.a))).map(x => x.a)
                : grupo === "Recientes" ? recientes
                : grupo === "Todas" || !grupo ? todas
                : todas.filter(a => categoria(a) === grupo)
        const tienes = l.slice(0, 400).map(a => { const s = b.subJuego(a); return { titulo: a.name, sub: s || a.genericName || a.comment || "", app: a, esJuego: s !== "" } })
        const nombres = tienes.map(r => r.titulo.toLowerCase())
        resultados = tienes.concat(q ? paraInstalar.filter(x => nombres.indexOf(x.nombre.toLowerCase()) < 0)
            .map(x => ({ titulo: Idioma.t("Instalar {app}", { app: x.nombre }), sub: x.nota || Idioma.t("No está en tu equipo: se instala en una terminal"), instalar: x })) : [])
        if (!llego) elegido = 0
    }
    onRecientesChanged: if (abierto && grupo === "Recientes" && !campo.texto) buscar()

    function hacer(i) {
        const x = resultados[i]
        if (!x) return
        if (x.instalar) { Estado.ordenes([["apps", "instalar", x.instalar.nombre, "abrir"]], true); cerrar(); return }
        recordar(x.app)
        if (x.app.juego) Estado.jugar(x.app.juego)
        else if (x.app.runInTerminal) {
            const cmd = (x.app.execString || "").replace(/\s*%[UuFfikcdDnNvm]/g, "").trim()
            if (cmd) Estado.lanzar("kitty -e " + cmd); else x.app.execute()
        } else if (x.app.execString) Estado.abrir(x.app.execString); else x.app.execute()
        cerrar()
    }

    MenuVidrio { id: menu; lado: "abajo" }

    Vidrio { anchors.fill: parent; radio: 34; elevado: true; flotante: true }
    MouseArea { anchors.fill: parent; hoverEnabled: false }   // un clic dentro no cierra sin robar Halo
    Column {
        id: caja
        x: 20; y: 20; width: parent.width - 40
        spacing: 14

        Campo {
            id: campo
            width: parent.width
            icono: "buscar"
            pista: Idioma.t("Buscar una app")
            onTextoChanged: b.buscar()
            onAceptado: b.hacer(b.elegido)
            alTeclear: ev => {
                const n = b.resultados.length, c = b.columnas
                const ctrl = ev.modifiers & Qt.ControlModifier
                if (ctrl && (ev.key === Qt.Key_Right || ev.key === Qt.Key_Left) && !campo.texto) { b.moverGrupo(ev.key === Qt.Key_Right ? 1 : -1); ev.accepted = true }
                else if (ev.key === Qt.Key_Down) { b.mover(b.elegido + c); ev.accepted = true }
                else if (ev.key === Qt.Key_Up) { b.mover(b.elegido - c); ev.accepted = true }
                else if (ev.key === Qt.Key_Right && !ctrl && !campo.texto) { b.mover(b.elegido + 1); ev.accepted = true }
                else if (ev.key === Qt.Key_Left && !ctrl && !campo.texto) { b.mover(b.elegido - 1); ev.accepted = true }
                else if (ev.key === Qt.Key_PageDown) { b.mover(b.elegido + c * 3); ev.accepted = true }
                else if (ev.key === Qt.Key_PageUp) { b.mover(b.elegido - c * 3); ev.accepted = true }
                else if (ev.key === Qt.Key_Escape) { b.cerrar(); ev.accepted = true }
                else if ((ev.key === Qt.Key_Return || ev.key === Qt.Key_Enter) && ctrl && n > 0) {
                    b.fijar(b.elegido); ev.accepted = true   // el mismo camino que el clic derecho, por teclado
                }
            }
        }

        // los grupos, solo sin escribir, con bordes desvanecidos
        Item {
            visible: !campo.texto
            width: parent.width; height: gruposFila.implicitHeight
            Flickable {
                id: gruposDesliza
                anchors.fill: parent
                contentWidth: gruposFila.implicitWidth; contentHeight: height
                flickableDirection: Flickable.HorizontalFlick
                boundsBehavior: Flickable.StopAtBounds
                clip: true
                Rueda { horizontal: true }
                Row {
                    id: gruposFila
                    spacing: 6
                    Repeater {
                        model: b.grupos
                        Chip { required property var modelData; filtro: true; texto: Idioma.t(modelData); elegido: b.grupo === modelData
                               onPulsado: { b.grupo = modelData; b.buscar(); campo.enfocar() } }
                    }
                }
            }
            Rectangle {
                visible: gruposDesliza.contentX > 2
                anchors { left: parent.left; top: parent.top; bottom: parent.bottom }
                width: 28
                gradient: Gradient { orientation: Gradient.Horizontal
                    GradientStop { position: 0; color: Tema.alfa(Tema.vidrioElevado, 0.85) }
                    GradientStop { position: 1; color: Tema.alfa(Tema.vidrioElevado, 0) } }
            }
            Rectangle {
                visible: gruposDesliza.contentX + gruposDesliza.width < gruposDesliza.contentWidth - 2
                anchors { right: parent.right; top: parent.top; bottom: parent.bottom }
                width: 28
                gradient: Gradient { orientation: Gradient.Horizontal
                    GradientStop { position: 0; color: Tema.alfa(Tema.vidrioElevado, 0) }
                    GradientStop { position: 1; color: Tema.alfa(Tema.vidrioElevado, 0.85) } }
            }
        }

        // Apps: cuadrícula de íconos. Los nombres van en dos líneas; si alguno de los que se ven
        // necesita tres («Instalador de paquetes de CachyOS»), todas las celdas crecen una línea.
        Texto { id: reglaNombre; visible: false; estilo: "meta"; text: "Ag" }
        FontMetrics { id: medidaNombre; font: reglaNombre.font }
        GridView {
            id: rejilla
            width: parent.width
            height: Math.min(Math.max(contentHeight, cellHeight), cellHeight * 4)
            Behavior on height { Mov { clave: "crecer"; curvaNombre: "entra" } }
            readonly property real anchoNombre: cellWidth - 14
            readonly property bool tresLineas: b.resultados.some(r => medidaNombre.advanceWidth(String(r.titulo || "")) > anchoNombre * 1.6)
            cellWidth: width / b.columnas; cellHeight: 112 + (tresLineas ? Math.ceil(reglaNombre.contentHeight) : 0)
            clip: true
            model: b.resultados
            currentIndex: b.elegido
            boundsBehavior: Flickable.StopAtBounds
            Rueda {}
            onCurrentIndexChanged: positionViewAtIndex(currentIndex, GridView.Contain)
            delegate: Item {
                id: celda
                required property var modelData
                required property int index
                width: rejilla.cellWidth; height: rejilla.cellHeight
                readonly property bool marcada: (b.teclado || campo.texto !== "") && b.elegido === index
                Rectangle {
                    anchors { fill: parent; margins: 4 }
                    radius: 24
                    color: celda.marcada ? Tema.alfa(Tema.acento, 0.22) : Tema.alfa(Tema.tinte, zc.containsMouse ? 0.10 : 0)
                    border.width: celda.marcada || zc.containsMouse ? 1 : 0
                    border.color: celda.marcada ? Tema.alfa(Tema.acento2, 0.65) : Tema.alfa(Tema.bordeVidrio, 0.38)
                    Behavior on color { MovColor { clave: "hover" } }
                    Behavior on border.color { MovColor { clave: "hover" } }
                    Onda { id: ondaAppB; radio: 24; color: Tema.brilloFin; fuerza: 0.22 }
                }
                Rectangle {
                    anchors.centerIn: icApp; width: 66; height: 66; radius: 33
                    color: Tema.alfa(Tema.enlace, (celda.marcada || zc.containsMouse) && Tema.conEfectos ? 0.20 : 0)
                    Behavior on color { MovColor { clave: "hover" } }
                }
                IconoImagen {
                    id: icApp
                    anchors.horizontalCenter: parent.horizontalCenter; y: 14
                    implicitSize: 52
                    scale: zc.pressed ? 0.93 : (celda.marcada || zc.containsMouse ? 1.07 : 1)
                    Behavior on scale { Mov { clave: zc.pressed ? "pulsar" : "hover"; curvaNombre: zc.pressed ? "calma" : "rebote" } }
                    transform: Translate {
                        y: (celda.marcada || zc.containsMouse) && !zc.pressed ? -4 : 0
                        Behavior on y { Mov { clave: "hover"; curvaNombre: "calma" } }
                    }
                    opacity: celda.modelData.instalar ? 0.55 : 1
                    source: celda.modelData.instalar ? Quickshell.iconPath(celda.modelData.instalar.icono, true)
                          : celda.modelData.app.juego ? Estado.iconoJuego(celda.modelData.app.juego) : IconosApps.de(celda.modelData.app.icon)
                }
                Loader {   // la que no está lleva un «+», y si no se conoce su ícono, uno de descarga; las demás no crean nada
                    anchors.fill: icApp; active: !!celda.modelData.instalar
                    sourceComponent: Item {
                        Icono { visible: String(icApp.source) === ""; anchors.centerIn: parent; nombre: "descargar"; lado: 34 }
                        Rectangle {
                            x: 34; y: 32; width: 22; height: 22; radius: 11; color: Tema.acento
                            Icono { anchors.centerIn: parent; nombre: "mas"; lado: 12; color: Tema.sobreAcento }
                        }
                    }
                }
                Texto {
                    anchors.horizontalCenter: parent.horizontalCenter; y: 72
                    width: parent.width - 14; horizontalAlignment: Text.AlignHCenter
                    text: celda.modelData.titulo; wrapMode: Text.Wrap; maximumLineCount: rejilla.tresLineas ? 3 : 2; elide: Text.ElideRight
                    estilo: "meta"; font.weight: celda.marcada ? 700 : 500; color: Tema.textoFuerte
                }
                MouseArea {
                    id: zc; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                    acceptedButtons: Qt.LeftButton | Qt.RightButton
                    onClicked: ev => {
                        if (ev.button === Qt.RightButton) {
                            b.elegido = celda.index
                            if (celda.modelData.instalar) { menu.abrir(celda, [{ texto: celda.modelData.titulo, icono: "mas", hacer: () => b.hacer(celda.index) }]); return }
                            menu.abrir(celda, [
                                { texto: Idioma.t("Abrir"), icono: "reproducir", hacer: () => b.hacer(celda.index) },
                                ...(celda.modelData.app.juego ? [] : [{ texto: Idioma.t("Fijar en el muelle"), icono: "mas", hacer: () => b.fijar(celda.index) },
                                    { texto: Idioma.t("Quitar del equipo…"), icono: "cerrar", hacer: () => { Estado.ordenes([["apps", "quitar", celda.modelData.app.name]], true); b.cerrar() } }])])
                        } else { ondaAppB.lanzar(ev.x, ev.y); b.hacer(celda.index) }
                    }
                }
            }
        }

        Texto {
            visible: b.resultados.length === 0
            width: parent.width; horizontalAlignment: Text.AlignHCenter; topPadding: 8; bottomPadding: 8
            text: !campo.texto && b.grupo === "Recientes" ? Idioma.t("Aún no abres apps desde aquí.")
                : campo.texto.trim().length > 1 && (pausaInstalar.running || buscaInstalar.running) ? Idioma.t("Buscando…") : Idioma.t("Nada coincide.")
            estilo: "base"; color: Tema.textoSecundario
        }

        // Pie: qué es el elegido, y cómo usarlo
        Row {
            width: parent.width; spacing: 12
            Texto { width: parent.width - ayuda.implicitWidth - 12; elide: Text.ElideRight; estilo: "meta"; color: Tema.textoSecundario
                    text: b.teclado || campo.texto ? ((b.resultados[b.elegido] || {}).sub || "") : "" }
            Texto { id: ayuda; estilo: "meta"; color: Tema.textoTenue
                    text: (b.resultados[b.elegido] || {}).instalar ? Idioma.t("Intro la instala")
                          : (b.resultados[b.elegido] || {}).esJuego
                          ? Idioma.t("Intro juega · Ctrl + ←/→ grupo") : Idioma.t("Intro abre · Ctrl + ←/→ grupo · Ctrl + Intro fija en el muelle") }
        }
    }
}
