// SPDX-License-Identifier: GPL-3.0-or-later
// Lista de dispositivos Bluetooth, la misma en el Centro de control y en Ajustes ›
// Bluetooth: el orden no salta mientras se mira, las filas se conservan y cada intento dice qué
// pasa («Vinculando…», «Conectando…»), con Cancelar.
import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Bluetooth
import qs.comun

Column {
    id: d
    property var adaptador
    property bool activo: true
    property bool conOlvidar: false
    property bool buscar: true               // busca sola mientras está a la vista (Ajustes tiene su botón)
    spacing: 6
    readonly property bool enBt: d.activo
    Binding { target: d.adaptador; property: "discovering"; value: d.enBt; when: d.buscar && !!d.adaptador && d.adaptador.enabled }
    // Sin un agente registrado, BlueZ rechaza todo emparejamiento. Vive solo mientras hace falta: al cerrar
    // la lista, el equipo deja de ser emparejable. Con la entrada abierta espera; sin ella, se cierra solo.
    Process {
        command: ["sh", "-c", "exec bluetoothctl --agent NoInputNoOutput >/dev/null 2>&1"]
        stdinEnabled: true
        running: !!d.adaptador && d.adaptador.enabled && (d.enBt || d.orden.some(x => x.pairing))
    }
    property var orden: []
    function reordenar() {
        const v = d.adaptador ? d.adaptador.devices.values.slice() : []
        orden = v.sort((a, b) => (b.connected - a.connected) || (b.paired - a.paired) || a.name.localeCompare(b.name)).slice(0, 14)
    }
    readonly property bool quieto: mirarBt.hovered || d.orden.some(x => x.pairing || x.state === BluetoothDeviceState.Connecting
                                                                  || x.state === BluetoothDeviceState.Disconnecting)
    Timer { interval: 4000; repeat: true; running: d.enBt && !d.quieto; triggeredOnStart: true; onTriggered: d.reordenar() }
    ScriptModel { id: aparatos; values: d.orden }

    Column {
        width: d.width; spacing: 6
        HoverHandler { id: mirarBt }
        Repeater {
            model: aparatos
            Rectangle {
                id: f
                required property var modelData
                readonly property bool conectando: modelData.state === BluetoothDeviceState.Connecting || modelData.pairing
                readonly property bool soltando: modelData.state === BluetoothDeviceState.Disconnecting
                property bool vinculaba: false     // para decir cuándo un intento no salió
                property bool fallo: false
                Connections {
                    target: f.modelData
                    function onPairingChanged() {
                        if (f.modelData.pairing) { f.vinculaba = true; f.fallo = false }
                        else if (f.vinculaba) { f.vinculaba = false; f.fallo = true }
                    }
                }
                width: parent.width; height: 52; radius: 14
                color: Tema.alfa(f.conectando ? Tema.acento : Tema.tinte, modelData.connected ? 0.14 : (f.conectando ? 0.12 : (z.hovered ? 0.09 : 0.04)))
                Behavior on color { MovColor { clave: "hover" } }
                Icono {
                    id: ic; x: 12; anchors.verticalCenter: parent.verticalCenter; nombre: "bluetooth"; lado: 18
                    SequentialAnimation on scale {
                        running: f.conectando && Tema.nivel !== "ninguno"; loops: Animation.Infinite
                        NumberAnimation { to: 1.10; duration: Tema.tiempo("anillo") / 2; easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
                        NumberAnimation { to: 1.0; duration: Tema.tiempo("anillo") / 2; easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
                        onRunningChanged: if (!running) ic.scale = 1
                    }
                }
                Column {
                    x: 40; anchors.verticalCenter: parent.verticalCenter; width: parent.width - 40 - boton.width - 24 - (btnOlvidar.visible ? btnOlvidar.width + 6 : 0)
                    Texto { width: parent.width; elide: Text.ElideRight; text: f.modelData.name || f.modelData.deviceName || Idioma.t("Sin nombre")
                            estilo: "control"; font.weight: f.modelData.connected ? 700 : 500; color: Tema.textoFuerte }
                    Texto { width: parent.width; elide: Text.ElideRight; estilo: "meta"
                            color: f.conectando ? Tema.acento2 : Tema.textoSecundario
                            text: f.modelData.pairing ? Idioma.t("Vinculando… acepta en el otro aparato si lo pide")
                                : f.conectando ? Idioma.t("Conectando…") : f.soltando ? Idioma.t("Desconectando…")
                                : f.modelData.connected ? (f.modelData.batteryAvailable ? Idioma.t("Conectado · {n} %", { n: Math.round(f.modelData.battery * 100) }) : Idioma.t("Conectado"))
                                : f.modelData.paired ? Idioma.t("Vinculado")
                                : f.fallo ? Idioma.t("No se pudo: ponlo en modo de emparejar y reintenta") : Idioma.t("Cerca") }
                }
                Boton {
                    id: btnOlvidar
                    anchors.right: boton.left; anchors.rightMargin: 6; anchors.verticalCenter: parent.verticalCenter
                    mini: true; tipo: "secundario"; texto: Idioma.t("Olvidar"); visible: d.conOlvidar && f.modelData.paired && !f.conectando
                    onPulsado: f.modelData.forget()
                }
                Boton {
                    id: boton
                    anchors.right: parent.right; anchors.rightMargin: 10; anchors.verticalCenter: parent.verticalCenter
                    mini: true; tipo: f.modelData.connected || f.conectando ? "secundario" : "principal"; enabled: !f.soltando
                    texto: f.conectando ? Idioma.t("Cancelar") : f.modelData.connected ? Idioma.t("Desconectar") : (f.modelData.paired ? Idioma.t("Conectar") : Idioma.t("Vincular"))
                    onPulsado: {
                        const x = f.modelData
                        if (x.pairing) { f.vinculaba = false; x.cancelPair() }
                        else if (f.conectando || x.connected) x.disconnect()
                        else if (!x.paired) { x.trusted = true; x.pair() }
                        else x.connect()
                    }
                }
                HoverHandler { id: z }   // la fila sigue encendida sobre su botón
            }
        }
        Texto { visible: d.orden.length === 0; estilo: "base"; color: Tema.textoSecundario
                // «Buscando» solo si de verdad busca; en Ajustes la búsqueda es con su botón
                text: !(d.adaptador && d.adaptador.enabled) ? Idioma.t("El Bluetooth está apagado.")
                    : d.adaptador.discovering ? Idioma.t("Buscando dispositivos…") : Idioma.t("Ninguno emparejado todavía.") }
    }
}
