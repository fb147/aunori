// SPDX-License-Identifier: GPL-3.0-or-later
// La cápsula de estado, en palabras (05 §2.4): a qué red estás conectado y si hay internet, qué hay por
// Bluetooth y con cuánta pila, por dónde suena, y cuánto le queda a la batería con el perfil de energía. Sale
// al dejar el puntero sobre la cápsula; con un clic en ella se abre el Centro de control.
import QtQuick
import Quickshell.Bluetooth
import Quickshell.Networking
import Quickshell.Services.UPower
import qs.comun

Column {
    id: b
    spacing: 14
    readonly property var aparatosRed: Networking.devices ? Networking.devices.values : []
    readonly property var wifi: aparatosRed.find(d => d.type === DeviceType.Wifi) || null
    readonly property var red: wifi && wifi.networks ? wifi.networks.values.find(n => n.connected) || null : null
    readonly property bool cable: aparatosRed.some(d => d.type === DeviceType.Wired && d.connected)
    readonly property int senal: red ? Math.round(red.signalStrength * (red.signalStrength <= 1 ? 100 : 1)) : 0
    readonly property string internet: Networking.connectivity === NetworkConnectivity.Portal ? Idioma.t("la red pide iniciar sesión en su página")
        : Networking.connectivity === NetworkConnectivity.None || Networking.connectivity === NetworkConnectivity.Limited ? Idioma.t("sin internet") : ""
    readonly property var adaptador: Bluetooth.defaultAdapter
    readonly property var conectados: adaptador && adaptador.enabled ? adaptador.devices.values.filter(d => d.connected) : []
    readonly property var bateria: UPower.displayDevice
    readonly property bool hayBateria: !!(bateria && bateria.isLaptopBattery)
    readonly property int carga: hayBateria ? Math.round(bateria.percentage * (bateria.percentage <= 1 ? 100 : 1)) : 0
    function tiempo(s) {
        const h = Math.floor(s / 3600), m = Math.round(s % 3600 / 60)
        return h > 0 ? Idioma.t("{h} h {m} min", { h: h, m: m }) : Idioma.t("{m} min", { m: Math.max(1, m) })
    }
    readonly property string pila: {
        if (!hayBateria) return ""
        const e = bateria.state
        if (e === UPowerDeviceState.FullyCharged) return Idioma.t("Llena")
        if (e === UPowerDeviceState.PendingCharge) return Idioma.t("Con el cargador; no carga más, para cuidarla")
        if (!UPower.onBattery) return bateria.timeToFull > 60 ? Idioma.t("Cargando; llena en {t}", { t: tiempo(bateria.timeToFull) }) : Idioma.t("Con el cargador")
        return bateria.timeToEmpty > 60 ? Idioma.t("Quedan {t}", { t: tiempo(bateria.timeToEmpty) }) : Idioma.t("En batería")
    }

    component Linea: Row {
        id: l
        property string icono
        property color tono: "transparent"
        property string titulo
        property string detalle
        width: b.width; spacing: 12
        Icono { nombre: l.icono; lado: 18; color: l.tono; anchors.verticalCenter: parent.verticalCenter }
        Column {
            width: parent.width - 30; spacing: 1
            Texto { width: parent.width; elide: Text.ElideRight; text: l.titulo; estilo: "control"; font.weight: 600; color: Tema.textoFuerte }
            Texto { visible: text !== ""; width: parent.width; wrapMode: Text.WordWrap; text: l.detalle; estilo: "meta"; color: l.tono.a > 0 ? l.tono : Tema.textoSecundario }
        }
    }
    Linea {
        icono: b.red ? "wifi" : b.cable ? "cable" : "sin-red"
        tono: (b.red || b.cable) && b.internet ? Tema.aviso : "transparent"
        titulo: b.red ? b.red.name : b.cable ? Idioma.t("Conectado por cable") : Networking.wifiEnabled ? Idioma.t("Sin conexión") : Idioma.t("Wi-Fi apagado")
        detalle: [b.red ? Idioma.t("Señal: {n} %", { n: b.senal }) : "", b.red || b.cable ? b.internet : ""].filter(x => x).join(" · ")
    }
    Repeater {
        model: b.conectados
        Linea { required property var modelData; icono: "bluetooth"; titulo: modelData.name || modelData.deviceName
                detalle: modelData.batteryAvailable ? Idioma.t("Batería: {n} %", { n: Math.round(modelData.battery * 100) }) : Idioma.t("Conectado") }
    }
    Linea { visible: Sonido.hay; icono: Sonido.mudo ? "silencio" : "volumen"; titulo: Sonido.nombreDe(Sonido.salida)
            detalle: Sonido.mudo ? Idioma.t("Silenciado") : Idioma.t("Volumen: {n} %", { n: Sonido.volumen }) }
    Linea { visible: b.hayBateria; icono: "bateria"; titulo: Idioma.t("Batería: {n} %", { n: b.carga }); detalle: b.pila }
    Linea { visible: !!Estado.energia.texto; icono: "rayo"; titulo: Idioma.t("Energía"); detalle: Estado.energia.texto || "" }
}
