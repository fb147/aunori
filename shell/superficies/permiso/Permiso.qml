// SPDX-License-Identifier: GPL-3.0-or-later
// Permisos (05 §14): el agente de polkit es Aunori. Dice qué se pide y para qué; la contraseña va
// directo a polkit (nada más la ve ni la guarda). Avisa Bloq Mayús y, al tercer error, lo dice
// claro. Solo se cierra con sus botones o con Esc. Aparece en la pantalla con el foco.
import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import qs.comun
import qs.controles

PanelWindow {
    id: p
    required property var modelData
    property var flujo: null                     // AuthFlow de polkit
    screen: modelData
    property string pantallaFijada: ""
    // se crea al pedirse (shell.qml, SuperficieDiferida): «abierto» espera a que exista, para que su
    // entrada se anime y sus preparativos (onAbiertoChanged) corran como siempre
    property bool _nacido: false
    Component.onCompleted: Qt.callLater(() => _nacido = true)
    readonly property bool abierto: _nacido && !!flujo && !flujo.isCompleted && (pantallaFijada || Estado.pantallaFoco) === modelData.name
    visible: abierto || velo.opacity > 0.01
    mask: abierto ? null : sinPuntero
    Region { id: sinPuntero }
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.namespace: "aunori-permiso"
    WlrLayershell.keyboardFocus: abierto ? WlrKeyboardFocus.Exclusive : WlrKeyboardFocus.None
    exclusionMode: ExclusionMode.Ignore
    anchors { top: true; bottom: true; left: true; right: true }
    color: "transparent"

    property int errores: 0
    property bool mayus: false
    property var _ledRutas: []
    onFlujoChanged: { errores = 0; clave.texto = ""; pantallaFijada = (flujo && !flujo.isCompleted) ? Estado.pantallaFoco : "" }
    onAbiertoChanged: if (abierto) { clave.texto = ""; clave.enfocar(); if (!_ledRutas.length) leds.running = true; else revisarMayus() }
    Connections {
        target: p.flujo
        enabled: p.abierto
        function onAuthenticationFailed() { p.errores++; clave.texto = ""; temblor.restart(); clave.enfocar() }
        function onIsResponseRequiredChanged() { if (p.flujo.isResponseRequired) clave.enfocar() }
    }

    // Bloq Mayús sin sh por cada tecla: descubre rutas una vez y relee por FileView
    Process {
        id: leds
        command: ["sh", "-c", "ls /sys/class/leds/*capslock/brightness 2>/dev/null"]
        stdout: StdioCollector { onStreamFinished: { p._ledRutas = text.split("\n").filter(x => x); p.revisarMayus() } }
    }
    Instantiator {
        id: repLeds
        model: p.abierto ? p._ledRutas : []
        delegate: FileView { required property string modelData; path: modelData; blockLoading: true; printErrors: false }
    }
    function revisarMayus() {
        let m = false
        for (let i = 0; i < repLeds.count; i++) {
            const fv = repLeds.objectAt ? repLeds.objectAt(i) : null
            if (fv) { fv.reload(); if (fv.text().trim() === "1") m = true }
        }
        p.mayus = m
    }

    // Lo que se pide, en palabras de persona (los mensajes de polkit vienen a veces en inglés)
    readonly property var conocidas: ({
        "org.freedesktop.packagekit": Idioma.t("Para instalar o quitar programas."),
        "org.freedesktop.NetworkManager": Idioma.t("Para cambiar la configuración de red."),
        "org.freedesktop.systemd1": Idioma.t("Para administrar un servicio del sistema."),
        "org.freedesktop.login1": Idioma.t("Para cambiar el encendido o la sesión."),
        "org.freedesktop.udisks2": Idioma.t("Para montar o cambiar un disco."),
        "org.freedesktop.timedate1": Idioma.t("Para cambiar la fecha y la hora."),
        "org.freedesktop.locale1": Idioma.t("Para cambiar el idioma del sistema."),
        "org.freedesktop.hostname1": Idioma.t("Para cambiar el nombre del equipo."),
        "org.freedesktop.Flatpak": Idioma.t("Para instalar o quitar apps de Flatpak."),
        "org.freedesktop.fwupd": Idioma.t("Para actualizar el firmware."),
        "org.freedesktop.policykit.exec": Idioma.t("Para ejecutar un programa como administrador."),
        "net.reactivated.fprint": Idioma.t("Para registrar una huella."),
        "org.bluez": Idioma.t("Para cambiar el Bluetooth."),
        "org.freedesktop.UPower": Idioma.t("Para cambiar la energía."),
        "org.cups": Idioma.t("Para administrar impresoras.") })
    readonly property string para: {
        const a = flujo ? flujo.actionId : ""
        const k = Object.keys(conocidas).find(x => a.indexOf(x) === 0)
        return k ? conocidas[k] : ""
    }

    function enviar() { if (flujo && clave.texto !== "") { flujo.submit(clave.texto); clave.texto = "" } }
    function cancelar() { if (flujo) flujo.cancelAuthenticationRequest() }

    Rectangle {
        id: velo
        anchors.fill: parent
        color: Tema.velo
        opacity: p.abierto ? 0.6 : 0
        Behavior on opacity { NumberAnimation { duration: Tema.tiempo("paneles"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") } }
        MouseArea { anchors.fill: parent; enabled: p.abierto }   // no se cierra con un clic fuera
    }

    Emergente {
        id: caja
        abierto: p.abierto
        familia: "centrada"
        anchors.centerIn: parent
        width: Math.min(parent.width - 40, Tema.ancho(460)); height: col.implicitHeight + 48
        FocusScope {
            anchors.fill: parent
            focus: p.abierto
            Keys.onEscapePressed: p.cancelar()
            Item {
                anchors.fill: parent
                transform: Translate { id: mueve }
                SequentialAnimation {   // contraseña rechazada: ±6 px tres veces en 300 ms, sin rebote (04 §6.1)
                    id: temblor
                    loops: 3
                    NumberAnimation { target: mueve; property: "x"; to: 6; duration: Tema.tiempo("sacudida") / 2; easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
                    NumberAnimation { target: mueve; property: "x"; to: -6; duration: Tema.tiempo("sacudida"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
                    NumberAnimation { target: mueve; property: "x"; to: 0; duration: Tema.tiempo("sacudida") / 2; easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
                }

                Vidrio { anchors.fill: parent; radio: 28; elevado: true; flotante: true }
                Column {
                    id: col
                    x: 24; y: 24; width: parent.width - 48
                    spacing: 14
                    Row {
                        spacing: 14
                        Rectangle {
                            width: 48; height: 48; radius: 16
                            gradient: Gradient { GradientStop { position: 0; color: Tema.acento } GradientStop { position: 1; color: Tema.acento2 } }
                            Icono { anchors.centerIn: parent; nombre: "escudo"; lado: 24; color: Tema.sobreAcento }
                        }
                        Column {
                            anchors.verticalCenter: parent.verticalCenter
                            width: col.width - 62
                            Texto { text: Idioma.t("Se necesita tu permiso"); estilo: "titulo_panel"; color: Tema.textoFuerte }
                            Texto { width: parent.width; wrapMode: Text.WordWrap; estilo: "base"; color: Tema.textoSecundario
                                    text: p.para || Idioma.t("Una app pide hacer un cambio en el sistema.") }
                        }
                    }
                    Texto { width: parent.width; wrapMode: Text.WordWrap; estilo: "base"; color: Tema.texto
                            text: p.flujo ? p.flujo.message : "" }
                    Texto { width: parent.width; elide: Text.ElideMiddle; estilo: "meta"; color: Tema.textoTenue
                            text: p.flujo ? p.flujo.actionId : "" }
                    Campo {
                        id: clave
                        width: parent.width
                        secreto: !(p.flujo && p.flujo.responseVisible)
                        icono: "candado"
                        pista: p.flujo && p.flujo.inputPrompt && p.flujo.inputPrompt.indexOf("assword") < 0 ? p.flujo.inputPrompt : Idioma.t("Tu contraseña")
                        enabled: !!p.flujo && p.flujo.isResponseRequired
                        onAceptado: p.enviar()
                        alTeclear: ev => { if (ev.key === Qt.Key_Escape) { p.cancelar(); ev.accepted = true } else p.revisarMayus() }
                    }
                    Texto {
                        visible: text !== ""
                        width: parent.width; wrapMode: Text.WordWrap; estilo: "meta"
                        color: p.errores > 0 || (p.flujo && p.flujo.supplementaryIsError) ? Tema.error : Tema.textoSecundario
                        text: p.errores >= 3 ? Idioma.t("Tercer intento fallido. Revisa la distribución del teclado y Bloq Mayús; es la contraseña con la que entras.")
                            : p.errores > 0 ? (p.mayus ? Idioma.t("Contraseña incorrecta. Bloq Mayús está activado.") : Idioma.t("Contraseña incorrecta."))
                            : p.mayus ? Idioma.t("Bloq Mayús está activado.")
                            : (p.flujo && p.flujo.supplementaryMessage) || ""
                    }
                    Row {
                        anchors.right: parent.right
                        spacing: 8
                        Boton { tipo: "secundario"; texto: Idioma.t("Cancelar"); onPulsado: p.cancelar() }
                        Boton { texto: Idioma.t("Permitir"); enabled: clave.texto !== ""; onPulsado: p.enviar() }
                    }
                }
            }
        }
    }
}
