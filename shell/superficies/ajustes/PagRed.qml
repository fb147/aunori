// SPDX-License-Identifier: GPL-3.0-or-later
// Ajustes › Red: Wi-Fi, cable, modo avión, redes (RedesWifi) y VPN.
import QtQuick
import Quickshell.Networking
import qs.comun
import qs.controles

Pagina {
    id: p
    titulo: Idioma.t("Red")
    explica: Idioma.t("Conéctate a una red Wi-Fi. Las contraseñas las guarda NetworkManager en este equipo.")
    readonly property var devs: Networking.devices ? Networking.devices.values : []
    readonly property var wifi: devs.find(d => d.type === DeviceType.Wifi) || null
    readonly property var cable: devs.find(d => d.type === DeviceType.Wired) || null
    readonly property int nRedes: wifi && wifi.networks ? wifi.networks.values.length : 0
    readonly property var vpns: p.est.vpns || (p.est.vpn ? [{ nombre: p.est.vpn, tipo: "vpn", activa: !!p.est.vpn_activa }] : [])
    readonly property bool hayRadios: p.est.hay_radios !== undefined ? !!p.est.hay_radios : (!!p.wifi || Estado.hayWifi || !!p.est.avion)

    Grupo {
        Fila { aj: p.aj; clave: "wifi"; titulo: "Wi-Fi"; detalle: Networking.wifiEnabled ? Idioma.t("Encendido") : Idioma.t("Apagado")
               disponible: !!p.wifi || Estado.hayWifi; motivo: Idioma.t("este equipo no tiene tarjeta de Wi-Fi")
            Interruptor { encendido: Networking.wifiEnabled; onCambiado: x => p.hacer(["red", "wifi", x ? "sí" : "no"], "wifi") } }
        Fila { aj: p.aj; clave: "cable"; titulo: Idioma.t("Red por cable")
               disponible: !!p.cable; motivo: Idioma.t("este equipo no tiene puerto Ethernet")
               detalle: p.cable ? (p.cable.connected ? Idioma.t("Conectada") : Idioma.t("Cable desconectado")) : "" }
        Fila { aj: p.aj; clave: "avion"; titulo: Idioma.t("Modo avión"); detalle: Idioma.t("Apaga Wi-Fi y Bluetooth a la vez")
               disponible: p.hayRadios; motivo: Idioma.t("este equipo no tiene radios inalámbricos")
            Interruptor { encendido: !!p.est.avion; onCambiado: x => p.hacer(["red", "avion", x ? "sí" : "no"], "avion") } }
    }
    Grupo {
        titulo: Idioma.t("Redes")
        visible: !!p.wifi && Networking.wifiEnabled
        Fila { aj: p.aj; clave: "redes"; titulo: Idioma.t("Redes"); detalle: p.nRedes ? Idioma.n(p.nRedes, "1 a la vista", "{n} a la vista") : Idioma.t("Buscando…") }
        RedesWifi { x: 14; width: parent.width - 28; wifi: p.wifi; activo: p.visible; max: 12; conOlvidar: true; bottomPadding: 12 }
    }
    Grupo {
        Fila { aj: p.aj; clave: "vpn"; titulo: "VPN"
               detalle: p.vpns.length === 0 ? Idioma.t("Ninguna todavía: importa el archivo .ovpn o .conf de tu proveedor")
                      : (p.vpns.some(v => v.activa) ? Idioma.t("Conectada: {lista}", { lista: p.vpns.filter(v => v.activa).map(v => v.nombre).join(", ") })
                                                    : Idioma.n(p.vpns.length, "1 configurada", "{n} configuradas"))
            Boton { mini: true; tipo: "secundario"; texto: Idioma.t("Importar…"); enabled: !elegirVpn.ocupado
                    onPulsado: { p.ponerError("vpn", ""); elegirVpn.pedir(["red", "vpn-elegir"]) } } }
        Repeater {
            model: p.vpns
            Fila {
                required property var modelData
                aj: p.aj; clave: "vpn-" + modelData.nombre; titulo: "· " + modelData.nombre
                detalle: modelData.activa ? Idioma.t("Conectada") : Idioma.t("Desconectada")
                Row { spacing: 8
                    Boton { mini: true; tipo: "secundario"; texto: Idioma.t("Quitar")
                            onPulsado: p.hacer(["red", "vpn-quitar", modelData.nombre], "vpn-" + modelData.nombre) }
                    Interruptor { encendido: !!modelData.activa
                                  onCambiado: x => p.hacer(["red", "vpn", modelData.nombre, x ? "sí" : "no"], "vpn-" + modelData.nombre) }
                }
            }
        }
        Pedido { id: elegirVpn; onRespuesta: (ok, mensaje) => { p.ponerError("vpn", ok ? "" : mensaje); if (p.aj) p.aj.leer() } }
    }
}
