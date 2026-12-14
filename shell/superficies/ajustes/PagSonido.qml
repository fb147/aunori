// SPDX-License-Identifier: GPL-3.0-or-later
// Ajustes › Sonido: salida y entrada (dispositivos de PipeWire), volumen, micrófono y sonidos.
import QtQuick
import Quickshell.Services.Pipewire
import qs.comun
import qs.controles

Pagina {
    id: p
    titulo: Idioma.t("Sonido")
    explica: Idioma.t("Elige por dónde suena y por dónde escucha el equipo.")
    readonly property var nodos: Pipewire.nodes.values.filter(n => n.audio && !n.isStream)
    readonly property var salidas: nodos.filter(n => n.isSink)
    readonly property var entradas: nodos.filter(n => !n.isSink)
    readonly property var sal: Pipewire.defaultAudioSink
    readonly property var ent: Pipewire.defaultAudioSource || entradas[0] || null   // sin entrada elegida, la primera
    PwObjectTracker { objects: [p.sal, p.ent] }

    Grupo {
        titulo: Idioma.t("Salida")
        Fila { aj: p.aj; clave: "salida"; titulo: Idioma.t("Salida"); disponible: p.salidas.length > 0; motivo: Idioma.t("PipeWire no encontró bocinas ni audífonos")
               detalle: p.sal ? (p.sal.description || p.sal.name) : "" }
        Repeater {
            model: p.salidas.length > 1 ? p.salidas : []
            Fila { required property var modelData; aj: p.aj; clave: "salida-" + modelData.id; titulo: "· " + (modelData.description || modelData.name)
                Boton { mini: true; tipo: "secundario"; visible: p.sal !== modelData; texto: Idioma.t("Usar")
                        onPulsado: p.hacer(["sonido", "salida", String(modelData.id)], "salida-" + modelData.id) } }
        }
        Fila { aj: p.aj; clave: "volumen"; titulo: Idioma.t("Volumen"); disponible: !!(p.sal && p.sal.audio); motivo: Idioma.t("no hay salida de sonido")
            Deslizador { width: 260; tipo: "volumen"; minimo: 0; maximo: 100; paso: 1; conRueda: false
                         valor: p.sal && p.sal.audio ? Math.min(100, Math.round(p.sal.audio.volume * 100)) : 0
                         onCambiado: v => { Estado.deslizando(); if (p.sal && p.sal.audio) p.sal.audio.volume = Math.max(0, Math.min(1, v / 100)) }
                         onSoltado: v => p.hacer(["sonido", "vol", String(Math.round(v))], "volumen") } }
        Fila { aj: p.aj; clave: "silenciar"; titulo: Idioma.t("Silenciar"); disponible: !!(p.sal && p.sal.audio); motivo: Idioma.t("no hay salida de sonido")
            Interruptor { encendido: !!(p.sal && p.sal.audio && p.sal.audio.muted)
                          onCambiado: x => p.hacer(["sonido", "silenciar", x ? "sí" : "no"], "silenciar") } }
    }
    Grupo {
        titulo: Idioma.t("Entrada")
        Fila { aj: p.aj; clave: "entrada"; titulo: Idioma.t("Entrada"); disponible: p.entradas.length > 0; motivo: Idioma.t("no hay micrófono")
               detalle: p.ent ? (p.ent.description || p.ent.name) : "" }
        Repeater {
            model: p.entradas.length > 1 ? p.entradas : []
            Fila { required property var modelData; aj: p.aj; clave: "entrada-" + modelData.id; titulo: "· " + (modelData.description || modelData.name)
                Boton { mini: true; tipo: "secundario"; visible: p.ent !== modelData; texto: Idioma.t("Usar")
                        onPulsado: p.hacer(["sonido", "entrada", String(modelData.id)], "entrada-" + modelData.id) } }
        }
        Fila { aj: p.aj; clave: "vol-entrada"; titulo: Idioma.t("Volumen del micrófono"); disponible: !!(p.ent && p.ent.audio); motivo: Idioma.t("no hay micrófono")
               detalle: Idioma.t("Qué tan fuerte te oyen; 100 % es lo normal")
            Deslizador { width: 260; tipo: "volumen"; icono: "microfono"; minimo: 0; maximo: 150; paso: 1; conRueda: false
                         valor: p.ent && p.ent.audio ? Math.min(150, Math.round(p.ent.audio.volume * 100)) : 0
                         onCambiado: v => { Estado.deslizando(); if (p.ent && p.ent.audio) p.ent.audio.volume = Math.max(0, Math.min(1.5, v / 100)) }
                         onSoltado: v => p.hacer(["sonido", "vol-entrada", String(Math.round(v))], "vol-entrada") } }
        Fila { aj: p.aj; clave: "mic"; titulo: Idioma.t("Silenciar el micrófono"); disponible: !!(p.ent && p.ent.audio); motivo: Idioma.t("no hay micrófono")
            Interruptor { encendido: !!(p.ent && p.ent.audio && p.ent.audio.muted)
                          onCambiado: x => p.hacer(["sonido", "microfono", x ? "sí" : "no"], "mic") } }
    }
    Grupo {
        Fila { aj: p.aj; clave: "sonidos"; titulo: Idioma.t("Sonidos del sistema"); detalle: Idioma.t("Avisos, volumen y capturas; respetan No molestar")
            Interruptor { encendido: (Estado.ajustes.apariencia || {}).sonidos !== false
                          onCambiado: x => p.hacer(["apariencia", "sonidos", x ? "sí" : "no"], "sonidos") } }
    }
}
