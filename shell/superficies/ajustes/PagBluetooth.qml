// SPDX-License-Identifier: GPL-3.0-or-later
// Ajustes › Bluetooth: encendido, buscar, y cada dispositivo con conectar, emparejar y olvidar.
import QtQuick
import Quickshell.Bluetooth
import qs.comun
import qs.controles

Pagina {
    id: p
    titulo: "Bluetooth"
    explica: Idioma.t("Empareja audífonos, bocinas, ratones y mandos.")
    readonly property var ad: Bluetooth.defaultAdapter
    onVisibleChanged: if (!visible && p.ad && p.ad.discovering) p.ad.discovering = false
    Component.onDestruction: if (p.ad && p.ad.discovering) p.ad.discovering = false
    Grupo {
        Fila { aj: p.aj; clave: "bt"; titulo: "Bluetooth"; disponible: !!p.ad; motivo: Idioma.t("este equipo no tiene Bluetooth")
               detalle: p.ad && p.ad.enabled ? Idioma.t("Encendido") : Idioma.t("Apagado")
            Interruptor { encendido: !!p.ad && p.ad.enabled; onCambiado: x => p.hacer(["bt", "encendido", x ? "sí" : "no"], "bt") } }
    }
    Grupo {
        visible: !!p.ad && p.ad.enabled
        titulo: Idioma.t("Dispositivos")
        Fila { aj: p.aj; clave: "dispositivos"; titulo: Idioma.t("Dispositivos")
               detalle: p.ad && p.ad.discovering ? Idioma.t("Buscando dispositivos cerca…") : Idioma.t("Pon el dispositivo en modo de emparejar y busca")
            Boton { mini: true; tipo: "secundario"; texto: p.ad && p.ad.discovering ? Idioma.t("Detener") : Idioma.t("Buscar")
                    onPulsado: p.ad.discovering = !p.ad.discovering } }
        DispositivosBt { x: 14; width: parent.width - 28; adaptador: p.ad; activo: p.visible; buscar: false; conOlvidar: true; bottomPadding: 12 }
    }
}
