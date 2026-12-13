// SPDX-License-Identifier: GPL-3.0-or-later
// Ajustes › Fecha e idioma.
import QtQuick
import Quickshell.Io
import qs.comun
import qs.controles

Pagina {
    id: p
    titulo: "Fecha e idioma"
    readonly property var f: p.est.fecha || ({})
    property var zonas: []
    property string busca: ""
    Process { running: true; command: ["aunori", "fecha", "zonas", "--json"]
              stdout: StdioCollector { onStreamFinished: { try { p.zonas = JSON.parse(text).datos.zonas } catch (e) { } } } }

    Connections {
        target: p.aj; ignoreUnknownSignals: true
        function onHecha(clave, ok) {
            if (clave === "zona" && ok) { buscaZona.texto = ""; p.busca = "" }
            else if (clave === "ciudad" && ok) ciudad.texto = ""
        }
    }

    Grupo {
        Fila { aj: p.aj; clave: "ntp"; titulo: "Hora automática"; detalle: p.est.ntp_sincronizado ? "Sincronizada por internet" : "Sin sincronizar"
            Interruptor { encendido: !!p.est.ntp; onCambiado: x => p.hacer(["fecha", "ntp", x ? "sí" : "no"], "ntp") } }
        Fila { aj: p.aj; clave: "zona"; titulo: "Zona horaria"; detalle: p.est.zona || "" }
        Column {
            x: 14; width: parent.width - 28; spacing: 6; bottomPadding: 10
            Campo { id: buscaZona; width: Math.min(300, parent.width); icono: "buscar"; pista: "Busca tu ciudad (en inglés: Mexico_City)"; onTextoChanged: p.busca = texto }
            Flow { width: parent.width; spacing: 6
                Repeater { model: p.busca.length > 1 ? p.zonas.filter(z => z.toLowerCase().indexOf(p.busca.toLowerCase().replace(/ /g, "_")) >= 0).slice(0, 10) : []
                    Chip { required property string modelData; texto: modelData.replace(/_/g, " ")
                           elegido: modelData === p.est.zona; icono: elegido ? "hecho" : ""
                           onPulsado: p.hacer(["fecha", "zona", modelData], "zona") } } }
        }
    }
    Grupo {
        titulo: "Clima"
        Fila { aj: p.aj; clave: "ciudad"; titulo: "Ciudad del clima"
               detalle: (Estado.ajustes.ubicacion || {}).nombre ? "Ahora: " + Estado.ajustes.ubicacion.nombre : "Sin ciudad: el clima está apagado y el sol sigue horas fijas"
            Flow { width: Math.min(380, p.width - 60); spacing: 6
                Campo { id: ciudad; width: Math.min(200, parent.width); icono: "buscar"; pista: "Escribe tu ciudad"
                        onAceptado: if (texto.trim()) p.hacer(["clima", "ubicar", texto.trim()], "ciudad") }
                Boton { mini: true; texto: "Usar"; enabled: ciudad.texto.trim() !== ""
                        onPulsado: p.hacer(["clima", "ubicar", ciudad.texto.trim()], "ciudad") }
                Boton { mini: true; tipo: "secundario"; texto: "Olvidar"; visible: !!(Estado.ajustes.ubicacion || {}).nombre
                        onPulsado: p.hacer(["clima", "olvidar"], "ciudad") } } }
    }
    Grupo {
        Fila { aj: p.aj; clave: "24h"; titulo: "Reloj de 24 horas"
            Interruptor { encendido: p.f["24h"] !== false; onCambiado: x => p.hacer(["fecha", "formato", "24h", x ? "sí" : "no"], "24h") } }
        Fila { aj: p.aj; clave: "semana"; titulo: "La semana empieza en"
            Segmentado { opciones: ["Lunes", "Domingo"]; actual: p.f.semana === "domingo" ? 1 : 0
                         onElegido: i => p.hacer(["fecha", "formato", "semana", i ? "domingo" : "lunes"], "semana") } }
        Fila { aj: p.aj; clave: "idioma"; titulo: "Idioma"
               detalle: (p.est.idioma_nombre || p.est.idioma || "Sistema") + " · Aunori está en español por ahora; el idioma del sistema se cambia en /etc/locale.conf" }
    }
}
