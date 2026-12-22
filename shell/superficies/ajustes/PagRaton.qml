// SPDX-License-Identifier: GPL-3.0-or-later
// Ajustes › Ratón y touchpad.
import QtQuick
import Quickshell
import Quickshell.Io
import qs.comun
import qs.controles

Pagina {
    id: p
    titulo: Idioma.t("Ratón y touchpad")
    readonly property var e: p.est.entrada || ({})
    FileView { id: fHw; path: (Quickshell.env("XDG_CONFIG_HOME") || Quickshell.env("HOME") + "/.config") + "/aunori/hardware.json"; printErrors: false }
    readonly property bool _hwTouchpad: { try { return JSON.parse(fHw.text()).touchpad === true } catch (er) { return false } }
    readonly property bool hayTouchpad: p.est.touchpad !== undefined ? !!p.est.touchpad : _hwTouchpad
    Grupo {
        Fila { aj: p.aj; clave: "sensibilidad"; titulo: Idioma.t("Sensibilidad"); detalle: Idioma.t("Qué tan rápido se mueve el puntero")
            Deslizador { width: 260; tipo: "brillo"; icono: "dedo"
                         minimo: -100; maximo: 100; paso: 1; conRueda: false
                         valor: Math.round((p.e.sensibilidad || 0) * 100)
                         formato: v => {
                             const n = Math.round(v)
                             return n === 0 ? Idioma.t("Normal") : n < 0 ? Idioma.t("Lenta {n} %", { n: Math.abs(n) }) : Idioma.t("Rápida {n} %", { n: Math.abs(n) })
                         }
                         onSoltado: v => p.hacer(["entrada", "raton", (Math.round(v) / 100).toFixed(2)], "sensibilidad") } }
        Fila { aj: p.aj; clave: "plana"; titulo: Idioma.t("Aceleración plana"); detalle: Idioma.t("El puntero recorre lo mismo que tu mano, sin acelerar; para juegos y diseño")
            Interruptor { encendido: !!p.e.plana; onCambiado: x => p.hacer(["entrada", "raton", "plana", x ? "sí" : "no"], "plana") } }
        Fila { aj: p.aj; clave: "natural-raton"; titulo: Idioma.t("Rueda al revés"); detalle: Idioma.t("Girar la rueda hacia ti sube el contenido")
            Interruptor { encendido: !!p.e.natural_raton; onCambiado: x => p.hacer(["entrada", "raton", "natural", x ? "sí" : "no"], "natural-raton") } }
        Fila { aj: p.aj; clave: "zurdo"; titulo: Idioma.t("Para zurdos"); detalle: Idioma.t("El botón derecho hace el clic principal")
            Interruptor { encendido: !!p.e.zurdo; onCambiado: x => p.hacer(["entrada", "raton", "zurdo", x ? "sí" : "no"], "zurdo") } }
    }
    Grupo {
        titulo: Idioma.t("Touchpad")
        Fila { aj: p.aj; clave: "natural"; titulo: Idioma.t("Desplazamiento natural"); detalle: Idioma.t("El contenido sigue a los dedos, como en un teléfono")
               disponible: p.hayTouchpad; motivo: Idioma.t("no hay touchpad")
            Interruptor { encendido: !!p.e.natural; onCambiado: x => p.hacer(["entrada", "touchpad", "natural", x ? "sí" : "no"], "natural") } }
        Fila { aj: p.aj; clave: "toque"; titulo: Idioma.t("Tocar para hacer clic"); disponible: p.hayTouchpad; motivo: Idioma.t("no hay touchpad")
            Interruptor { encendido: p.e.toque !== false; onCambiado: x => p.hacer(["entrada", "touchpad", "toque", x ? "sí" : "no"], "toque") } }
        Fila { aj: p.aj; clave: "escribiendo"; titulo: Idioma.t("Desactivar al escribir"); disponible: p.hayTouchpad; motivo: Idioma.t("no hay touchpad")
            Interruptor { encendido: p.e.escribiendo !== false; onCambiado: x => p.hacer(["entrada", "touchpad", "escribiendo", x ? "sí" : "no"], "escribiendo") } }
        Fila { aj: p.aj; clave: "touchpad-raton"; titulo: Idioma.t("Apagar con un ratón conectado"); detalle: Idioma.t("Al quitar el ratón vuelve solo. La tecla del touchpad lo enciende o apaga cuando quieras")
               disponible: p.hayTouchpad; motivo: Idioma.t("no hay touchpad")
            Interruptor { encendido: !!p.e.touchpad_raton; onCambiado: x => p.hacer(["entrada", "touchpad", "raton", x ? "sí" : "no"], "touchpad-raton") } }
    }
}
