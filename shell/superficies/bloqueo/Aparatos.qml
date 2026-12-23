// SPDX-License-Identifier: GPL-3.0-or-later
// La batería y la red en el bloqueo: solo para saberlo, no se tocan.
import QtQuick
import Quickshell.Networking
import Quickshell.Services.UPower
import qs.comun

Row {
    id: a
    spacing: 18
    readonly property var pila: UPower.displayDevice
    readonly property bool hayPila: !!(pila && pila.isLaptopBattery)
    readonly property int carga: hayPila ? Math.round(pila.percentage * (pila.percentage <= 1 ? 100 : 1)) : 0
    readonly property bool cargando: hayPila && !UPower.onBattery
    readonly property var _tarjetas: Networking.devices ? Networking.devices.values : []
    readonly property var wifi: { const t = _tarjetas.find(d => d.type === DeviceType.Wifi)
                                  return t && t.networks ? t.networks.values.find(n => n.connected) || null : null }
    readonly property bool cable: _tarjetas.some(d => d.type === DeviceType.Wired && d.connected)

    Row {
        visible: a.hayPila; spacing: 6; anchors.verticalCenter: parent.verticalCenter
        Item {
            width: 18; height: 18; anchors.verticalCenter: parent.verticalCenter
            Icono { anchors.fill: parent; nombre: "bateria-marco"; lado: 18; color: a.carga <= 15 && !a.cargando ? Tema.error : "transparent" }
            Rectangle { x: 4.2; y: 7.1; height: 3.8; radius: 1.3; width: Math.max(1.2, 8.3 * a.carga / 100)
                        color: a.cargando ? Tema.exito : a.carga <= 15 ? Tema.error : Tema.mezcla(Tema.acento2, Tema.brilloFin, 0.3) }
        }
        Texto { text: Idioma.pct(a.carga); estilo: "control"; tabular: true; color: Tema.texto; anchors.verticalCenter: parent.verticalCenter }
        Icono { visible: a.cargando; nombre: "rayo"; lado: 14; anchors.verticalCenter: parent.verticalCenter }
    }
    Row {
        spacing: 6; anchors.verticalCenter: parent.verticalCenter
        Icono { nombre: a.wifi ? "wifi" : a.cable ? "cable" : "sin-red"; lado: 17; anchors.verticalCenter: parent.verticalCenter }
        Texto { text: a.wifi ? a.wifi.name : a.cable ? Idioma.t("Cable") : Idioma.t("Sin red"); estilo: "control"; color: Tema.texto; elide: Text.ElideRight
                width: Math.min(implicitWidth, 200); anchors.verticalCenter: parent.verticalCenter }
    }
}
