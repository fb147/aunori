// SPDX-License-Identifier: GPL-3.0-or-later
// El muelle por dentro (05 §8): cápsula flotante centrada de 64 px a 8 px del borde inferior; íconos de 44,
// separación 8; lupa hasta 138 % (radio 140 px, 160 ms).
// Dentro de un elemento, a la izquierda su tramo (su carpeta y sus apps) y una línea; luego las apps del entorno de
// esta pantalla (solo las instaladas); en Juegos, sus tiendas y sus juegos; al final el (+) «Fijar una app».
// Cuando no cabe: los íconos se encogen, hasta 30 px; si ni así, los últimos van en «+N». Nada se sale ni se pierde.
// Fluido a cualquier frecuencia: la lupa sale de la distancia del puntero a los centros en reposo (sin bucle entre el
// puntero y lo que crece) y se enciende o apaga entera con una sola envolvente; los íconos se escalan en la gráfica;
// la cápsula no lleva halo ni sombra que recalcular.
import QtQuick
import Quickshell
import qs.comun
import qs.controles

Item {
    id: v
    property string pantalla
    property real anchoPantalla: 1280
    property var mapa: ({})
    readonly property alias capsula: capsula

    // ── lo que lleva ──
    readonly property var lugar: mapa.lugar || ({ tipo: "inicio" })
    readonly property var elemento: lugar.tipo === "grupo" ? Estado.elementoEn(mapa.entorno || 1, lugar.posicion) : null
    readonly property bool deJuegos: Estado.entorno(mapa.entorno || 1).plantilla === "juegos"
    // En Juegos los lanzadores van en su propio tramo: no se repiten entre las apps
    property var apps: Estado.muelleDe(mapa.entorno || 1).filter(a => !deJuegos || !Estado.tiendas.some(t => t.app === a.app || t.lanzar === a.app))
    // El tramo del elemento: su carpeta y sus apps propias (06 §6.2)
    property var tramo: elemento ? [{ id: "", nombre: Idioma.t("Carpeta de {nombre}", { nombre: elemento.nombre }), app: "", carpeta: true }]
        .concat((elemento.apps || []).map(a => ({ id: "", nombre: (Estado.entrada(a) || { name: a }).name, app: a }))) : []
    // En Juegos, después de las apps: todos los juegos instalados, de cualquier tienda; cada uno se abre
    // en los escritorios de la suya
    property var lanzadores: deJuegos ? Estado.tiendas.filter(t => t.instalada).map(t => ({ id: "", nombre: t.nombre, app: t.app, tienda: t })) : []
    property var juegos: deJuegos ? Estado.juegos.map(j => ({ id: "", nombre: j.nombre, app: "", juego: j })) : []
    readonly property var todo: tramo.concat(apps).concat(lanzadores).concat(juegos)
    // el Repeater solo se rehace si cambia lo que muestra: escritorios.json se reescribe con cada
    // ventana y antes cada escritura destruía y volvía a crear todos los íconos
    property var todoEstable: []
    readonly property string _firma: JSON.stringify(todo)
    on_FirmaChanged: todoEstable = todo
    Component.onCompleted: todoEstable = todo
    readonly property int finApps: tramo.length + apps.length
    // una línea tras cada tramo con algo después: elemento | entorno | tiendas | juegos
    readonly property var cortes: {
        const t = [tramo.length, apps.length, lanzadores.length, juegos.length], c = []
        let fin = 0
        for (let i = 0; i < t.length; i++) { fin += t[i]; if (t[i] && t.slice(i + 1).some(n => n)) c.push(fin - 1) }
        return c.filter(x => x < visibles.length)
    }

    // ── cuánto cabe ──  en reposo: 12 + (íconos y el (+)) × 44 + separaciones de 8 + 17 por cada línea + 12
    readonly property real cabe: anchoPantalla - 20 - 46          // 10 px a cada lado y lo que crece la lupa
    readonly property real menor: 30 / 44
    function _mide(n, extra, u) { return 24 + 17 * 3 + ((n + 1 + extra) * 52 - 8) * u }     // con todas las líneas, para no medir dos veces
    readonly property real u: Math.max(menor, Math.min(1, (cabe - _mide(todoEstable.length, 0, 0)) / ((todoEstable.length + 1) * 52 - 8)))
    readonly property int cuantos: {
        const n = todoEstable.length
        if (_mide(n, 0, u) <= cabe + 0.5) return n
        let k = n
        while (k > 1 && _mide(k, 1, u) > cabe) k--
        return k
    }
    readonly property var visibles: todoEstable.slice(0, cuantos)
    readonly property var resto: todoEstable.slice(cuantos)
    readonly property real paso: 52 * u
    readonly property real anchoReposo: 24 + (visibles.length + 1 + (resto.length ? 1 : 0)) * paso - 8 * u + 17 * cortes.length

    // ── la lupa ──  en coordenadas del centro del muelle: no depende de lo que crece
    readonly property bool _sobre: sobre.hovered
    property real punteroX: _sobre ? sobre.point.scenePosition.x - v.width / 2 : (foco ? _punteroTeclado : 0)
    property real _punteroTeclado: 0
    Behavior on punteroX { enabled: v.foco && !v._sobre; Mov { clave: "lupa"; curvaNombre: "entra" } }
    property real mezcla: (_sobre || foco) ? 1 : 0
    Behavior on mezcla { Mov { clave: "lupa"; curvaNombre: v.mezcla > 0.5 ? "calma" : "entra" } }
    function centroReposo(i) { return 12 + i * paso + 22 * u + 17 * cortes.filter(c => c < i).length - anchoReposo / 2 }
    function lupa(i) {
        if (mezcla <= 0.001) return 1
        const d = Math.abs(punteroX - centroReposo(i))
        return d >= 140 ? 1 : 1 + mezcla * 0.38 / u * (0.5 + 0.5 * Math.cos(Math.PI * d / 140))     // encogidos crecen más: se siguen viendo bien
    }

    // Super + W: ←/→ eligen (la lupa la sigue), Intro abre, Esc sale
    readonly property bool foco: Estado.focoMuelle === pantalla
    readonly property int paradas: visibles.length + (resto.length ? 1 : 0)
    property int elegido: 0
    onFocoChanged: { if (foco) { elegido = 0; teclas.forceActiveFocus(); v.verElegido() } }
    onElegidoChanged: if (foco) verElegido()
    function verElegido() { v._punteroTeclado = centroReposo(elegido) }
    FocusScope {
        id: teclas
        width: 1; height: 1
        focus: v.foco
        Keys.onPressed: ev => {
            Estado.teclaUsada()
            const n = Math.max(1, v.paradas)
            if (ev.key === Qt.Key_Left || (ev.key === Qt.Key_Tab && ev.modifiers & Qt.ShiftModifier) || ev.key === Qt.Key_Backtab) v.elegido = (v.elegido - 1 + n) % n
            else if (ev.key === Qt.Key_Right || ev.key === Qt.Key_Tab) v.elegido = (v.elegido + 1) % n
            else if (ev.key === Qt.Key_Return || ev.key === Qt.Key_Enter || ev.key === Qt.Key_Space) {
                const it = rep.itemAt(v.elegido), alResto = v.elegido === v.visibles.length && v.resto.length > 0
                Estado.soltarTeclado()
                if (alResto) v.verResto(); else if (it) it.icono.activar()
            } else if (ev.key === Qt.Key_Escape) Estado.soltarTeclado()
            ev.accepted = true
        }
    }

    // Clic derecho en una app (09 §3.1): ventana nueva aquí, quitar del muelle (con Deshacer), todas las apps, editar
    MenuVidrio { id: menu }
    function menuDe(item, app, delEntorno) {
        const ent = Estado.entorno(mapa.entorno || 1)
        const ops = []
        if (app.juego) ops.push({ texto: Idioma.t("Jugar"), icono: "reproducir", hacer: () => Estado.jugar(app.juego) },
                                { texto: Idioma.t("Misiones y notas"), icono: "estrella", hacer: () => { Jugando.id = app.juego.id; Estado.alternarPanel("misiones") } })
        else if (app.tienda) ops.push({ texto: Idioma.t("Actualizar juegos"), icono: "reiniciar", hacer: () => Estado.contarJuegos(true) })
        else if (!app.carpeta) ops.push({ texto: Idioma.t("Ventana nueva aquí"), icono: "ventana", hacer: () => Estado.nueva(app.app) })
        // su ventana en el escritorio a la vista: a Libre, o de Libre a su sitio
        // (Hyprland busca la ventana de esa clase en el escritorio a la vista de esta pantalla)
        if (item.ventanas > 0) {
            const lua = "AUNORI.escritorios.a_libre_app(" + JSON.stringify(item.clase) + ", " + JSON.stringify((Estado.entrada(app.app) || {}).startupClass || "") + ", " + JSON.stringify(v.pantalla) + ")"
            ops.push({ texto: v.lugar.tipo === "libre" ? Idioma.t("Regresarla a su escritorio") : Idioma.t("Mandar a Libre"), icono: "ventana", hacer: () => Estado.hypr(lua) })
        }
        if (delEntorno) ops.push({ texto: Idioma.t("Quitar del muelle"), icono: "menos", hacer: () => Estado.orden(["entorno", "editar", ent.id, "muelle", "-" + app.clave]) })
        ops.push("-")
        ops.push({ texto: Idioma.t("Todas las apps"), icono: "apps", hacer: () => Estado.alternarPanel("apps") })
        ops.push({ texto: Idioma.t("Editar el muelle…"), icono: "lapiz", hacer: () => Estado.editar(v.pantalla, "muelle") })
        menu.abrir(item, ops)
    }
    // Los que no caben, en un menú; en Juegos, los primeros y la biblioteca entera
    function verResto() {
        const imagen = x => x.juego ? Estado.iconoJuego(x.juego) : Quickshell.iconPath((Estado.entrada(x.app) || { icon: "" }).icon || x.app.split(" ")[0].toLowerCase(), "application-x-executable")
        const abrir = x => () => { if (x.juego) Estado.jugar(x.juego); else if (x.tienda) Estado.irA((x.tienda.elementos || [])[0], v.pantalla)
                                   else Estado.hypr(x.id ? "AUNORI.atajos.correr(" + JSON.stringify(x.id) + ")" : "AUNORI.atajos.abrir(" + JSON.stringify(x.app) + ")") }
        const ops = resto.slice(0, 12).map(x => ({ texto: x.nombre, imagen: imagen(x), hacer: abrir(x) }))
        if (resto.length > 12) ops.push("-", juegos.length ? { texto: Idioma.t("Toda la biblioteca"), icono: "mando", hacer: () => Estado.alternarPanel("juegos") }
                                                           : { texto: Idioma.t("Todas las apps"), icono: "apps", hacer: () => Estado.alternarPanel("apps") })
        menu.abrir(botonResto, ops)
    }

    // sombra ligera en dos capas (sin MultiEffect: la cápsula cambia de ancho con la lupa)
    Repeater {
        model: Tema.conEfectos ? [{ m: 3, a: 0.10 }, { m: 8, a: 0.05 }] : []
        Rectangle {
            required property var modelData
            anchors { horizontalCenter: capsula.horizontalCenter; top: capsula.top; topMargin: 6 - modelData.m }
            width: capsula.width + 2 * modelData.m; height: capsula.height + 2 * modelData.m
            radius: capsula.radio + modelData.m
            color: Tema.alfa(Tema.sombra, modelData.a)
            opacity: capsula.opacity
            transform: Translate { y: entrada.y }
        }
    }
    Vidrio {
        // entrada a la sesión (04 §6.4): 12 px desde su borde, en 480 ms, a partir de los 200 ms
        transform: Translate { id: entrada; y: 12 }
        SequentialAnimation {
            running: true
            PauseAnimation { duration: Tema.tiempo("entrada_pausa") }
            NumberAnimation { target: entrada; property: "y"; to: 0; duration: Tema.tiempo("entrada_piezas"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") }
        }
        id: capsula
        // en el modo editar, el editor nace de aquí y el muelle se aparta (09 §2.2)
        opacity: Estado.editando === v.pantalla ? 0 : 1
        Behavior on opacity { NumberAnimation { duration: Tema.tiempo("desvanecer") } }
        anchors { bottom: parent.bottom; bottomMargin: 8; horizontalCenter: parent.horizontalCenter }
        width: fila.implicitWidth + 24
        height: 64
        radio: Tema.modoSereno ? 32 : 24
        alfa: Tema.alfaBarra
        flotante: false
        elevado: true
        // dentro de la cápsula (ancestro de los íconos): los MouseArea de los íconos no le roban el
        // puntero; el margen cubre lo que los íconos crecidos sobresalen por arriba
        HoverHandler { id: sobre; margin: 20 }

        Row {
            id: fila
            anchors { left: parent.left; leftMargin: 12; bottom: parent.bottom; bottomMargin: 10 + 22 * (1 - v.u) }
            spacing: 8 * v.u
            Repeater {
                id: rep
                model: v.visibles
                Item {
                    required property var modelData
                    required property int index
                    property alias icono: icono
                    readonly property bool corte: v.cortes.indexOf(index) >= 0
                    width: icono.width + (corte ? 17 : 0); height: icono.height
                    anchors.bottom: parent.bottom
                    IconoApp {
                        id: icono
                        anchors.bottom: parent.bottom
                        pantalla: v.pantalla
                        app: modelData.app
                        nombre: modelData.nombre
                        idAtajo: modelData.id
                        carpeta: modelData.carpeta === true
                        juego: modelData.juego || null
                        tienda: modelData.tienda || null
                        base: v.u
                        escala: v.u * v.lupa(index)
                        elegidaTeclado: v.foco && v.elegido === index
                        // a los 280 ms, sus ventanas encima; el centro en reposo no baila con la lupa
                        onEncima: dentro => Estado.hoverBarra("app", dentro, v.pantalla, { posicion: modelData.app, nombre: modelData.nombre, x: v.anchoPantalla / 2 + v.centroReposo(index) })
                        onMenuPedido: v.menuDe(icono, modelData, index >= v.tramo.length && index < v.finApps)
                    }
                    Rectangle {   // la línea entre el tramo del elemento y el del entorno
                        visible: parent.corte
                        x: icono.width + (17 - 1) / 2; width: 1; height: 34 * v.u
                        anchors.verticalCenter: parent.verticalCenter
                        color: Tema.alfa(Tema.textoFuerte, 0.22)
                    }
                }
            }
            Rectangle {   // los que no caben
                id: botonResto
                visible: v.resto.length > 0
                readonly property bool marcado: zr.containsMouse || (v.foco && v.elegido === v.visibles.length)
                width: 44 * v.u; height: 44 * v.u; radius: 13 * v.u
                anchors.bottom: parent.bottom
                color: Tema.alfa(Tema.tinte, marcado ? 0.18 : 0.09)
                Behavior on color { MovColor { clave: "hover" } }
                Toque { pulsado: zr.pressed }
                Texto { anchors.centerIn: parent; text: "+" + v.resto.length; estilo: "meta"; font.weight: 700; color: Tema.textoFuerte }
                MouseArea { id: zr; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: v.verResto() }
            }
            Item {
                width: 44 * v.u; height: 44 * v.u
                anchors.bottom: parent.bottom
                BotonMas {   // la caja de 46 alineada con los íconos; su etiqueta va debajo
                    anchors { top: parent.top; topMargin: -1; horizontalCenter: parent.horizontalCenter }
                    scale: v.u; transformOrigin: Item.Top
                    etiqueta: v.apps.length ? Idioma.t("Fijar una app en el muelle") : Idioma.t("Fija aquí las apps")
                    etiquetaFija: v.apps.length === 0
                    onPulsado: Estado.editar(v.pantalla, "muelle")
                }
            }
        }
    }
}
