// SPDX-License-Identifier: GPL-3.0-or-later
// Todas las apps (05 §12): toque corto de Super. Una cuadrícula de íconos con la
// búsqueda con foco al abrir. Sin escribir, por grupos (Recientes, Todas, Internet…; Ctrl + ←/→ o un
// clic los cambian); escribiendo, la mejor coincidencia primero. Las flechas recorren la cuadrícula,
// Intro abre, Ctrl + Intro o clic derecho › Fijar la ponen en el muelle, Esc cierra.
// Solo apps; el portapapeles es de la barra (Super + V).
import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import Quickshell.Widgets
import qs.comun
import qs.controles

PanelWindow {
    id: b
    required property var modelData
    screen: modelData
    readonly property bool abierto: !!Estado.buscador && Estado.buscador.pantalla === modelData.name
    visible: abierto || velo.opacity > 0.01
    // al cerrarse sigue visible mientras se desvanece: ya no toma el puntero
    mask: abierto ? null : sinPuntero
    Region { id: sinPuntero }
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.namespace: "aunori-buscador"
    WlrLayershell.keyboardFocus: abierto ? WlrKeyboardFocus.Exclusive : WlrKeyboardFocus.None
    exclusionMode: ExclusionMode.Ignore
    anchors { top: true; bottom: true; left: true; right: true }
    color: "transparent"

    property int elegido: 0
    // marcado solo tras usar las flechas o al escribir (Intro abre ese); al abrir, nada marcado
    property bool teclado: false
    function mover(i) { if (teclado) elegido = Math.max(0, Math.min(resultados.length - 1, i)); teclado = true }
    property string grupo: ""                 // Recientes · Todas · una categoría (solo sin escribir)

    function cerrar() { Estado.buscador = null }
    onAbiertoChanged: if (abierto) { campo.texto = ""; grupo = recientes.length ? "Recientes" : "Todas"; elegido = 0; teclado = false; campo.enfocar(); recRead.reload(); buscar() }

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
        const n = Estado.pantalla(modelData.name).entorno || 1
        Estado.ordenes([["entorno", "editar", String(n), "muelle", "+" + r.app.id]], true)
    }
    readonly property int columnas: 6
    function moverGrupo(d) {
        const i = grupos.indexOf(grupo)
        grupo = grupos[(Math.max(0, i) + d + grupos.length) % grupos.length]
        buscar()
    }

    // ── Resultados: [{ titulo, sub, app }] ──
    property var resultados: []
    function buscar() {
        const q = campo.texto.trim().toLowerCase()
        // empate: primero las que abres seguido
        const rec = a => { const i = recientes.indexOf(a); return i < 0 ? 99 : i }
        const l = q ? todas.map(a => ({ a: a, p: puntos(a, q) })).filter(x => x.p > 0).sort((x, y) => (y.p - x.p) || (rec(x.a) - rec(y.a))).map(x => x.a)
                : grupo === "Recientes" ? recientes
                : grupo === "Todas" || !grupo ? todas
                : todas.filter(a => categoria(a) === grupo)
        resultados = l.slice(0, 400).map(a => { const s = b.subJuego(a); return { titulo: a.name, sub: s || a.genericName || a.comment || "", app: a, esJuego: s !== "" } })
        elegido = 0
    }
    onRecientesChanged: if (abierto && grupo === "Recientes" && !campo.texto) buscar()

    function hacer(i) {
        const x = resultados[i]
        if (!x) return
        recordar(x.app)
        if (x.app.juego) Estado.jugar(x.app.juego)
        else if (x.app.runInTerminal) {
            const cmd = (x.app.execString || "").replace(/\s*%[UuFfikcdDnNvm]/g, "").trim()
            if (cmd) Estado.lanzar("kitty -e " + cmd); else x.app.execute()
        } else if (x.app.execString) Estado.abrir(x.app.execString); else x.app.execute()
        cerrar()
    }

    MenuVidrio { id: menu; lado: "abajo" }

    // ── Pantalla ──
    Rectangle {
        id: velo
        anchors.fill: parent
        color: Tema.velo
        opacity: b.abierto ? 0.45 : 0
        Behavior on opacity { NumberAnimation { duration: Tema.tiempo("paneles"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") } }
        MouseArea { anchors.fill: parent; enabled: b.abierto; onClicked: b.cerrar() }
    }

    Emergente {
        abierto: b.abierto
        familia: "centrada"
        anchors.horizontalCenter: parent.horizontalCenter
        y: Math.round(parent.height * 0.12)
        width: Math.min(parent.width - 40, Tema.ancho(780)); height: caja.implicitHeight + 40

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
                    Behavior on contentX { enabled: !gruposDesliza.dragging; Mov { clave: "hover"; curvaNombre: "entra" } }
                    Row {
                        id: gruposFila
                        spacing: 6
                        Repeater {
                            model: b.grupos
                            Chip { required property var modelData; filtro: true; texto: Idioma.t(modelData); elegido: b.grupo === modelData
                                   onPulsado: { b.grupo = modelData; b.buscar(); campo.enfocar() } }
                        }
                    }
                    WheelHandler { onWheel: ev => { gruposDesliza.contentX = Math.max(0, Math.min(gruposDesliza.contentWidth - gruposDesliza.width,
                                                    gruposDesliza.contentX - (ev.angleDelta.y || ev.angleDelta.x) / 2)) } }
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
                        source: celda.modelData.app.juego ? Estado.iconoJuego(celda.modelData.app.juego) : Quickshell.iconPath(celda.modelData.app.icon, "application-x-executable")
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
                                menu.abrir(celda, [
                                    { texto: Idioma.t("Abrir"), icono: "reproducir", hacer: () => b.hacer(celda.index) },
                                    ...(celda.modelData.app.juego ? [] : [{ texto: Idioma.t("Fijar en el muelle"), icono: "mas", hacer: () => b.fijar(celda.index) }])])
                            } else { ondaAppB.lanzar(ev.x, ev.y); b.hacer(celda.index) }
                        }
                    }
                }
            }

            Texto {
                visible: b.resultados.length === 0
                width: parent.width; horizontalAlignment: Text.AlignHCenter; topPadding: 8; bottomPadding: 8
                text: !campo.texto && b.grupo === "Recientes" ? Idioma.t("Aún no abres apps desde aquí.") : Idioma.t("Nada coincide.")
                estilo: "base"; color: Tema.textoSecundario
            }

            // Pie: qué es el elegido, y cómo usarlo
            Row {
                width: parent.width; spacing: 12
                Texto { width: parent.width - ayuda.implicitWidth - 12; elide: Text.ElideRight; estilo: "meta"; color: Tema.textoSecundario
                        text: b.teclado || campo.texto ? ((b.resultados[b.elegido] || {}).sub || "") : "" }
                Texto { id: ayuda; estilo: "meta"; color: Tema.textoTenue
                        text: (b.resultados[b.elegido] || {}).esJuego
                              ? Idioma.t("Intro juega · Ctrl + ←/→ grupo") : Idioma.t("Intro abre · Ctrl + ←/→ grupo · Ctrl + Intro fija en el muelle") }
            }
        }
    }
}
