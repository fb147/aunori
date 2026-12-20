// SPDX-License-Identifier: GPL-3.0-or-later
// Cápsula de estado (05 §2.3): Wi-Fi, Bluetooth (atenuado si está apagado), volumen y batería, con
// porcentajes. Todo por eventos (Pipewire, UPower, NetworkManager, BlueZ), nunca por consulta.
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
    implicitWidth: fila.implicitWidth + 20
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

    scale: zona.pressed ? 0.96 : 1
    Behavior on scale { Mov { clave: "pulsar" } }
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
            Icono { nombre: c.red ? "wifi" : (c.cable ? "cable" : "sin-red"); lado: 16; anchors.verticalCenter: parent.verticalCenter }
            Texto { visible: !!c.red; text: c.red ? Math.round(c.red.signalStrength * (c.red.signalStrength <= 1 ? 100 : 1)) + "%" : ""
                    estilo: "meta"; tabular: true; color: Tema.texto; anchors.verticalCenter: parent.verticalCenter }
        }
        Icono { nombre: "bluetooth"; lado: 16; opacity: c.bt ? 1 : 0.4; anchors.verticalCenter: parent.verticalCenter
                Behavior on opacity { Mov { clave: "hover" } } }
        Row {
            spacing: 4; anchors.verticalCenter: parent.verticalCenter
            Icono { nombre: c.mudo ? "silencio" : "volumen"; lado: 16; anchors.verticalCenter: parent.verticalCenter }
            Texto { text: c.mudo ? "—" : c.volumen + "%"; estilo: "meta"; tabular: true; color: Tema.texto; anchors.verticalCenter: parent.verticalCenter }
        }
        Row {
            id: batFila
            visible: c.hayBateria
            spacing: 4; anchors.verticalCenter: parent.verticalCenter
            // Una sola onda verde lenta y clara cuando se conecta el cargador
            Connections {
                target: Latido
                function onPulsoCargaChanged() { if (!Tema.reducido) pulsoBat.restart() }
            }
            ParallelAnimation {
                id: pulsoBat
                SequentialAnimation {
                    NumberAnimation { target: batIco; property: "scale"; from: 1.0; to: 1.24; duration: Tema.tiempo("golpe"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
                    NumberAnimation { target: batIco; property: "scale"; to: 1.0; duration: Tema.tiempo("golpe_vuelve"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
                }
                NumberAnimation { target: batHalo; property: "opacity"; from: 0.92; to: 0; duration: Tema.tiempo("onda_larga"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
                NumberAnimation { target: batHalo; property: "scale"; from: 0.70; to: 2.25; duration: Tema.tiempo("onda_larga"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
            }
            // la pila se llena según la carga: marco del ícono y relleno de verdad
            Item {
                id: batIco
                width: 16; height: 16; anchors.verticalCenter: parent.verticalCenter
                Rectangle {
                    id: batHalo
                    anchors.centerIn: parent; width: 18; height: 18; radius: 9
                    color: Tema.alfa(Tema.exito, 0.32)
                    border.width: 1.5; border.color: Tema.alfa(Tema.exito, 0.90)
                    opacity: 0; visible: opacity > 0.01
                }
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
        onClicked: ev => { ondaEst.lanzar(ev.x, ev.y); if (ev.button === Qt.MiddleButton) Estado.atajo("silenciar"); else Estado.alternarPanel("centro") }
        onWheel: ev => { if (ev.pixelDelta.y !== 0) { ev.accepted = false; return }   // touchpad: el gesto de la barra
                         Estado.atajo(ev.angleDelta.y > 0 ? "subir-vol" : "bajar-vol") }
    }
}
