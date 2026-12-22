// SPDX-License-Identifier: GPL-3.0-or-later
// Cápsula de estado (05 §2.3): Wi-Fi (en color de aviso si está conectado pero sin internet), Bluetooth
// (atenuado si está apagado, con un punto si hay algo conectado), volumen y batería, con porcentajes; los
// que caben según «detalle» (05 §2.5), la batería siempre. Todo por eventos (Pipewire, UPower,
// NetworkManager, BlueZ), nunca por consulta.
// Clic: Centro de control. Rueda del ratón: volumen. Clic medio: silenciar.
import QtQuick
import Quickshell
import Quickshell.Services.Pipewire
import Quickshell.Services.UPower
import Quickshell.Networking
import Quickshell.Bluetooth
import qs.comun

Item {
    id: c
    property var detalle: Medidas.derecha[0]
    property string pantalla
    // lo que mide en un nivel: 16 por ícono, 10 entre uno y otro, y 4 más su cifra si la lleva
    function ancho(x) {
        const cifra = t => 4 + Medidas.chicas(t)
        return 20 + 16 + (x.red && red ? cifra(textoRed) : 0) + 10 + 16 + 10 + 16 + (x.volumen ? cifra(textoVolumen) : 0)
             + (hayBateria ? 10 + 16 + cifra(carga + "%") + (cargando ? 4 + 13 : 0) : 0)
    }
    implicitWidth: ancho(detalle)
    Behavior on implicitWidth { Mov { clave: "crecer"; curvaNombre: "entra" } }
    implicitHeight: 30
    activeFocusOnTab: true
    Keys.onReturnPressed: Estado.alternarPanel("centro")
    Keys.onSpacePressed: Estado.alternarPanel("centro")
    AnilloFoco { mostrar: c.activeFocus }
    Keys.onUpPressed: Estado.atajo("subir-vol")
    Keys.onDownPressed: Estado.atajo("bajar-vol")

    readonly property var salida: Pipewire.defaultAudioSink
    PwObjectTracker { objects: [c.salida] }
    readonly property bool mudo: !!(salida && salida.audio && salida.audio.muted)
    readonly property int volumen: salida && salida.audio ? Math.round(salida.audio.volume * 100) : 0

    readonly property var bateria: UPower.displayDevice
    readonly property bool hayBateria: !!(bateria && bateria.isLaptopBattery)
    readonly property int carga: hayBateria ? Math.round(bateria.percentage * (bateria.percentage <= 1 ? 100 : 1)) : 0
    readonly property bool cargando: hayBateria && !UPower.onBattery

    readonly property var wifi: {
        const ds = Networking.devices ? Networking.devices.values : []
        for (let i = 0; i < ds.length; i++) if (ds[i].type === DeviceType.Wifi) return ds[i]
        return null
    }
    readonly property var red: {
        const ns = wifi && wifi.networks ? wifi.networks.values : []
        for (let i = 0; i < ns.length; i++) if (ns[i].connected) return ns[i]
        return null
    }
    readonly property bool cable: {
        const ds = Networking.devices ? Networking.devices.values : []
        for (let i = 0; i < ds.length; i++) if (ds[i].type === DeviceType.Wired && ds[i].connected) return true
        return false
    }
    readonly property bool bt: !!(Bluetooth.defaultAdapter && Bluetooth.defaultAdapter.enabled)
    readonly property bool btConectado: bt && Bluetooth.defaultAdapter.devices.values.some(x => x.connected)
    readonly property string textoRed: red ? Math.round(red.signalStrength * (red.signalStrength <= 1 ? 100 : 1)) + "%" : ""
    readonly property string textoVolumen: mudo ? "—" : volumen + "%"
    // conectado al Wi-Fi o al cable, pero sin salida a internet (o la red pide iniciar sesión en su página)
    readonly property bool sinInternet: (!!red || cable) && (Networking.connectivity === NetworkConnectivity.None
        || Networking.connectivity === NetworkConnectivity.Limited || Networking.connectivity === NetworkConnectivity.Portal)

    Toque { id: toque; pulsado: zona.pressed }   // el toque de Aunori: se hunde y sube con un rebote medido (04 §1.8)
    Rectangle {
        anchors.fill: parent; radius: height / 2
        color: Tema.alfa(Tema.tinte, zona.containsMouse ? 0.14 : 0.06)
        Behavior on color { MovColor { clave: "hover" } }
    }
    Row {
        id: fila
        anchors.centerIn: parent
        spacing: 10
        Row {
            spacing: 4; anchors.verticalCenter: parent.verticalCenter
            Icono { nombre: c.red ? "wifi" : (c.cable ? "cable" : "sin-red"); lado: 16; anchors.verticalCenter: parent.verticalCenter
                    color: c.sinInternet ? Tema.aviso : "transparent" }
            Texto { visible: !!c.red && c.detalle.red; text: c.textoRed
                    estilo: "meta"; tabular: true; color: Tema.texto; anchors.verticalCenter: parent.verticalCenter }
        }
        Icono { nombre: "bluetooth"; lado: 16; opacity: c.bt ? 1 : 0.4; anchors.verticalCenter: parent.verticalCenter
                Behavior on opacity { Mov { clave: "hover" } }
                Rectangle { x: 13; y: 0; width: 4; height: 4; radius: 2; color: Tema.acento2
                            opacity: c.btConectado ? 1 : 0; visible: opacity > 0.01; Behavior on opacity { Mov { clave: "hover" } } } }
        Row {
            spacing: 4; anchors.verticalCenter: parent.verticalCenter
            Icono { nombre: c.mudo ? "silencio" : "volumen"; lado: 16; anchors.verticalCenter: parent.verticalCenter }
            Texto { visible: c.detalle.volumen; text: c.textoVolumen; estilo: "meta"; tabular: true; color: Tema.texto; anchors.verticalCenter: parent.verticalCenter }
        }
        Row {
            id: batFila
            visible: c.hayBateria
            spacing: 4; anchors.verticalCenter: parent.verticalCenter
            // al conectar el cargador, una luz verde se enciende en la pila y esta late una vez, medida
            Connections {
                target: Latido
                function onPulsoCargaChanged() { luzCarga.lanzar(); toqueBat.latir(2) }
            }
            // la pila se llena según la carga: marco del ícono y relleno de verdad
            Item {
                id: batIco
                width: 16; height: 16; anchors.verticalCenter: parent.verticalCenter
                Onda { id: luzCarga; recortar: false; color: Tema.exito; fuerza: 0.42; duracion: Tema.tiempo("onda_larga") }
                Toque { id: toqueBat }
                Icono { anchors.fill: parent; nombre: "bateria-marco"; lado: 16
                        color: c.carga <= 15 && !c.cargando ? Tema.error : "transparent" }
                Rectangle {
                    x: 3.7; y: 6.3; height: 3.4; radius: 1.2
                    width: Math.max(1.2, 7.4 * c.carga / 100)
                    color: c.cargando ? Tema.exito : c.carga <= 15 ? Tema.error : Tema.mezcla(Tema.acento2, Tema.brilloFin, 0.3)
                    Behavior on color { MovColor { clave: "hover" } }
                    Behavior on width { Mov { clave: "hover" } }
                }
            }
            Texto { text: c.carga + "%"; estilo: "meta"; tabular: true; color: Tema.texto; anchors.verticalCenter: parent.verticalCenter }
            Icono { opacity: c.cargando ? 1 : 0; visible: opacity > 0.01; nombre: "rayo"; lado: 13; anchors.verticalCenter: parent.verticalCenter
                    Behavior on opacity { Mov { clave: "hover" } } }
        }
    }
    Onda { id: ondaEst; radio: c.height / 2; color: Tema.brilloFin; fuerza: 0.20 }
    MouseArea {
        id: zona
        anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
        acceptedButtons: Qt.LeftButton | Qt.MiddleButton
        onContainsMouseChanged: Estado.hoverBarra("estado", containsMouse, c.pantalla)
        onClicked: ev => { ondaEst.lanzar(ev.x, ev.y); if (ev.button === Qt.MiddleButton) Estado.atajo("silenciar"); else Estado.alternarPanel("centro") }
        onWheel: ev => { if (ev.pixelDelta.y !== 0) { ev.accepted = false; return }   // touchpad: el gesto de la barra
                         Estado.atajo(ev.angleDelta.y > 0 ? "subir-vol" : "bajar-vol") }
    }
}
