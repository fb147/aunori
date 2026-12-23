// SPDX-License-Identifier: GPL-3.0-or-later
// Menú de apagado (05 §13, 04 §6.6): velo desenfocado y seis botones de 82 px. Nada viene elegido (con
// Super + Shift + Q, «Cerrar sesión»); ←/→ eligen, Intro ejecuta, Esc cancela; debajo, qué hará el elegido. Al elegir apagar,
// reiniciar o cerrar sesión: los demás se recogen hacia él, un velo «fondo» cubre todo con el
// emblema y la palabra, y se pide la orden al motor. Si una app quiere guardar, el motor no apaga:
// el velo se retira y llega el aviso. Con ↓, la píldora de la sesión de respaldo (02 §5.1).
import QtQuick
import QtQuick.Shapes
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import qs.comun
import qs.controles

PanelWindow {
    id: m
    required property var modelData
    screen: modelData
    readonly property bool abierto: Estado.apagado === modelData.name
    visible: abierto || velo.opacity > 0.01 || salida.opacity > 0.01
    // al cerrarse sigue visible mientras se desvanece: ya no toma el puntero
    mask: abierto ? null : sinPuntero
    Region { id: sinPuntero }
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.namespace: "aunori-apagado"
    WlrLayershell.keyboardFocus: abierto ? WlrKeyboardFocus.Exclusive : WlrKeyboardFocus.None
    exclusionMode: ExclusionMode.Ignore
    anchors { top: true; bottom: true; left: true; right: true }
    color: "transparent"

    readonly property var opciones: [
        { o: "bloquear", t: Idioma.t("Bloquear"), i: "candado", d: Idioma.t("Bloquea la pantalla; todo sigue abierto.") },
        { o: "suspender", t: Idioma.t("Suspender"), i: "luna", d: Idioma.t("Duerme gastando muy poco; vuelve al instante.") },
        { o: "hibernar", t: Idioma.t("Hibernar"), i: "hibernar", d: Idioma.t("Guarda todo y apaga del todo; vuelve como estaba.") },
        { o: "salir", t: Idioma.t("Cerrar sesión"), i: "salir", d: Idioma.t("Cierra tus apps con cuidado y vuelve a la pantalla de entrada."), w: Idioma.t("Cerrando sesión") },
        { o: "reiniciar", t: Idioma.t("Reiniciar"), i: "reiniciar", d: m.actualizado ? Idioma.t("Cierra tus apps con cuidado y vuelve a encender. Termina la actualización del sistema.") : Idioma.t("Cierra tus apps con cuidado y vuelve a encender."), w: Idioma.t("Reiniciando") },
        { o: "apagar", t: Idioma.t("Apagar"), i: "apagado", d: Idioma.t("Cierra tus apps con cuidado y apaga el equipo."), w: Idioma.t("Apagando") },
        { o: "respaldo", t: Idioma.t("Entrar a la sesión de respaldo"), i: "", d: Idioma.t("Un escritorio sencillo, por si Aunori falla. Cierra tus apps con cuidado y entra sin pedirte la contraseña."), w: Idioma.t("Pasando a la sesión de respaldo") }]
    readonly property int botones: opciones.length - 1        // la última va aparte, en su píldora
    property bool hayRespaldo: false                          // esta sesión la abrió «entrar»: sabe pasar a la otra
    property int elegido: -1                     // nada marcado hasta que el puntero o el teclado eligen
    readonly property int inicial: m.puedeHibernar === "na" || m.puedeHibernar === "no" ? 1 : 2
    function mover(d) { elegido = elegido < 0 || elegido >= botones ? inicial : (elegido + d + botones) % botones }
    function bajar() { if (hayRespaldo) elegido = botones }
    function subir() { if (elegido === botones) elegido = inicial }
    property string puedeHibernar: "yes"
    property bool actualizado: false            // se actualizó el núcleo que está corriendo: falta reiniciar (08 §5.2, regla 10)
    property string saliendo: ""                // la palabra del velo mientras se apaga
    property int elegidoFinal: -1
    property bool reabrir: true
    readonly property bool aplicaReabrir: elegido < 0 || !!(opciones[elegido] && opciones[elegido].w)

    function marcar() { elegido = opciones.findIndex(x => x.o === Estado.apagadoMarca) }     // -1 si no se pidió una
    Connections { target: Estado; function onApagadoMarcaChanged() { if (m.abierto && Estado.apagadoMarca && m.elegidoFinal < 0) m.marcar() } }
    onAbiertoChanged: if (!abierto) Estado.apagadoMarca = ""; else { marcar(); elegidoFinal = -1; saliendo = ""; reabrir = (Estado.ajustes.primer_uso || {}).reabrir !== false; consulta.running = true; teclas.forceActiveFocus() }
    Process {   // ¿hibernar está listo? (necesita swap; «inhibited» = algo lo impide ahora)
        id: consulta
        command: ["sh", "-c", "[ -e \"/usr/lib/modules/$(uname -r)/vmlinuz\" ] && [ ! -e /run/systemd/sleep.conf.d/95-aunori-nucleo.conf ] || echo actualizado;"
                  + " command -v niri >/dev/null && kill -0 \"$(cat \"$XDG_RUNTIME_DIR/aunori-entrada/pid\" 2>/dev/null)\" 2>/dev/null && echo respaldo;"
                  + " busctl call org.freedesktop.login1 /org/freedesktop/login1 org.freedesktop.login1.Manager CanHibernate"]
        stdout: StdioCollector { onStreamFinished: { m.actualizado = text.startsWith("actualizado"); m.hayRespaldo = /^respaldo$/m.test(text)
                                                     m.puedeHibernar = m.actualizado ? "na" : (text.match(/"(\w+)"/) || [, "yes"])[1] } }
    }
    function disponible(i) { return opciones[i].o !== "hibernar" || (puedeHibernar !== "na" && puedeHibernar !== "no") }
    function explicar(i) {
        if (opciones[i].o === "hibernar" && actualizado) return Idioma.t("El sistema se actualizó: reinicia antes de hibernar, o se perdería lo que tienes abierto.")
        if (opciones[i].o === "hibernar" && !disponible(i)) return Idioma.t("Ahora no se puede hibernar: falta un espacio de intercambio o el núcleo no lo permite (como el de Easy Anti-Cheat).")
        if (opciones[i].o === "hibernar" && puedeHibernar === "inhibited") return Idioma.t("Guarda todo y apaga del todo; vuelve como estaba. Ahora algo lo está deteniendo.")
        return opciones[i].d
    }
    function cerrar() { Estado.apagado = "" }
    function hacer(i) {
        if (!disponible(i) || elegidoFinal >= 0) return
        const x = opciones[i]
        elegidoFinal = i
        if (x.w) { saliendo = x.w; espera.start() }       // primero se recogen los demás
        else { cerrar(); orden.correr(x.o) }
    }
    Timer { id: espera; interval: Tema.tiempo("desvanecer"); onTriggered: orden.correr(m.opciones[m.elegidoFinal].o) }   // lo que tardan en recogerse
    Process {
        id: orden
        property bool _fp: false; property bool _fo: false; property bool _fe: false; property int _cod: 0
        function _fin() {
            if (!_fp || !_fo || !_fe) return
            _fp = false; _fo = false; _fe = false
            if (_cod === 0) return
            Avisos.propio((so.text + se.text).trim().split("\n").pop() || Idioma.t("No se pudo."), "", null, Idioma.t("No se apagó"))
            m.saliendo = ""; m.elegidoFinal = -1; m.cerrar()
        }
        function correr(o) {
            _fp = false; _fo = false; _fe = false
            const args = ["aunori", "sesion", o]
            if (m.opciones.some(x => x.o === o && x.w)) args.push(m.reabrir ? "reabrir" : "limpio")
            args.push("--origen", "shell", "--confirmado")
            command = args; running = true
        }
        stdout: StdioCollector { id: so; onStreamFinished: { orden._fo = true; orden._fin() } }
        stderr: StdioCollector { id: se; onStreamFinished: { orden._fe = true; orden._fin() } }
        onExited: code => { orden._cod = code; orden._fp = true; orden._fin() }
    }

    Item {
        id: teclas
        anchors.fill: parent
        focus: m.abierto
        Keys.onLeftPressed: m.mover(-1)
        Keys.onRightPressed: m.mover(1)
        Keys.onTabPressed: m.mover(1)
        Keys.onBacktabPressed: m.mover(-1)
        Keys.onDownPressed: m.bajar()
        Keys.onUpPressed: m.subir()
        Keys.onReturnPressed: if (m.elegido >= 0) m.hacer(m.elegido)
        Keys.onEnterPressed: if (m.elegido >= 0) m.hacer(m.elegido)
        Keys.onSpacePressed: if (m.elegido >= 0) m.hacer(m.elegido)
        Keys.onEscapePressed: m.cerrar()
        Keys.onPressed: ev => {
            if (ev.key === Qt.Key_R && !m.saliendo && m.elegidoFinal < 0) {
                m.reabrir = !m.reabrir
                ev.accepted = true
            }
        }
    }

    Rectangle {
        id: velo
        anchors.fill: parent
        color: Tema.velo
        // Hyprland desenfoca la capa solo donde pasa de 0.20 (ignore_alpha): el velo arranca ya en 0.24,
        // así el desenfoque llega con el clic y no salta a mitad del fundido
        opacity: 0
        states: State { name: "abierto"; when: m.abierto; PropertyChanges { target: velo; opacity: 0.72 } }
        transitions: [
            Transition { to: "abierto"
                SequentialAnimation {
                    PropertyAction { target: velo; property: "opacity"; value: 0.24 }
                    NumberAnimation { target: velo; property: "opacity"; duration: Tema.tiempo("paneles"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
                } },
            Transition { from: "abierto"
                NumberAnimation { target: velo; property: "opacity"; duration: Tema.tiempo("desvanecer"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("sale") } }
        ]
        MouseArea { anchors.fill: parent; enabled: m.abierto && !m.saliendo; onClicked: m.cerrar() }
    }

    Column {
        anchors.centerIn: parent
        spacing: 30
        opacity: m.abierto ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: Tema.tiempo(m.abierto ? "contenido" : "desvanecer"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva(m.abierto ? "entra" : "sale") } }

        Row {
            id: fila
            anchors.horizontalCenter: parent.horizontalCenter
            spacing: 26
            Repeater {
                model: m.opciones.slice(0, m.botones)
                Column {
                    id: b
                    required property var modelData
                    required property int index
                    readonly property bool marcado: m.elegido === index
                    readonly property bool listo: m.disponible(index)
                    readonly property bool final_: m.elegidoFinal === index
                    readonly property bool recoger: m.elegidoFinal >= 0 && !final_
                    spacing: 12
                    // llegan una a una y se asientan; al elegir, se recogen hacia el elegido. La entrada y la
                    // recogida son dos números aparte: con un Behavior sobre la opacidad, cada cuadro de la
                    // entrada lo reiniciaba y las opciones aparecían casi un segundo tarde
                    property real _entra: m.abierto ? 1 : 0
                    Behavior on _entra {
                        SequentialAnimation {
                            PauseAnimation { duration: m.abierto ? Tema.tiempo("apagado_escalon") * b.index : 0 }
                            Mov { clave: m.abierto ? "paneles" : "desvanecer"; curvaNombre: m.abierto ? "rebote" : "sale" }
                        }
                    }
                    property real _rec: recoger ? 1 : 0
                    Behavior on _rec { SequentialAnimation {
                        PauseAnimation { duration: b.recoger ? Tema.tiempo("apagado_escalon") * Math.max(0, 5 - Math.abs(m.elegidoFinal - b.index)) : 0 }
                        NumberAnimation { duration: Tema.tiempo("desvanecer"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("sale") } } }
                    opacity: (listo ? 1 : 0.4) * Math.min(1, b._entra * 1.6) * (1 - b._rec)
                    scale: (1 - 0.2 * b._rec) * (0.86 + 0.14 * b._entra)
                    transform: Translate {
                        x: b.recoger && m.elegidoFinal < m.botones ? (m.elegidoFinal - b.index) * 40 : 0
                        y: (1 - b._entra) * 18
                        Behavior on x { SequentialAnimation { PauseAnimation { duration: Tema.tiempo("apagado_escalon") * Math.max(0, 5 - Math.abs(m.elegidoFinal - b.index)) }
                            NumberAnimation { duration: Tema.tiempo("desvanecer"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("sale") } } } }

                    Item {
                        width: 82; height: 82
                        anchors.horizontalCenter: parent.horizontalCenter
                        scale: z.pressed && b.listo ? 0.93 : (b.final_ ? 1.12 : (b.marcado ? 1.06 : 1))
                        Behavior on scale { Mov { clave: z.pressed ? "pulsar" : "golpe"; curvaNombre: z.pressed ? "calma" : "rebote" } }
                        transform: Translate {
                            y: b.marcado ? -5 : 0
                            Behavior on y { Mov { clave: "golpe"; curvaNombre: "rebote" } }
                        }
                        Shape {   // aura radial suave pastel (acento → enlace → acento2)
                            id: auraBtn
                            anchors.centerIn: parent; width: 142; height: 142
                            opacity: b.marcado && Tema.conEfectos ? 1 : 0
                            visible: opacity > 0.01
                            Behavior on opacity { Mov { clave: "hover" } }
                            preferredRendererType: Shape.CurveRenderer
                            ShapePath {
                                strokeWidth: -1; strokeColor: "transparent"
                                fillGradient: RadialGradient {
                                    centerX: auraBtn.width / 2; centerY: auraBtn.height / 2
                                    focalX: auraBtn.width / 2; focalY: auraBtn.height / 2
                                    centerRadius: auraBtn.width / 2; focalRadius: 0
                                    GradientStop { position: 0.0; color: Tema.alfa(Tema.acento, 0.42 * Tema.luz) }
                                    GradientStop { position: 0.48; color: Tema.alfa(Tema.enlace, 0.18 * Tema.luz) }
                                    GradientStop { position: 0.78; color: Tema.alfa(Tema.acento2, 0.08 * Tema.luz) }
                                    GradientStop { position: 1.0; color: Tema.alfa(Tema.acento2, 0) }
                                }
                                PathRectangle { x: 0; y: 0; width: auraBtn.width; height: auraBtn.height }
                            }
                        }
                        Onda { id: ondaAp; recortar: false; color: Tema.brilloFin }
                        Vidrio {
                            anchors.fill: parent; radio: 41; elevado: true; activo: b.marcado
                            Rectangle { anchors.fill: parent; radius: 41; color: Tema.alfa(Tema.acento, b.marcado ? 0.34 : 0)
                                        Behavior on color { MovColor { clave: "hover" } } }
                            Icono { anchors.centerIn: parent; nombre: b.modelData.i; lado: 30 }
                        }
                        MouseArea { id: z; anchors.fill: parent; hoverEnabled: true; cursorShape: b.listo ? Qt.PointingHandCursor : Qt.ArrowCursor
                                    onEntered: m.elegido = b.index; onExited: if (m.elegido === b.index) m.elegido = -1
                                    onClicked: { if (b.listo) ondaAp.lanzar(); m.hacer(b.index) } }
                    }
                    Texto { anchors.horizontalCenter: parent.horizontalCenter; text: b.modelData.t; estilo: "control"
                            font.weight: b.marcado ? 700 : 500; color: b.marcado ? Tema.textoVivo : Tema.texto }
                }
            }
        }
        Texto {
            anchors.horizontalCenter: parent.horizontalCenter
            text: m.elegido < 0 ? Idioma.t("Elige con el puntero, o con ←/→ e Intro") : m.explicar(m.elegido); estilo: "base"; color: Tema.textoSecundario
            opacity: m.elegidoFinal >= 0 ? 0 : 1
            Behavior on opacity { NumberAnimation { duration: Tema.tiempo("contenido") } }
        }
        Casilla {
            anchors.horizontalCenter: parent.horizontalCenter
            marcada: m.reabrir
            texto: Idioma.t("Volver a abrir las ventanas al volver a entrar")
            enabled: m.abierto && m.elegidoFinal < 0
            opacity: m.elegidoFinal >= 0 ? 0 : (m.aplicaReabrir ? 1 : 0.45)
            Behavior on opacity { NumberAnimation { duration: Tema.tiempo("contenido") } }
            onCambiada: v => { m.reabrir = v; teclas.forceActiveFocus() }
        }
        Rectangle {   // la sesión de respaldo: discreta, y solo si esta sesión sabe pasar a ella
            id: pildora
            readonly property bool marcada: m.elegido === m.botones
            visible: m.hayRespaldo
            anchors.horizontalCenter: parent.horizontalCenter
            width: rotulo.implicitWidth + 30; height: rotulo.implicitHeight + 14; radius: height / 2
            color: Tema.alfa(Tema.tinte, marcada ? 0.10 : 0)
            border.width: 1; border.color: Tema.alfa(Tema.bordeVidrio, marcada ? 0.45 : 0.16)
            opacity: m.elegidoFinal >= 0 && !marcada ? 0 : 1
            Behavior on opacity { NumberAnimation { duration: Tema.tiempo("contenido") } }
            Behavior on color { MovColor { clave: "hover" } }
            Behavior on border.color { MovColor { clave: "hover" } }
            Texto { id: rotulo; anchors.centerIn: parent; estilo: "meta"; text: m.opciones[m.botones].t; color: pildora.marcada ? Tema.texto : Tema.textoTenue }
            MouseArea { anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                        onEntered: m.elegido = m.botones; onExited: if (pildora.marcada) m.elegido = -1
                        onClicked: m.hacer(m.botones) }
        }
    }

    // Velo de salida (04 §6.6): «fondo» que cubre todo, con el emblema y la palabra
    Rectangle {
        id: salida
        anchors.fill: parent
        color: Tema.fondo
        opacity: m.saliendo ? 1 : 0
        visible: opacity > 0.01
        Behavior on opacity { NumberAnimation { duration: m.saliendo ? Tema.tiempo("salir") : Tema.tiempo("paneles"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") } }
        // detrás del emblema, la luz del acento que respira, como en el arranque:
        // apagar se ve igual que encender, al revés
        Shape {
            id: halo
            width: 300; height: 300
            visible: salida.opacity > 0.01 && Tema.conEfectos
            anchors.centerIn: parent; anchors.verticalCenterOffset: -24
            preferredRendererType: Shape.CurveRenderer
            ShapePath {
                strokeWidth: 0; strokeColor: "transparent"
                fillGradient: RadialGradient {
                    centerX: halo.width / 2; centerY: halo.height / 2; focalX: halo.width / 2; focalY: halo.height / 2; centerRadius: halo.width / 2; focalRadius: 0
                    GradientStop { position: 0.0; color: Tema.alfa(Tema.acento, 0.55) }
                    GradientStop { position: 0.45; color: Tema.alfa(Tema.acento2, 0.18) }
                    GradientStop { position: 1.0; color: Tema.alfa(Tema.acento2, 0) }
                }
                PathRectangle { x: 0; y: 0; width: halo.width; height: halo.height }
            }
            opacity: 0.4
            SequentialAnimation on opacity {
                running: !!m.saliendo && !Tema.reducido && Tema.conEfectos; loops: Animation.Infinite
                onRunningChanged: if (!running) opacity = 0.4
                NumberAnimation { to: 0.9; duration: Tema.tiempo("respirar"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
                NumberAnimation { to: 0.35; duration: Tema.tiempo("respirar"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
            }
        }
        Column {
            anchors.centerIn: parent; spacing: 18
            scale: m.saliendo ? 1 : 0.92
            Behavior on scale { NumberAnimation { duration: Tema.tiempo("salir"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") } }
            Icono { anchors.horizontalCenter: parent.horizontalCenter; nombre: "emblema"; lado: 96 }
            Texto { anchors.horizontalCenter: parent.horizontalCenter; text: m.saliendo; estilo: "titulo_panel"; color: Tema.textoVivo }
        }
    }
}
