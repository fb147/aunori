// SPDX-License-Identifier: GPL-3.0-or-later
// Ajustes › Ratón y touchpad.
import QtQuick
import Quickshell
import Quickshell.Io
import qs.comun
import qs.controles

Pagina {
    id: p
    titulo: "Ratón y touchpad"
    readonly property var e: p.est.entrada || ({})
    FileView { id: fHw; path: (Quickshell.env("XDG_CONFIG_HOME") || Quickshell.env("HOME") + "/.config") + "/aunori/hardware.json"; printErrors: false }
    readonly property bool _hwTouchpad: { try { return JSON.parse(fHw.text()).touchpad === true } catch (er) { return false } }
    readonly property bool hayTouchpad: p.est.touchpad !== undefined ? !!p.est.touchpad : _hwTouchpad
    Grupo {
        Fila { aj: p.aj; clave: "sensibilidad"; titulo: "Sensibilidad"; detalle: "Qué tan rápido se mueve el puntero"
            Deslizador { width: 260; tipo: "brillo"; icono: "dedo"
                         minimo: -100; maximo: 100; paso: 1; conRueda: false
                         valor: Math.round((p.e.sensibilidad || 0) * 100)
                         formato: v => {
                             const n = Math.round(v)
                             return n === 0 ? "Normal" : (n < 0 ? "Lenta " : "Rápida ") + Math.abs(n) + " %"
                         }
                         onSoltado: v => p.hacer(["entrada", "raton", (Math.round(v) / 100).toFixed(2)], "sensibilidad") } }
        Fila { aj: p.aj; clave: "plana"; titulo: "Aceleración plana"; detalle: "El puntero recorre lo mismo que tu mano, sin acelerar; para juegos y diseño"
            Interruptor { encendido: !!p.e.plana; onCambiado: x => p.hacer(["entrada", "raton", "plana", x ? "sí" : "no"], "plana") } }
        Fila { aj: p.aj; clave: "natural-raton"; titulo: "Rueda al revés"; detalle: "Girar la rueda hacia ti sube el contenido"
            Interruptor { encendido: !!p.e.natural_raton; onCambiado: x => p.hacer(["entrada", "raton", "natural", x ? "sí" : "no"], "natural-raton") } }
        Fila { aj: p.aj; clave: "zurdo"; titulo: "Para zurdos"; detalle: "El botón derecho hace el clic principal"
            Interruptor { encendido: !!p.e.zurdo; onCambiado: x => p.hacer(["entrada", "raton", "zurdo", x ? "sí" : "no"], "zurdo") } }
    }
    Grupo {
        titulo: "Touchpad"
        Fila { aj: p.aj; clave: "natural"; titulo: "Desplazamiento natural"; detalle: "El contenido sigue a los dedos, como en un teléfono"
               disponible: p.hayTouchpad; motivo: "no hay touchpad"
            Interruptor { encendido: !!p.e.natural; onCambiado: x => p.hacer(["entrada", "touchpad", "natural", x ? "sí" : "no"], "natural") } }
        Fila { aj: p.aj; clave: "toque"; titulo: "Tocar para hacer clic"; disponible: p.hayTouchpad; motivo: "no hay touchpad"
            Interruptor { encendido: p.e.toque !== false; onCambiado: x => p.hacer(["entrada", "touchpad", "toque", x ? "sí" : "no"], "toque") } }
        Fila { aj: p.aj; clave: "escribiendo"; titulo: "Desactivar al escribir"; disponible: p.hayTouchpad; motivo: "no hay touchpad"
            Interruptor { encendido: p.e.escribiendo !== false; onCambiado: x => p.hacer(["entrada", "touchpad", "escribiendo", x ? "sí" : "no"], "escribiendo") } }
    }
}
