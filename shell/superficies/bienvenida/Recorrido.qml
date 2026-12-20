// SPDX-License-Identifier: GPL-3.0-or-later
// Recorrido de 10 pasos (09 §6.2): velo de sombra con un hueco alrededor de lo señalado
// y un anillo que late. La tarjeta trae una animación de lo que pasa (Demo) y un «Pruébalo»: el velo no
// bloquea, así que se puede hacer de verdad; al hacerlo se marca «¡Eso es!» y avanza solo.
// → o Intro avanzan, ← retrocede, Esc cierra.
import QtQuick
import Quickshell
import Quickshell.Wayland
import qs.comun
import qs.controles

PanelWindow {
    id: r
    required property var modelData
    screen: modelData
    property string pantallaFijada: ""
    readonly property bool abierto: Estado.recorrido > 0 && modelData.name === r.pantallaFijada
    visible: abierto || velo.opacity > 0.01
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.namespace: "aunori-recorrido"
    WlrLayershell.keyboardFocus: abierto ? WlrKeyboardFocus.OnDemand : WlrKeyboardFocus.None   // los atajos siguen
    Region { id: soloTarjeta; item: tarjeta }
    Region { id: sinPuntero }
    mask: abierto ? soloTarjeta : sinPuntero      // solo la tarjeta toma el puntero: lo señalado se puede usar
    exclusionMode: ExclusionMode.Ignore
    anchors { top: true; bottom: true; left: true; right: true }
    color: "transparent"

    readonly property string elementos: { const m = Estado.modelo(Estado.entorno(Estado.pantalla(modelData.name).entorno || 1).plantilla); return Idioma.t((m && m.elementos) || "Elementos") }
    readonly property var pasos: [
        { c: "entornos", d: "entornos", i: "casa", t: Idioma.t("Entornos: un escritorio para cada parte de tu vida"), p: "entorno",
          x: Idioma.t("Escuela, Trabajo, Juegos… Cada entorno trae su Inicio, sus apps y sus {elementos}. Cambiar de entorno es cambiar de contexto sin cerrar nada.", { elementos: r.elementos.toLowerCase() }),
          h: Idioma.t("Pruébalo: Super + Ctrl + ↓, o pasa el puntero por el nombre del entorno.") },
        { c: "entornos", d: "escritorios", i: "apps", t: Idioma.t("Inicio, grupos y Libre"), p: "lugar",
          x: Idioma.t("La casa es Inicio. Cada elemento abierto tiene su grupo: primero su propio Inicio (su casita, con sus exámenes, entregas y carpetas) y luego sus escritorios 1, 2, 3… Libre está siempre al final para lo suelto."),
          h: Idioma.t("Pruébalo: Super + Alt + → o un clic en «Li».") },
        { c: "lateral", d: "lateral", i: "libro", t: Idioma.t("Barra lateral: {elementos}", { elementos: r.elementos.toLowerCase() }), p: "grupo",
          x: Idioma.t("Acerca el puntero y se despliega con los nombres. Un clic abre su grupo, con sus apps y su carpeta; si ya estás ahí, abre su tarjeta con pendientes y horario. Clic derecho: ir, editar, quitar o cerrar su grupo. Con el teclado: Super + Alt + ↑/↓ elige y al soltar Super se abre; Super + Alt + ←/→ pasa entre los abiertos."),
          h: Idioma.t("Pruébalo: abre uno.") },
        { c: "muelle", d: "muelle", i: "apps", t: Idioma.t("Muelle"), p: "",
          x: Idioma.t("Las apps de este entorno, siempre con Archivos y Navegador; dentro de un elemento, también su carpeta. Un punto debajo: tiene ventanas abiertas. El (+) fija otra; clic derecho, más opciones."), h: "" },
        { c: "", d: "mover", i: "ventana", t: Idioma.t("Ordenar ventanas"), p: "",
          x: Idioma.t("Las ventanas se acomodan solas lado a lado. Super + flechas cambia de ventana y Super + Shift + flechas la mueve; en el borde pasan al escritorio de al lado, y si no hay, se crea uno. Super + Shift + V la deja flotando."), h: "" },
        { c: "isla", d: "isla", i: "calendario", t: Idioma.t("La isla"), p: "calendario",
          x: Idioma.t("La hora y lo que está pasando: lo próximo, la música, un temporizador. Al pasar el puntero o con un clic se abre el calendario."),
          h: Idioma.t("Pruébalo: pasa el puntero por la hora.") },
        { c: "estado", d: "centro", i: "wifi", t: Idioma.t("Centro de control"), p: "centro",
          x: Idioma.t("Wi-Fi, Bluetooth, sonido, brillo, energía y «No dormir» en un solo lugar."), h: Idioma.t("Pruébalo: un clic aquí o Super + T.") },
        { c: "rendimiento", d: "rendimiento", i: "pulso", t: Idioma.t("Rendimiento"), p: "rendimiento",
          x: Idioma.t("El perfil de energía, la CPU, la memoria y la temperatura de un vistazo. Un clic muestra el detalle, lo que más consume ahora y deja cambiar el perfil."),
          h: Idioma.t("Pruébalo: un clic aquí.") },
        { c: "editar", d: "editar", i: "lapiz", t: Idioma.t("Hazlo tuyo"), p: "editar",
          x: Idioma.t("Widgets, muelle, barra lateral, paisaje y fondo se cambian en el modo editar, a la vista y con Deshacer."), h: Idioma.t("Pruébalo: Super + E.") },
        { c: "widgets", d: "inicio", i: "estrella", t: Idioma.t("Listo"), p: "",
          x: Idioma.t("Super + 0 te trae a Inicio. Super + F8 muestra todos los atajos, y este recorrido vive en Ajustes › Sistema."), h: "" }]
    readonly property int total: pasos.length
    readonly property var paso: pasos[Math.max(0, Math.min(total - 1, Estado.recorrido - 1))]
    // «Pruébalo»: lo de antes del paso, y si ya se hizo
    property var antes: ({})
    function foto() { const p = Estado.pantalla(modelData.name); antes = { e: p.entorno, l: JSON.stringify(p.lugar || {}) } }
    readonly property bool hayElementos: Estado.elementosDe(Estado.pantalla(modelData.name).entorno || 1).length > 0
    readonly property bool prueba: paso.p !== "" && (paso.p !== "grupo" || hayElementos)
    readonly property bool hecho: {
        if (!abierto || !prueba) return false
        const p = Estado.pantalla(modelData.name)
        switch (paso.p) {
        case "entorno": return antes.e !== undefined && p.entorno !== antes.e
        case "lugar": return antes.l !== undefined && JSON.stringify(p.lugar || {}) !== antes.l
        case "grupo": return (p.lugar || {}).tipo === "grupo" && JSON.stringify(p.lugar || {}) !== antes.l
        case "calendario": return !!Estado.panel && Estado.panel.nombre === "calendario"
        case "centro": return !!Estado.panel && Estado.panel.nombre === "centro"
        case "rendimiento": return !!Estado.panel && Estado.panel.nombre === "rendimiento"
        case "editar": return Estado.editando !== ""
        }
        return false
    }
    onHechoChanged: if (hecho) avanzar.restart()
    Timer { id: avanzar; interval: 1500; onTriggered: { if (!r.hecho) return
            if (r.paso.p === "calendario" || r.paso.p === "centro" || r.paso.p === "rendimiento") Estado.panel = null
            if (r.paso.p === "editar") Estado.salirEditor()
            r.siguiente() } }
    property var hueco: null
    function medir() { hueco = Estado.marca(paso.c, modelData.name) }
    onAbiertoChanged: if (abierto) { tarjeta.forceActiveFocus(); medir(); foto() }
    Connections { target: Estado; function onRecorridoChanged() {
        if (Estado.recorrido > 0 && !r.pantallaFijada) r.pantallaFijada = Estado.pantallaFoco || (Quickshell.screens[0] ? Quickshell.screens[0].name : "")
        else if (Estado.recorrido === 0) r.pantallaFijada = ""
        if (r.abierto) { r.medir(); r.foto() }
    } }
    Timer { interval: 400; repeat: true; running: r.abierto; onTriggered: r.medir() }   // lo señalado puede moverse (el muelle crece)

    function siguiente() { if (Estado.recorrido < total) Estado.recorrido++; else { Estado.pistaVista(["lateral", "muelle", "libre"]); cerrar() } }
    function atras() { if (Estado.recorrido > 1) Estado.recorrido-- }
    function cerrar() { Estado.recorrido = 0 }

    readonly property real hx: hueco ? hueco.x - 8 : width / 2
    readonly property real hy: hueco ? hueco.y - 8 : height / 2
    readonly property real hw: hueco ? hueco.w + 16 : 0
    readonly property real hh: hueco ? hueco.h + 16 : 0

    // Velo con hueco: un marco enorme cuyo borde interior es el hueco (radio 22)
    Item {
        id: velo
        anchors.fill: parent
        opacity: r.abierto ? 1 : 0
        Behavior on opacity { Mov { clave: "paneles"; curvaNombre: r.abierto ? "entra" : "sale" } }
        Behavior on height { Mov { clave: "paneles"; curvaNombre: "entra" } }
        readonly property real b: 4000
        Rectangle {
            x: r.hx - velo.b; y: r.hy - velo.b
            width: r.hw + 2 * velo.b; height: r.hh + 2 * velo.b
            radius: 22 + velo.b
            color: "transparent"
            border.width: velo.b
            border.color: Tema.alfa(Tema.sombra, 0.62)
            Behavior on x { NumberAnimation { duration: Tema.tiempo("recorrido"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") } }
            Behavior on y { NumberAnimation { duration: Tema.tiempo("recorrido"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") } }
            Behavior on width { NumberAnimation { duration: Tema.tiempo("recorrido"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") } }
            Behavior on height { NumberAnimation { duration: Tema.tiempo("recorrido"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") } }
        }
        // anillo y halo
        Rectangle {
            id: anillo
            visible: !!r.hueco
            x: r.hx; y: r.hy; width: r.hw; height: r.hh; radius: 22
            color: "transparent"; border.width: 2; border.color: Tema.acento2
            Behavior on x { NumberAnimation { duration: Tema.tiempo("recorrido"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") } }
            Behavior on y { NumberAnimation { duration: Tema.tiempo("recorrido"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") } }
            Behavior on width { NumberAnimation { duration: Tema.tiempo("recorrido"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") } }
            Behavior on height { NumberAnimation { duration: Tema.tiempo("recorrido"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") } }
            Rectangle { anchors.fill: parent; anchors.margins: -5; radius: 27; color: "transparent"; border.width: 5; border.color: Tema.alfa(Tema.acento2, 0.25) }
            Rectangle {   // el segundo filo, que respira: se abre apenas y se apaga, sin saltos
                id: late
                anchors.centerIn: parent
                width: parent.width; height: parent.height; radius: 22
                color: "transparent"; border.width: 2; border.color: Tema.acento2
                SequentialAnimation {
                    running: r.abierto && Tema.conEfectos && !Tema.reducido; loops: Animation.Infinite
                    ParallelAnimation {
                        NumberAnimation { target: late; property: "scale"; from: 1; to: 1.07; duration: Tema.tiempo("anillo"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
                        NumberAnimation { target: late; property: "opacity"; from: 0.8; to: 0; duration: Tema.tiempo("anillo"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
                    }
                    PauseAnimation { duration: Tema.tiempo("anillo_pausa") }
                }
            }
        }
    }

    // La tarjeta, al lado de lo señalado
    Vidrio {
        id: tarjeta
        width: Math.min(parent.width - 40, Tema.ancho(380)); height: cont.implicitHeight + 36
        radio: 24; elevado: true; flotante: true
        opacity: r.abierto ? 1 : 0
        Behavior on opacity { Mov { clave: "paneles"; curvaNombre: r.abierto ? "entra" : "sale" } }
        Behavior on height { Mov { clave: "paneles"; curvaNombre: "entra" } }
        // debajo o encima de lo señalado; si no cabe en ninguno (la barra lateral, alta), al lado.
        // Siempre dentro de la pantalla: sus botones tienen que verse
        readonly property bool cabeAbajo: r.hy + r.hh + 18 + height <= r.height - 16
        readonly property bool cabeArriba: r.hy - height - 18 >= 16
        readonly property bool abajo: cabeAbajo && (!cabeArriba || r.hy + r.hh / 2 < r.height / 2)
        readonly property bool alLado: !!r.hueco && !cabeAbajo && !cabeArriba
        readonly property bool izquierda: r.hx + r.hw / 2 > r.width / 2
        x: Math.max(16, Math.min(r.width - width - 16, !r.hueco ? r.width / 2 - width / 2
            : alLado ? (izquierda ? r.hx - width - 18 : r.hx + r.hw + 18) : r.hx + r.hw / 2 - width / 2))
        y: Math.max(16, Math.min(r.height - height - 16, !r.hueco ? r.height / 2 - height / 2
            : alLado ? r.hy + r.hh / 2 - height / 2 : (abajo ? r.hy + r.hh + 18 : r.hy - height - 18)))
        Behavior on x { NumberAnimation { duration: Tema.tiempo("recorrido"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") } }
        Behavior on y { NumberAnimation { duration: Tema.tiempo("recorrido"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") } }
        focus: r.abierto
        Keys.onPressed: ev => {
            if (ev.key === Qt.Key_Right || ev.key === Qt.Key_Return || ev.key === Qt.Key_Enter) { r.siguiente(); ev.accepted = true }
            else if (ev.key === Qt.Key_Left) { r.atras(); ev.accepted = true }
            else if (ev.key === Qt.Key_Escape) { r.cerrar(); ev.accepted = true }
        }
        Column {
            id: cont
            x: 18; y: 18; width: parent.width - 36; spacing: 10
            Row { width: parent.width; spacing: 10
                Icono { nombre: r.paso.i; lado: 22; anchors.verticalCenter: parent.verticalCenter }
                Texto { width: parent.width - 32; wrapMode: Text.WordWrap; text: r.paso.t; estilo: "titulo_panel"; color: Tema.textoFuerte; anchors.verticalCenter: parent.verticalCenter } }
            Demo { width: parent.width; tipo: r.paso.d; corre: r.abierto }
            Texto { width: parent.width; wrapMode: Text.WordWrap; text: r.paso.x; estilo: "base"; color: Tema.texto }
            Rectangle {   // «Pruébalo» y, al hacerlo, «¡Eso es!»
                visible: r.prueba && r.paso.h !== ""
                width: parent.width; height: pr.implicitHeight + 16; radius: 12
                color: r.hecho ? Tema.alfa(Tema.exito, 0.22) : Tema.alfa(Tema.acento, 0.14)
                border.width: 1; border.color: r.hecho ? Tema.exito : Tema.alfa(Tema.acento, 0.5)
                Behavior on color { ColorAnimation { duration: Tema.tiempo("hover") } }
                Row { id: pr; x: 10; anchors.verticalCenter: parent.verticalCenter; spacing: 8; width: parent.width - 20
                    Icono { nombre: r.hecho ? "hecho" : "dedo"; lado: 16; anchors.verticalCenter: parent.verticalCenter }
                    Texto { width: parent.width - 24; wrapMode: Text.WordWrap; estilo: "meta"; font.weight: 600; color: Tema.textoFuerte
                            text: r.hecho ? Idioma.t("¡Eso es!") : r.paso.h } }
            }
            Texto { visible: r.paso.c !== "" && !r.hueco; width: parent.width; wrapMode: Text.WordWrap; estilo: "meta"; color: Tema.textoSecundario
                    text: Idioma.t("Ahora no está a la vista: aparece en su momento.") }
            Item {
                width: parent.width; height: 34
                Row { anchors.verticalCenter: parent.verticalCenter; spacing: 6
                    Repeater { model: r.total
                        Rectangle { required property int index; width: index === Estado.recorrido - 1 ? 16 : 6; height: 6; radius: 3
                                    color: index < Estado.recorrido ? Tema.acento : Tema.alfa(Tema.textoFuerte, 0.18)
                                    Behavior on width { NumberAnimation { duration: Tema.tiempo("desvanecer") } } } } }
                Row { anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; spacing: 8
                    Boton { mini: true; tipo: "secundario"; texto: Estado.recorrido > 1 ? Idioma.t("Atrás") : Idioma.t("Saltar"); onPulsado: Estado.recorrido > 1 ? r.atras() : r.cerrar() }
                    Boton { mini: true; texto: Estado.recorrido < r.total ? Idioma.t("Siguiente") : Idioma.t("Listo"); onPulsado: r.siguiente() } }
            }
        }
    }
}
