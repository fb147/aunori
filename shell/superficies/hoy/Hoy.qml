// SPDX-License-Identifier: GPL-3.0-or-later
// «¿Qué haremos hoy?» (05 §19): al entrar a la sesión, antes del escritorio, en la pantalla del foco:
// un saludo, la pregunta y los entornos (y Escritorio libre), con el último usado ya elegido. Elegir
// un entorno abre su menú pequeño (Inicio y sus elementos); elegir abre lo que cada cosa usa. Todo
// llega despacio, como un mar en calma: el fondo de detrás (Fondo › Chispas) pone el velo, las
// chispas que el puntero aparta y que rodean la tarjeta elegida, y la onda al entrar. Las demás
// pantallas solo tienen el velo y las chispas. Teclado: ←/→, Enter (dos veces entra al último),
// 1–9 directo, Esc vuelve. Con movimiento reducido: solo fundidos breves, sin chispas ni lupa.
import QtQuick
import Quickshell
import Quickshell.Wayland
import Quickshell.Hyprland
import qs.comun
import qs.controles
import qs.superficies.fondo

PanelWindow {
    id: h
    required property var modelData
    screen: modelData
    readonly property bool principal: Llegada.pantalla === modelData.name
    visible: Llegada.fase !== ""
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.namespace: "aunori-hoy"
    WlrLayershell.keyboardFocus: principal && Llegada.activa ? WlrKeyboardFocus.Exclusive : WlrKeyboardFocus.None
    exclusionMode: ExclusionMode.Ignore
    anchors { top: true; bottom: true; left: true; right: true }
    color: "transparent"
    mask: Llegada.activa ? null : sinPuntero
    Region { id: sinPuntero }

    // la pantalla del selector: la del foco al llegar (o la primera, si Hyprland aún no lo dice)
    function fijar(forzar) {
        if (Llegada.fase === "" || Llegada.pantalla !== "") return
        if (Hyprland.focusedMonitor) Llegada.pantalla = Hyprland.focusedMonitor.name
        else if (forzar && Quickshell.screens.length) Llegada.pantalla = Quickshell.screens[0].name
    }
    Timer { interval: 600; running: Llegada.fase !== "" && Llegada.pantalla === ""; onTriggered: h.fijar(true) }
    // mientras se elige, las tarjetas van a la pantalla donde está el puntero: se apagan en una y llegan a la otra
    function mudarAqui() {
        if (h.principal || Llegada.pantalla === "" || (Llegada.fase !== "tarjetas" && Llegada.fase !== "llegada")) return
        Llegada.pantalla = h.modelData.name
    }
    property real aqui: principal ? 1 : 0
    Behavior on aqui { Mov { clave: h.principal ? "paneles" : "desvanecer"; curvaNombre: h.principal ? "entra" : "sale" } }

    readonly property var lista: (Llegada.sesionGuardada
        ? [{ id: "retomar", retomar: true, nombre: Idioma.t("Retomar sesión"), icono: "reiniciar", color: "" }]
        : []).concat(Estado.activos, [null])          // null: Escritorio libre
    readonly property real tw: Math.max(98, Math.min(176, (width - 150) / Math.max(1, lista.length)))
    property int fi: 0                    // tarjeta con el foco
    property int abierto: -1              // la del menú abierto
    property int fo: 0                    // opción con el foco
    property bool _tocado: false
    readonly property string propuesta: { void Estado.activos; void Estado.entornoUltimo; void Llegada.t0; void Llegada.sesionGuardada; return Llegada.propuesta() }
    property bool viva: false             // ya en su sitio: la lupa responde
    readonly property int semilla: { const d = new Date(); return d.getFullYear() * 400 + d.getMonth() * 32 + d.getDate() }
    property real escalaEntrada: 1
    property real margen: Llegada.activa && !Tema.reducido ? 1.02 : 1
    Behavior on margen { NumberAnimation { duration: Llegada.ms("fondo"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") } }
    signal arranco()

    function sincronizarPropuesta() {
        if (Llegada.activa && !_tocado && abierto < 0) fi = Math.max(0, lista.findIndex(x => (x ? x.id : "libre") === propuesta))
    }
    onListaChanged: sincronizarPropuesta()
    onPropuestaChanged: sincronizarPropuesta()

    function arrancar() {
        if (Llegada.fase !== "llegada") return
        fijar(false)
        viva = false; abierto = -1; fo = 0; _tocado = false; lupaX = -1; mezcla = 0
        fi = Math.max(0, lista.findIndex(x => (x ? x.id : "libre") === propuesta))
        arranco()
        entradaFondo.restart()
        vivir.interval = Llegada.ms("viva_pausa"); vivir.restart()
    }
    Component.onCompleted: arrancar()
    Connections {
        target: Llegada
        function onFaseChanged() { if (Llegada.fase === "llegada") h.arrancar(); if (Llegada.activa && h.principal) teclas.forceActiveFocus() }
    }
    onPrincipalChanged: if (principal && Llegada.activa) teclas.forceActiveFocus()
    Timer { id: vivir; onTriggered: h.viva = true }

    // ── Qué abre cada opción ──
    function colorDe(e) { return (!e || e.retomar) ? Tema.acento : (e.color && e.color.indexOf("#") === 0 ? Qt.color(e.color) : Tema.elemento(e.color)) }
    function resumenGuardada() {
        const g = Llegada.sesionGuardada
        if (!g) return ""
        const n = g.total || (g.ventanas || []).length
        const base = Idioma.n(n, "1 ventana", "{n} ventanas")
        const partes = (g.siglas || []).slice(0, 3)
        if (!partes.length && g.libre) partes.push(Idioma.t("Libre"))
        return partes.length ? base + " · " + partes.join(", ") : base
    }
    function iconoDe(app) {
        const bin = (app || "").split(" ")[0]
        if (!bin) return ""
        const d = Estado.entrada(app)
        return Quickshell.iconPath(d ? d.icon : bin, "application-x-executable")
    }
    function rol(r) { const a = Estado.atajos.find(x => x.id === "rol-" + r && x.activo && x.app); return a ? a.app : "" }
    function opciones(e) {
        if (!e) return []
        const juegos = e.plantilla === "juegos"
        const os = [{ t1: Idioma.t("Inicio"), t2: juegos ? Idioma.t("tu biblioteca, sin abrir nada") : Idioma.t("solo el Inicio, sin abrir nada"),
                      icono: e.icono || "casa", chips: [], tipo: "inicio" }]
        for (const x of Estado.elementosDe(e.numero)) {
            let t2 = "", chips = []
            const ti = juegos ? Estado.tiendaDe(x) : null
            if (ti) { t2 = Idioma.t("abre {app}", { app: ti.nombre }); chips = [iconoDe(ti.app || ti.lanzar)] }
            else if (juegos) t2 = Idioma.t("solo su escritorio")
            else if ((x.arranque || []).length) t2 = Idioma.t("abre lo que tiene al empezar")
            else if ((x.apps || []).length) { t2 = Idioma.t("abre sus apps"); chips = x.apps.slice(0, 3).map(iconoDe) }
            else { t2 = Idioma.t("abre su carpeta y el navegador"); chips = [iconoDe(rol("archivos") || "dolphin"), iconoDe(rol("navegador"))] }
            os.push({ t1: x.nombre, t2: t2, sigla: x.sigla, chips: chips.filter(c => c), tipo: "elemento", elemento: x })
        }
        return os
    }

    // ── Elegir ──
    function carta(k) { return cartas.itemAt(k) }
    function rectDe(k) { const c = carta(k); if (!c) return Qt.rect(0, 0, 0, 0); const p = filas.mapToItem(h.contentItem, c.x, c.y); return Qt.rect(p.x, p.y, c.width, c.height) }
    function abrir(k) {
        const e = lista[k], r = rectDe(k)
        if (!e) { entrar({ tipo: "libre" }, r.x + r.width / 2, r.y + r.height / 2); return }
        if (e.retomar) { entrar({ tipo: "retomar" }, r.x + r.width / 2, r.y + r.height / 2); return }
        const col = colorDe(e)
        abierto = k; fo = 0; _tocado = true; menu.opciones = opciones(e); menu.color = col
        Llegada.fase = "submenu"
        colocar()
        Llegada.rect = Qt.rect(r.x, r.y - 6, r.width, r.height)
        Llegada.colEnt = Tema.mezcla(col, Tema.blanco, 0.32)
        Llegada.junta = true; Llegada.tinte = true
    }
    function colocar() {
        if (abierto < 0) return
        const r = rectDe(abierto), w = menu.implicitWidth, hh = menu.implicitHeight, cx = r.x + r.width / 2
        const izq = Math.max(16, Math.min(width - w - 16, cx - w / 2))
        const abajo = r.y + r.height + 14 + hh <= height - 12
        menu.arriba = !abajo
        menu.x = izq; menu.y = abajo ? r.y + r.height + 14 : Math.max(12, r.y - 18 - hh)
        menu.flechaX = cx - izq
    }
    onWidthChanged: colocar()
    onHeightChanged: colocar()
    function cerrarMenu() {
        if (Llegada.fase !== "submenu") return
        abierto = -1; Llegada.fase = "tarjetas"
        Llegada.junta = false; Llegada.tinte = false
    }
    function elegirOp() {
        if (Llegada.fase !== "submenu" || abierto < 0) return
        const o = menu.opciones[fo], it = menu.rep.itemAt(fo)
        const p = it ? it.mapToItem(h.contentItem, it.width / 2, it.height / 2) : Qt.point(width / 2, height / 2)
        entrar(o.tipo === "inicio" ? { tipo: "inicio", entorno: lista[abierto] } : { tipo: "elemento", entorno: lista[abierto], elemento: o.elemento }, p.x, p.y)
    }
    function entrar(x, ox, oy) { Llegada.entrar(x, ox, oy) }

    // ── Fondo vivo + velo + chispas encima de ventanas (sirve en llegada real y en vista previa) ──
    Item {
        id: fondoHoy
        anchors.fill: parent
        opacity: Llegada.velo
        visible: opacity > 0.001
        Item {
            anchors.fill: parent
            scale: h.margen * h.escalaEntrada
            transform: Translate { x: -h.px * 22; y: -h.py * 16 }
            Escena {
                anchors.fill: parent
                sol: Tema.sol; clima: Tema.clima; semilla: h.semilla
                rachas: false   // aquí el aliento se ve lleno: es la bienvenida del día
                vivo: Tema.profundidad && Tema.nivel !== "ninguno" && Estado.energia.perfil !== "ahorro"
            }
        }
        Rectangle { id: veloNegro; anchors.fill: parent; color: Tema.fondo; opacity: 0; visible: opacity > 0.001 }
    }
    ParallelAnimation {
        id: entradaFondo
        NumberAnimation { target: veloNegro; property: "opacity"; from: 1; to: 0; duration: Llegada.ms("negro"); easing.type: Easing.InOutQuad }
        NumberAnimation { target: h; property: "escalaEntrada"; from: Tema.reducido ? 1 : 1.02; to: 1; duration: Llegada.ms("fondo")
                          easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
    }
    Chispas { anchors.fill: parent; pantalla: h.modelData.name }

    // ── El puntero (para las chispas y el paralaje) y la lupa, cada cuadro ──
    HoverHandler {
        id: puntero
        onPointChanged: Llegada.raton = { pantalla: h.modelData.name, x: point.position.x, y: point.position.y, dentro: hovered }
        onHoveredChanged: { if (!hovered) Llegada.raton = { pantalla: h.modelData.name, x: point.position.x, y: point.position.y, dentro: false }; else h.mudarAqui() }
    }
    MouseArea { anchors.fill: parent; onClicked: h.cerrarMenu() }
    property real px: 0; property real py: 0
    property real lupaX: -1; property real mezcla: 0; property real lupaO: -1; property real mezclaO: 0
    function acercar(k, dt) { return 1 - Math.pow(1 - k, dt) }
    FrameAnimation {
        running: h.visible
        onTriggered: {
            const dt = Math.min(3, frameTime * 60), r = Llegada.raton, aqui = r.pantalla === h.modelData.name && r.dentro
            const sigue = aqui && Llegada.activa && !Tema.reducido, q = h.acercar(0.03, dt)
            h.px += ((sigue ? r.x / h.width - 0.5 : 0) - h.px) * q
            h.py += ((sigue ? r.y / h.height - 0.5 : 0) - h.py) * q
            if (!h.principal || Tema.reducido) return
            // las tarjetas: crecen según la distancia del puntero a su centro en reposo (coseno), como el muelle
            const o = filas.mapToItem(h.contentItem, 0, 0), n = cartas.count, R = h.tw * 1.65
            const sobre = aqui && r.y > o.y - 30 && r.y < o.y + filas.height + 30 && r.x > o.x && r.x < o.x + filas.width
            const cf = carta(h.fi), meta = sobre ? r.x : (cf ? o.x + cf.x + cf.width / 2 : h.width / 2)
            h.lupaX = h.lupaX < 0 ? meta : h.lupaX + (meta - h.lupaX) * h.acercar(sobre ? 0.5 : 0.17, dt)
            h.mezcla += ((h.viva && Llegada.fase === "tarjetas" ? 1 : 0) - h.mezcla) * h.acercar(0.17, dt)
            const qs = h.acercar(0.26, dt), qt = h.acercar(0.18, dt)
            for (let k = 0; k < n; k++) {
                const c = carta(k); if (!c) continue
                const d = Math.abs(h.lupaX - (o.x + c.x + c.width / 2)), f = d >= R ? 0 : 0.5 + 0.5 * Math.cos(Math.PI * d / R)
                const inclina = c.sobre && Llegada.fase === "tarjetas"
                c.lupaS += (1 + 0.075 * h.mezcla * f - c.lupaS) * qs
                c.lupaY += (-9 * h.mezcla * f - c.lupaY) * qs
                c.giroX += ((inclina ? (0.5 - c.py) * 6 : 0) - c.giroX) * qt
                c.giroY += ((inclina ? (c.px - 0.5) * 7 : 0) - c.giroY) * qt
            }
            // el menú: una lupa más leve
            const mo = menu.mapToItem(h.contentItem, 0, 0), ls = []
            const sobreM = aqui && r.y > mo.y - 16 && r.y < mo.y + menu.height + 16 && r.x > mo.x && r.x < mo.x + menu.width
            const of = menu.rep.itemAt(h.fo), metaO = sobreM ? r.x : (of ? mo.x + menu.fila.x + of.x + of.width / 2 : 0)
            h.lupaO = h.lupaO < 0 ? metaO : h.lupaO + (metaO - h.lupaO) * h.acercar(sobreM ? 0.5 : 0.17, dt)
            h.mezclaO += ((Llegada.fase === "submenu" ? 1 : 0) - h.mezclaO) * h.acercar(0.17, dt)
            for (let j = 0; j < menu.rep.count; j++) {
                const it = menu.rep.itemAt(j); if (!it) { ls.push(1); continue }
                const cy = mo.y + menu.fila.y + it.y + it.height / 2
                const mismaFila = !sobreM || Math.abs(r.y - cy) < it.height * 0.9
                const d = Math.abs(h.lupaO - (mo.x + menu.fila.x + it.x + it.width / 2)), Ro = it.width * 1.4
                const f = (!mismaFila || d >= Ro) ? 0 : 0.5 + 0.5 * Math.cos(Math.PI * d / Ro), prev = (menu.lupas[j] || 1)
                ls.push(prev + (1 + 0.05 * h.mezclaO * f - prev) * qs)
            }
            menu.lupas = ls
        }
    }

    // ── Lo que se ve (solo en la pantalla del selector; al mudarse, sube 14 px y aparece) ──
    Item {
        anchors.fill: parent
        opacity: h.aqui
        visible: opacity > 0.01
        transform: Translate { y: (1 - h.aqui) * 14 }
    Item {
        id: escena
        anchors.fill: parent
        opacity: Llegada.activa ? 1 : 0
        scale: Llegada.activa ? 1 : 1.025
        Behavior on opacity { NumberAnimation { duration: Llegada.ms("salir"); easing.type: Easing.InOutQuad } }
        Behavior on scale { NumberAnimation { duration: Llegada.ms("salir") * 1.4; easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") } }
        transform: Translate { x: h.px * 6; y: h.py * 4 }

        Column {
            anchors.centerIn: parent
            anchors.verticalCenterOffset: -h.height * 0.02
            spacing: 0
            Texto {
                id: saludo
                anchors.horizontalCenter: parent.horizontalCenter
                estilo: "control"; color: Tema.textoSecundario; font.letterSpacing: 0.7
                text: Idioma.t("{saludo} · {fecha}", { saludo: h.textoSaludo(), fecha: Idioma.fechaLarga(new Date()) })
                property real a: 0
                opacity: a
                transform: Translate { y: (1 - saludo.a) * 5 }
                SequentialAnimation {
                    id: animSaludo
                    PropertyAction { target: saludo; property: "a"; value: 0 }
                    PauseAnimation { duration: Llegada.ms("meta_pausa") }
                    NumberAnimation { target: saludo; property: "a"; to: 1; duration: Llegada.ms("meta"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
                }
                Connections { target: h; function onArranco() { animSaludo.restart() } }
            }
            Item { width: 1; height: 12 }
            Pregunta { anchors.horizontalCenter: parent.horizontalCenter; hoy: h }
            Item { width: 1; height: h.height < 800 ? 32 : 48 }
            Row {
                id: filas
                anchors.horizontalCenter: parent.horizontalCenter
                spacing: h.width < 1100 ? 12 : 18
                Repeater {
                    id: cartas
                    model: h.lista
                    HoyTarjeta {
                        id: c
                        required property var modelData
                        required property int index
                        width: h.tw
                        entorno: modelData
                        subtitulo: !modelData ? Idioma.t("sin entorno, todo suelto")
                                 : modelData.retomar ? h.resumenGuardada()
                                 : (Estado.elementosDe(modelData.numero).map(x => x.nombre).join(" · ") || Estado.cuantos(0, modelData.plantilla))
                        foco: h.fi === index && Llegada.fase !== "llegada"
                        elegida: h.abierto === index
                        apagada: h.abierto >= 0 && h.abierto !== index
                        ultimo: (modelData ? modelData.id : "libre") === h.propuesta
                        onEncima: if (Llegada.fase === "tarjetas") { h._tocado = true; h.fi = index }
                        onPulsada: {
                            h._tocado = true
                            if (Llegada.fase === "tarjetas") { h.fi = index; h.abrir(index) }
                            else if (Llegada.fase === "submenu") { if (index === h.abierto) h.cerrarMenu(); else { h.fi = index; h.abrir(index) } }
                        }
                        SequentialAnimation {
                            id: animC
                            PropertyAction { target: c; property: "aparecer"; value: 0 }
                            PauseAnimation { duration: Llegada.ms("tarjeta_pausa") + c.index * Llegada.ms("tarjeta_paso") }
                            NumberAnimation { target: c; property: "aparecer"; to: 1; duration: Llegada.ms("tarjeta"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
                        }
                        Connections { target: h; function onArranco() { animC.restart() } }
                        Component.onCompleted: if (Llegada.fase === "llegada") animC.restart(); else aparecer = 1
                    }
                }
            }
        }
        HoyMenu {
            id: menu
            abierto: Llegada.fase === "submenu" && h.abierto >= 0
            fo: h.fo
            maxAncho: Math.max(320, h.width - 50)
            onEnfocar: j => h.fo = j
            onElegir: j => { h.fo = j; h.elegirOp() }
            onImplicitWidthChanged: h.colocar()
            onImplicitHeightChanged: h.colocar()
        }
        Pistas { hoy: h }
    }
    }

    function textoSaludo() {   // como el de Inicio
        const hr = new Date().getHours(), n = Estado.nombreUsuario
        if (hr < 5 || hr >= 19) return n ? Idioma.t("Buenas noches, {nombre}", { nombre: n }) : Idioma.t("Buenas noches")
        if (hr < 12) return n ? Idioma.t("Buenos días, {nombre}", { nombre: n }) : Idioma.t("Buenos días")
        return n ? Idioma.t("Buenas tardes, {nombre}", { nombre: n }) : Idioma.t("Buenas tardes")
    }

    // ── Teclado ──
    Item {
        id: teclas
        focus: true
        Keys.onPressed: ev => {
            const n = h.lista.length, k = ev.key
            if (Llegada.fase === "tarjetas") {
                if (k === Qt.Key_Right) { h._tocado = true; h.fi = (h.fi + 1) % n }
                else if (k === Qt.Key_Left) { h._tocado = true; h.fi = (h.fi + n - 1) % n }
                else if (k === Qt.Key_Return || k === Qt.Key_Enter || k === Qt.Key_Down || k === Qt.Key_Space) { h._tocado = true; h.abrir(h.fi) }
                else if (k >= Qt.Key_1 && k <= Qt.Key_9 && k - Qt.Key_1 < n) { h._tocado = true; h.fi = k - Qt.Key_1; h.abrir(h.fi) }
            } else if (Llegada.fase === "submenu") {
                const m = menu.opciones.length
                if (k === Qt.Key_Right) h.fo = (h.fo + 1) % m
                else if (k === Qt.Key_Left) h.fo = (h.fo + m - 1) % m
                else if (k === Qt.Key_Return || k === Qt.Key_Enter || k === Qt.Key_Space) h.elegirOp()
                else if (k === Qt.Key_Escape || k === Qt.Key_Up) h.cerrarMenu()
            }
            ev.accepted = true
        }
    }
}
