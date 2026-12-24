// SPDX-License-Identifier: GPL-3.0-or-later
// Ajustes (05 §16): una ventana normal, con lateral con buscador y las 20 páginas. Hyprland la
// acomoda en mosaico como a cualquier app: se mueve de escritorio, se pone al lado del navegador o
// flota (entonces, de 960 × 680). Cada control pasa por una acción del motor (07); si falla, el error se dice en
// su misma fila. Lo que puede dejar el equipo inservible se aplica con cuenta atrás de 15 s.
import QtQuick
import Quickshell
import Quickshell.Wayland
import qs.comun
import qs.controles
import "indice.js" as Indice

FloatingWindow {
    id: aj
    readonly property bool abierto: !!Estado.ajustesVentana
    visible: abierto
    title: Idioma.t("Ajustes")
    implicitWidth: 960; implicitHeight: 680
    minimumSize: Qt.size(640, 440)
    color: "transparent"
    // cerrada desde Hyprland (Super+Q, la X de la vista): trata la cuenta atrás igual que Esc y sincroniza el estado
    onVisibleChanged: if (!visible) { mantener(); if (Estado.ajustesVentana) Estado.ajustesVentana = null }
    // pedida otra vez estando abierta (otra página, un aviso): se trae al frente donde esté
    function traer() { Estado.hypr("hl.dispatch(hl.dsp.focus({ window = 'title:^" + aj.title.replace(/'/g, "") + "$' })); AUNORI.escritorios.ajustes_con_sitio()") }
    readonly property bool franja: width < 480      // con más ventanas al lado: la lista se queda en sus íconos

    readonly property var paginas: Indice.PAGINAS
    property string pagina: "red"
    property string resaltada: ""             // fila buscada: brilla 1.6 s
    onResaltadaChanged: if (resaltada !== "") limpiaResaltada.restart(); else limpiaResaltada.stop()
    Timer { id: limpiaResaltada; interval: 2200; onTriggered: aj.resaltada = "" }
    // la fila buscada se trae a la vista
    function mostrar(it) {
        const p = it.mapToItem(hoja.contentItem, 0, 0)
        hoja.contentY = Math.max(0, Math.min(hoja.contentHeight - hoja.height, p.y - 60))
    }
    // lo que se despliega bajo el borde (las copias, una guía) sube a la vista; si no cabe entero, desde su principio
    function asomar(it) { asoma.it = it; asoma.restart() }
    Timer {
        id: asoma
        property Item it: null
        interval: 40                          // ya acomodado: las columnas miden al dibujar
        onTriggered: {
            if (!it) return
            const y = it.mapToItem(hoja.contentItem, 0, 0).y, abajo = y + it.height
            if (y >= hoja.contentY && abajo <= hoja.contentY + hoja.height) return
            sube.to = Math.max(0, Math.min(hoja.contentHeight - hoja.height, y - 10, Math.max(abajo + 10 - hoja.height, y < hoja.contentY ? 0 : hoja.contentY)))
            sube.restart()
        }
    }
    NumberAnimation { id: sube; target: hoja; property: "contentY"; duration: Tema.tiempo("contenido"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") }
    function llegar() {
        if (!abierto) return
        pagina = Estado.ajustesVentana.pagina || pagina
        resaltada = ""
        resaltada = Estado.ajustesVentana.fila || ""
        leer()
        busca.texto = ""
        if (!resaltada) (franja ? lista : busca).forceActiveFocus()
    }
    Component.onCompleted: if (abierto) llegar()
    Connections { target: Estado; function onAjustesVentanaChanged() { const ya = aj.visible; aj.llegar(); if (ya && aj.abierto) traer() } }

    // ── Estado leído del motor ──
    property var est: ({})
    property string errorLector: ""
    Pedido {
        id: lector
        onRespuesta: (ok, mensaje, datos) => {
            if (ok) aj.est = datos
            aj.errorLector = ok ? "" : mensaje || Idioma.t("No se pudo leer el estado del equipo.")
            if (aj._relee) { aj._relee = false; aj.leer() }
        }
    }
    // si llega un cambio mientras se lee, se vuelve a leer al terminar: nunca queda un estado viejo
    property bool _relee: false
    signal hecha(string fila, bool ok)
    function leer() { if (!lector.pedir(["ajustes", "estado"])) _relee = true }

    // ── Cambios: uno a la vez, con su error en la fila ──
    property var errores: ({})
    property var ocupadas: ({})
    property var cola: []
    Pedido {
        id: orden
        property string fila: ""
        property bool cuenta: false
        onRespuesta: (ok, mensaje, datos) => {
            const er = Object.assign({}, aj.errores), oc = Object.assign({}, aj.ocupadas)
            delete oc[fila]
            if (ok) delete er[fila]; else er[fila] = mensaje || Idioma.t("No se pudo.")
            aj.errores = er; aj.ocupadas = oc
            aj.hecha(fila, ok)
            if (ok && cuenta) { aj.cuentaFila = fila; aj.cuentaId = datos.registro || ""; aj.segundos = 15; reloj.start() }
            aj.leer()
            if (aj.cola.length) { const s = aj.cola[0]; aj.cola = aj.cola.slice(1); aj._correr(s) }
        }
    }
    function _correr(s) { orden.fila = s.fila; orden.cuenta = s.cuenta; orden.pedir(s.args) }
    // args: ["entrada", "touchpad", "natural", "sí"]; fila: el id de la fila (para su error)
    function hacer(args, fila, cuenta) {
        const oc = Object.assign({}, ocupadas); oc[fila || ""] = true; ocupadas = oc
        const s = { args: args, fila: fila || "", cuenta: cuenta === true }
        if (orden.ocupado) cola = cola.concat([s]); else _correr(s)
    }

    // Cuenta atrás de 15 s (05 §16, condición 4): si no se mantiene, se deshace solo
    property string cuentaFila: ""
    property string cuentaId: ""          // la línea del registro que se deshace (no «lo último»: pudo llegar otra)
    property int segundos: 0
    Timer {
        id: reloj; interval: 1000; repeat: true
        onTriggered: { aj.segundos--; if (aj.segundos <= 0) { stop(); aj.cuentaFila = ""; aj.hacer(["accion", "deshacer"].concat(aj.cuentaId ? [aj.cuentaId] : []), "") } }
    }
    function mantener() { reloj.stop(); cuentaFila = "" }

    function cerrar() { mantener(); Estado.ajustesVentana = null }

    // el vidrio llena la ventana; las esquinas, la sombra y la animación de abrir las pone Hyprland
    Vidrio {
        id: caja
        anchors.fill: parent
        radio: 0
        elevado: true
        // vidrio elevado, como todo lo que flota: tan transparente como una app inactiva (03 §5.2)
        focus: aj.abierto
        // ── Teclado: buscador → lista (↓) → página (→, Tab, Intro); Esc vuelve un nivel ──
        function enPagina(it) { for (let x = it; x; x = x.parent) if (x === carga) return true; return false }
        function aLista() {
            if (!busca.texto) lista.currentIndex = Math.max(0, aj.paginas.findIndex(x => x.id === aj.pagina))
            else lista.currentIndex = 0
            lista.forceActiveFocus()
        }
        function aPagina() {
            if (!carga.item || aj.resaltada !== "") return
            const nx = carga.item.nextItemInFocusChain(true)
            if (nx && caja.enPagina(nx)) { nx.forceActiveFocus(Qt.TabFocusReason) }
        }
        // al volver a la ventana se lee otra vez: mientras, pudo cambiar algo en una terminal, un módulo o una app
        readonly property bool enFrente: Window.active
        property real _leido: 0
        onEnFrenteChanged: {
            if (!enFrente) _leido = Date.now()
            else if (_leido > 0 && Date.now() - _leido > 2000) aj.leer()
        }
        // el control elegido siempre a la vista
        readonly property Item foco: Window.activeFocusItem
        onFocoChanged: {
            // mientras se guarda un valor la fila se desactiva y el foco pasa un instante a la página entera:
            // eso no se trae a la vista (subía al principio y luego bajaba de golpe al control)
            if (!foco || !enPagina(foco) || foco === carga || foco === carga.item || foco.height >= hoja.height) return
            const p = foco.mapToItem(hoja.contentItem, 0, 0)
            if (p.y < hoja.contentY + 10) hoja.contentY = Math.max(0, p.y - 40)
            else if (p.y + foco.height > hoja.contentY + hoja.height - 10)
                hoja.contentY = Math.max(0, Math.min(hoja.contentHeight - hoja.height, p.y + foco.height - hoja.height + 40))
        }
        Keys.onPressed: ev => {
            const it = caja.foco
            if (ev.key === Qt.Key_F && (ev.modifiers & Qt.ControlModifier)) { if (!aj.franja) busca.forceActiveFocus(); ev.accepted = true; return }
            if (ev.key === Qt.Key_Escape) {
                if (it && caja.enPagina(it)) caja.aLista()
                else if (busca.texto) { busca.texto = ""; busca.forceActiveFocus() }
                else aj.cerrar()
                ev.accepted = true; return
            }
            // ↑/↓ que ningún control usó: recorren la página
            if ((ev.key === Qt.Key_Up || ev.key === Qt.Key_Down) && it && caja.enPagina(it)) {
                const nx = it.nextItemInFocusChain(ev.key === Qt.Key_Down)
                if (nx && caja.enPagina(nx)) nx.forceActiveFocus(Qt.TabFocusReason)
                else if (ev.key === Qt.Key_Up) caja.aLista()
                ev.accepted = true
            }
        }

        // ── Lateral: buscador y páginas ──
        Item {
            id: lado
            width: aj.franja ? 60 : Math.min(Math.round(aj.width * 0.4), Tema.ancho(aj.width < 900 ? 222 : 272)); height: parent.height   // ventana angosta: más lugar a la página; texto grande: más ancho
            Rectangle { anchors.fill: parent; anchors.margins: 6; radius: 22; color: Tema.alfa(Tema.tinte, 0.05) }
            Column {
                id: cabezaLado
                visible: !aj.franja
                x: 16; y: 18; width: parent.width - 32; spacing: 10
                Texto { text: Idioma.t("Ajustes"); estilo: "titulo_panel"; color: Tema.textoFuerte; leftPadding: 4 }
                Campo { id: busca; width: parent.width; icono: "buscar"; pista: Idioma.t("Buscar un ajuste")
                        Component.onCompleted: if (aj.abierto && !aj.resaltada) forceActiveFocus()
                        // ↓ baja a la lista; Intro abre el primer resultado
                        alTeclear: ev => {
                            if (ev.key === Qt.Key_Down) { caja.aLista(); ev.accepted = true }
                            else if ((ev.key === Qt.Key_Return || ev.key === Qt.Key_Enter) && busca.texto && lista.count) {
                                const r = lista.model[0]; aj.pagina = r.id; aj.resaltada = ""; aj.resaltada = r.filaClave || r.fila || ""; busca.texto = ""
                                if (!aj.resaltada) Qt.callLater(caja.aPagina)
                                ev.accepted = true
                            }
                        } }
            }
            ListView {
                id: lista
                anchors { left: parent.left; right: parent.right; top: aj.franja ? parent.top : cabezaLado.bottom; bottom: parent.bottom; leftMargin: 10; rightMargin: 10; topMargin: aj.franja ? 14 : 10; bottomMargin: 10 }
                clip: true; spacing: 2
                boundsBehavior: Flickable.StopAtBounds
                model: { void Idioma.rev; return busca.texto ? Indice.buscar(busca.texto, s => Idioma.t(s), Indice.ocultas(aj.est)) : aj.paginas }
                keyNavigationEnabled: true
                highlightFollowsCurrentItem: false
                layer.enabled: bordesLista.activa
                layer.effect: Desvanece { maskSource: bordesLista }
                // la página abierta (o la fila que elige el teclado) siempre a la vista, con sus vecinas
                NumberAnimation { id: sigueLista; target: lista; property: "contentY"; duration: Tema.tiempo("contenido"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") }
                function asomar() {
                    const i = busca.texto || activeFocus ? currentIndex : aj.paginas.findIndex(x => x.id === aj.pagina)
                    if (i < 0 || i >= count || height <= 0) return
                    sigueLista.stop(); const antes = contentY
                    for (const k of [Math.min(count - 1, i + 1), Math.max(0, i - 1), i]) positionViewAtIndex(k, ListView.Contain)
                    const meta = contentY
                    if (Math.abs(meta - antes) > 1) { contentY = antes; sigueLista.to = meta; sigueLista.restart() }
                }
                Rueda { onEmpieza: sigueLista.stop() }
                onCountChanged: Qt.callLater(asomar)
                onHeightChanged: Qt.callLater(asomar)
                Connections { target: aj; function onPaginaChanged() { Qt.callLater(lista.asomar) } }
                // con el teclado en la lista: ↑/↓ abren la página al instante; →, Tab o Intro entran a ella
                onCurrentIndexChanged: { if (activeFocus && !busca.texto && model[currentIndex]) { aj.resaltada = ""; aj.pagina = model[currentIndex].id } Qt.callLater(asomar) }
                Keys.onPressed: ev => {
                    if (ev.key === Qt.Key_Right || ev.key === Qt.Key_Tab || ev.key === Qt.Key_Return || ev.key === Qt.Key_Enter) {
                        const r = model[currentIndex]
                        aj.resaltada = ""
                        if (r) { aj.pagina = r.id; aj.resaltada = r.filaClave || r.fila || ""; busca.texto = "" }
                        if (!aj.resaltada) Qt.callLater(caja.aPagina)
                        ev.accepted = true
                    } else if (ev.key === Qt.Key_Up && currentIndex === 0) { busca.forceActiveFocus(); ev.accepted = true }
                }
                delegate: Rectangle {
                    id: filaLista
                    required property var modelData
                    required property int index
                    readonly property bool resultado: !!modelData.fila
                    AnilloFoco { radio: 12; mostrar: lista.activeFocus && filaLista.ListView.isCurrentItem }
                    readonly property bool sel: !resultado && modelData.id === aj.pagina
                    width: lista.width; height: Math.max(resultado ? 46 : 36, colFila.implicitHeight + 10); radius: 12
                    color: sel ? Tema.alfa(Tema.acento, 0.22) : (zl.containsMouse ? Tema.alfa(Tema.tinte, 0.08) : "transparent")
                    Behavior on color { MovColor { clave: "hover" } }
                    Toque { pulsado: zl.pressed; hundir: 0.97 }   // el toque de Aunori (04 §1.8)
                    Row {
                        x: aj.franja ? 12 : 10; width: parent.width - 20; anchors.verticalCenter: parent.verticalCenter; spacing: 10
                        Icono { nombre: modelData.icono || "ajustes"; lado: 16; anchors.verticalCenter: parent.verticalCenter }
                        Column {
                            id: colFila; visible: !aj.franja
                            width: parent.width - 26; anchors.verticalCenter: parent.verticalCenter
                            Texto { text: resultado ? modelData.fila : Idioma.t(modelData.titulo); estilo: "control"; color: Tema.textoFuerte
                                    font.weight: sel ? 700 : 400; width: parent.width; wrapMode: Text.WordWrap; maximumLineCount: 2; elide: Text.ElideRight }
                            Texto { visible: resultado; width: parent.width; elide: Text.ElideRight
                                    text: modelData.titulo; estilo: "meta"; color: Tema.textoSecundario }
                        }
                    }
                    MouseArea { id: zl; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                onClicked: { const r = modelData; aj.pagina = r.id; aj.resaltada = ""; aj.resaltada = r.filaClave || r.fila || ""; busca.texto = "" } }
                }
                Texto { visible: lista.count === 0; x: 6; y: 8; width: lista.width - 12; wrapMode: Text.WordWrap; estilo: "base"; color: Tema.textoSecundario
                        text: Idioma.t("Nada coincide con «{texto}». Prueba con otra palabra.", { texto: busca.texto }) }
            }
            MascaraBordes { id: bordesLista; hoja: lista; width: lista.width; height: lista.height; arribaPx: 26; abajoPx: 34 }
        }

        // ── Aviso si falló la lectura del estado ──
        Rectangle {
            id: bannerLector
            visible: aj.errorLector !== ""
            anchors { left: lado.right; right: parent.right; top: parent.top; topMargin: 18; leftMargin: 18; rightMargin: 22 }
            height: visible ? Math.max(44, msgLector.implicitHeight + 16) : 0
            radius: 14
            color: Tema.alfa(Tema.error, 0.14)
            border.width: 1; border.color: Tema.alfa(Tema.error, 0.40)
            Texto { id: msgLector; x: 14; anchors.verticalCenter: parent.verticalCenter
                    width: parent.width - btnReintentar.width - 36; wrapMode: Text.WordWrap; estilo: "meta"
                    color: Tema.textoFuerte; text: aj.errorLector }
            Boton { id: btnReintentar; mini: true; texto: Idioma.t("Reintentar"); anchors.right: parent.right; anchors.rightMargin: 10; anchors.verticalCenter: parent.verticalCenter
                    onPulsado: aj.leer() }
        }

        // ── La página ──
        Flickable {
            id: hoja
            anchors { left: lado.right; right: parent.right; top: bannerLector.visible ? bannerLector.bottom : parent.top; bottom: parent.bottom; margins: aj.franja ? 12 : 22; leftMargin: aj.franja ? 8 : 18; topMargin: bannerLector.visible ? 12 : 22 }
            contentHeight: carga.height + (aj.cuentaFila !== "" ? 80 : 20)
            layer.enabled: bordesHoja.activa
            layer.effect: Desvanece { maskSource: bordesHoja }
            clip: true
            boundsBehavior: Flickable.StopAtBounds
            Rueda { id: ruedaHoja }
            Loader {
                id: carga
                width: hoja.width - 10
                active: aj.visible
                source: aj.visible ? Qt.resolvedUrl("Pag" + (aj.paginas.find(p => p.id === aj.pagina) || aj.paginas[0]).archivo + ".qml") : ""   // una página desconocida: la primera
                onLoaded: { item.aj = aj; hoja.contentY = 0; carga.opacity = 0; subePagina.restart() }
                NumberAnimation { id: subePagina; target: carga; property: "opacity"; to: 1; duration: Tema.tiempo("contenido"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") }
            }
        }
        MascaraBordes { id: bordesHoja; hoja: hoja; anchors.fill: hoja; arribaPx: 26; abajoPx: 40 }
        Rectangle {
            id: barraScroll
            visible: hoja.visibleArea.heightRatio < 0.995
            anchors.right: hoja.right; anchors.rightMargin: 1
            width: 4; radius: 2
            y: hoja.y + hoja.visibleArea.yPosition * hoja.height
            height: Math.max(24, hoja.visibleArea.heightRatio * hoja.height)
            color: Tema.alfa(Tema.tinte, activa ? 0.35 : 0.16)
            opacity: activa ? 0.9 : 0.45
            readonly property bool activa: hoja.moving || ruedaHoja.activa || zs.containsMouse || zs.pressed
            Behavior on color { MovColor { clave: "hover" } }
            Behavior on opacity { Mov { clave: "hover" } }
            MouseArea {     // se toma y se arrastra; la zona es más ancha que la barra
                id: zs
                property real desde: 0
                anchors { fill: parent; leftMargin: -8; rightMargin: -6 }
                hoverEnabled: true
                onPressed: m => desde = mapToItem(hoja, 0, m.y).y - barraScroll.y + hoja.y
                onPositionChanged: m => { if (pressed) hoja.contentY = Math.max(0, Math.min(hoja.contentHeight - hoja.height,
                    (mapToItem(hoja, 0, m.y).y - desde) / hoja.height * hoja.contentHeight)) }
            }
        }

        // Barra de la cuenta atrás
        Vidrio {
            opacity: aj.cuentaFila !== "" ? 1 : 0
            visible: opacity > 0.01
            enabled: aj.cuentaFila !== ""
            anchors { horizontalCenter: hoja.horizontalCenter; bottom: parent.bottom; bottomMargin: 18 }
            width: fc.implicitWidth + 28; height: 48; radio: 24; elevado: true
            transform: Translate {
                y: aj.cuentaFila !== "" ? 0 : 10
                Behavior on y { Mov { clave: "paneles"; curvaNombre: aj.cuentaFila !== "" ? "entra" : "sale" } }
            }
            Behavior on opacity { Mov { clave: "desvanecer"; curvaNombre: aj.cuentaFila !== "" ? "entra" : "sale" } }
            Row {
                id: fc
                anchors.centerIn: parent; spacing: 12
                Texto { anchors.verticalCenter: parent.verticalCenter; estilo: "control"; color: Tema.textoFuerte
                        text: Idioma.t("¿Todo bien? Se deshace en {n} s", { n: Math.max(0, aj.segundos) }) }
                Boton { mini: true; tipo: "secundario"; texto: Idioma.t("Deshacer ya"); onPulsado: { aj.mantener(); aj.hacer(["accion", "deshacer"].concat(aj.cuentaId ? [aj.cuentaId] : []), "") } }
                Boton { mini: true; texto: Idioma.t("Mantener"); onPulsado: aj.mantener() }
            }
        }
    }
}
