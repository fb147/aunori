// SPDX-License-Identifier: GPL-3.0-or-later
// Ajustes › Bluetooth: encenderlo, dejar que otros vean este equipo un rato, y tus aparatos con los que hay cerca
// (vincular, conectar y olvidar). La lista es la misma del Centro de control (05 §4).
import QtQuick
import qs.comun
import qs.controles

Pagina {
    id: p
    titulo: "Bluetooth"
    explica: Idioma.t("Audífonos, bocinas, teclados, ratones, controles y teléfonos.")
    Grupo {
        Fila { aj: p.aj; clave: "bt"; titulo: "Bluetooth"; disponible: !!Vinculos.adaptador; motivo: Idioma.t("este equipo no tiene Bluetooth")
               detalle: Vinculos.encendido ? Idioma.t("Encendido") : Idioma.t("Apagado")
            Interruptor { encendido: Vinculos.encendido; onCambiado: x => p.hacer(["bt", "encendido", x ? "sí" : "no"], "bt") } }
        Fila { aj: p.aj; clave: "bt_visible"; visible: Vinculos.encendido; titulo: Idioma.t("Dejar que otros lo vean")
               detalle: Vinculos.visible ? Idioma.t("Ahora se ve como «{nombre}». Se oculta solo en 3 minutos.", { nombre: Vinculos.adaptador.name })
                                         : Idioma.t("Para vincular desde un teléfono u otra computadora. Lo verán como «{nombre}».", { nombre: Vinculos.encendido ? Vinculos.adaptador.name : "" })
            Interruptor { encendido: Vinculos.visible; onCambiado: x => Vinculos.dejarVer(x) } }
    }
    Grupo {
        titulo: Idioma.t("Aparatos")
        DispositivosBt { x: 14; width: parent.width - 28; activo: p.visible; conOlvidar: true; topPadding: 12; bottomPadding: 14 }
    }
}
