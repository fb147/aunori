// SPDX-License-Identifier: GPL-3.0-or-later
// Modos de pantalla (Super + P, 05 §12): cuatro tarjetas — solo la de aquí, Duplicar, Extender, solo la
// otra —; ←/→ eligen, Intro aplica, Esc cierra. Luego, Confirmar pantallas (05 §14):
// «¿Conservar esta configuración?» con la cuenta atrás de 15 s; Revertir vuelve al momento. El
// temporizador real corre en systemd --user (lo pone el motor): revierte aunque el shell falle.
import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import qs.comun
import qs.controles

PanelWindow {
    id: s
    required property var modelData
    screen: modelData
    // se crea al pedirse (shell.qml, SuperficieDiferida): «abierto» espera a que exista, para que su
    // entrada se anime y sus preparativos (onAbiertoChanged) corran como siempre
    property bool _nacido: false
    Component.onCompleted: Qt.callLater(() => _nacido = true)
    readonly property bool eleccion: _nacido && Estado.pantallasModo === modelData.name
    readonly property bool confirma: _nacido && !!Estado.pantallasConfirmar && (Estado.pantallasConfirmar.pantalla || Estado.pantallasConfirmarPantalla || Estado.pantallaFoco) === modelData.name
    readonly property bool abierto: eleccion || confirma
    visible: abierto || velo.opacity > 0.01
    mask: abierto ? null : sinPuntero
    Region { id: sinPuntero }
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.namespace: "aunori-pantallas"
    WlrLayershell.keyboardFocus: abierto ? WlrKeyboardFocus.Exclusive : WlrKeyboardFocus.None
    exclusionMode: ExclusionMode.Ignore
    anchors { top: true; bottom: true; left: true; right: true }
    color: "transparent"

    readonly property var modos: Monitores.modos
    property int elegido: -1           // nada marcado hasta el puntero o el teclado; el modo actual lleva su contorno
    readonly property int actualIdx: Math.max(0, modos.findIndex(x => x.m === actual))
    // por qué no se puede usar un modo ahora; "" si se puede
    function impide(i) {
        if (i > 0 && !hayOtra) return Idioma.t("Conecta otra pantalla para usar este modo.")
        return cerrada && modos[i].m !== "externa" ? Idioma.t("La laptop está cerrada: su pantalla se enciende al abrirla.") : ""
    }
    function intro() { if (!eleccion) conservar(); else if (elegido >= 0 && !impide(elegido)) aplicar(elegido) }
    function mover(d) { elegido = elegido < 0 ? actualIdx : (elegido + d + 4) % 4 }
    property string actual: ""
    property int quedan: 15
    readonly property int totalSeg: Math.max(1, (Estado.pantallasConfirmar && Estado.pantallasConfirmar.segundos) || 15)

    onEleccionChanged: if (eleccion) { leer.running = true; teclas.forceActiveFocus() }
    onConfirmaChanged: if (confirma) { quedan = s.totalSeg; cuenta.restart(); teclas.forceActiveFocus() } else cuenta.stop()
    Process {
        id: leer
        command: ["sh", "-c", "hyprctl monitors all -j; echo '|'; cat /proc/acpi/button/lid/*/state 2>/dev/null"]
        stdout: StdioCollector { onStreamFinished: {
            const partes = text.split("\n|\n")
            let ms = []; try { ms = JSON.parse(partes[0]) } catch (e) {}
            const aqui = ms.find(m => Monitores.interna(m.name)) || ms.find(m => m.name === Monitores.base) || ms[0], otras = ms.filter(m => m !== aqui)
            const vivas = otras.filter(m => !m.disabled)
            s.actual = !vivas.length ? "interna" : aqui.disabled ? "externa" : vivas.some(m => (m.mirrorOf || "none") !== "none") ? "duplicar" : "extender"
            s.hayOtra = otras.length > 0
            s.cerrada = (partes[1] || "").indexOf("closed") >= 0
            s.antes = vivas.length > 0 && !aqui.disabled && vivas[0].x < aqui.x
            s.elegido = -1
        } }
    }
    property bool hayOtra: false
    property bool cerrada: false           // la tapa
    property bool antes: false             // la otra está a la izquierda: así se dibuja
    Timer { id: cuenta; interval: 1000; repeat: true; onTriggered: { s.quedan--; if (s.quedan <= 0) { stop(); Estado.pantallasConfirmar = null } } }

    function aplicar(i) {
        Estado.pantallasModo = ""
        if (modos[i].m === actual) return
        Estado.orden(["pantalla", "modo", modos[i].m])
    }
    function conservar() { cuenta.stop(); Estado.pantallasConfirmar = null; Estado.orden(["pantalla", "conservar"]) }
    function revertir() {
        cuenta.stop(); const a = Estado.pantallasConfirmar; Estado.pantallasConfirmar = null
        Quickshell.execDetached(["sh", "-c", "systemctl --user stop aunori-pantallas-confirmar.timer; systemctl --user start aunori-pantallas-confirmar.service"])
    }

    Item {
        id: teclas
        anchors.fill: parent
        focus: s.abierto
        Keys.onLeftPressed: if (s.eleccion) s.mover(-1)
        Keys.onRightPressed: if (s.eleccion) s.mover(1)
        Keys.onTabPressed: if (s.eleccion) s.mover(1)
        Keys.onReturnPressed: s.intro()
        Keys.onEnterPressed: s.intro()
        Keys.onEscapePressed: s.eleccion ? Estado.pantallasModo = "" : s.revertir()
    }

    Rectangle {
        id: velo
        anchors.fill: parent
        color: Tema.velo
        opacity: s.abierto ? 0.55 : 0
        Behavior on opacity { NumberAnimation { duration: Tema.tiempo("paneles"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") } }
        MouseArea { anchors.fill: parent; enabled: s.eleccion; onClicked: Estado.pantallasModo = "" }
    }

    // ── Elección de modo ──
    Emergente {
        abierto: s.eleccion
        familia: "centrada"
        anchors.centerIn: parent
        width: filaModos.implicitWidth + 48; height: 250
        Vidrio { anchors.fill: parent; radio: 28; elevado: true; flotante: true }
        Texto { x: 24; y: 20; text: Idioma.t("Pantallas"); estilo: "titulo_panel"; color: Tema.textoFuerte }
        Row {
            id: filaModos
            x: 24; y: 62; spacing: 14
            Repeater {
                model: s.modos
                Rectangle {
                    id: t
                    required property var modelData
                    required property int index
                    readonly property bool listo: s.impide(index) === ""
                    width: 150; height: 120; radius: 20
                    opacity: listo ? 1 : 0.4
                    color: s.elegido === index ? Tema.alfa(Tema.acento, 0.24) : Tema.alfa(Tema.tinte, 0.05)
                    Behavior on color { MovColor { clave: "hover" } }
                    border.width: s.actual === modelData.m ? 1.5 : 0; border.color: Tema.acento2
                    Behavior on border.color { MovColor { clave: "hover" } }
                    scale: z.pressed && t.listo ? 0.95 : (s.elegido === index ? 1.04 : 1)
                    Behavior on scale { Mov { clave: z.pressed ? "pulsar" : "hover"; curvaNombre: z.pressed ? "calma" : "rebote" } }
                    // dibujo del modo: uno o dos rectángulos
                    Item {
                        anchors.horizontalCenter: parent.horizontalCenter; y: 18; width: 90; height: 46
                        Rectangle { visible: t.modelData.m !== "externa"; x: t.modelData.m === "interna" ? 25 : t.modelData.m === "duplicar" ? 10 : s.antes ? 50 : 0; y: 6
                                    width: 40; height: 28; radius: 5; color: Tema.alfa(Tema.acento, 0.5); border.width: 1.5; border.color: Tema.acento }
                        Rectangle { visible: t.modelData.m !== "interna"; x: t.modelData.m === "externa" ? 22 : t.modelData.m === "duplicar" ? 30 : s.antes ? 0 : 44; y: 0
                                    width: 46; height: 34; radius: 5; color: Tema.alfa(Tema.acento2, t.modelData.m === "duplicar" ? 0.35 : 0.5); border.width: 1.5; border.color: Tema.acento2 }
                    }
                    Texto { anchors.horizontalCenter: parent.horizontalCenter; y: 76; text: t.modelData.t; estilo: "control"; font.weight: 700; color: Tema.textoFuerte }
                    MouseArea { id: z; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                onEntered: s.elegido = t.index; onExited: if (s.elegido === t.index) s.elegido = -1
                                onClicked: if (t.listo) s.aplicar(t.index) }
                }
            }
        }
        Texto { x: 24; y: 200; width: parent.width - 48; elide: Text.ElideRight; estilo: "meta"; color: Tema.textoSecundario
                text: s.elegido < 0 ? Idioma.t("Ahora: {modo} · elige otro con el puntero o con ←/→ e Intro", { modo: s.modos[s.actualIdx].t })
                    : s.impide(s.elegido) || s.modos[s.elegido].d }
    }

    // ── Confirmar ──
    Emergente {
        abierto: s.confirma
        familia: "centrada"
        anchors.centerIn: parent
        width: 440; height: 200
        Vidrio { anchors.fill: parent; radio: 28; elevado: true; flotante: true }
        Column {
            x: 24; y: 22; width: parent.width - 48; spacing: 10
            Texto { text: Idioma.t("¿Conservar esta configuración?"); estilo: "titulo_panel"; color: Tema.textoFuerte }
            Texto { width: parent.width; wrapMode: Text.WordWrap; estilo: "base"; color: Tema.textoSecundario
                    text: Idioma.t("Si no respondes, vuelve a «{anterior}» en {n} s.", { anterior: Estado.pantallasConfirmar ? Estado.pantallasConfirmar.anterior : "", n: s.quedan }) }
            Rectangle {   // la cuenta atrás, visible
                width: parent.width; height: 6; radius: 3; color: Tema.alfa(Tema.tinte, 0.10)
                Rectangle { height: parent.height; radius: 3; width: parent.width * s.quedan / s.totalSeg
                            Behavior on width { NumberAnimation { duration: Tema.tiempo("cuenta_atras") } }
                            gradient: Gradient { orientation: Gradient.Horizontal
                                GradientStop { position: 0; color: Tema.acento } GradientStop { position: 1; color: Tema.acento2 } } }
            }
            Item { width: 1; height: 6 }
            Row {
                anchors.right: parent.right; spacing: 8
                Boton { tipo: "secundario"; texto: Idioma.t("Revertir"); onPulsado: s.revertir() }
                Boton { texto: Idioma.t("Conservar"); onPulsado: s.conservar() }
            }
        }
    }
}
