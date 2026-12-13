// SPDX-License-Identifier: GPL-3.0-or-later
// Ajustes › Impresoras: las de CUPS y el asistente de la distribución para agregar una (o, sin él,
// la página de administración de CUPS).
import QtQuick
import Quickshell
import Quickshell.Io
import qs.comun
import qs.controles

Pagina {
    id: p
    titulo: "Impresoras"
    readonly property bool hayAsistente: !!Estado.entrada("system-config-printer")
    property var lista: null             // null: buscando (CUPS tarda un segundo en mirar la red)
    property string errorLeer: ""
    property bool cargando: false

    function recargar() {
        if (!p.est.cups || leer.running) return
        p.errorLeer = ""
        p.cargando = true
        leer.running = true
    }
    Component.onCompleted: if (p.est.cups) recargar()
    onVisibleChanged: if (visible && p.est.cups && p.lista === null) recargar()
    onEstChanged: if (p.visible && p.est.cups && p.lista === null) recargar()

    Process {
        id: leer
        property string _out: ""
        property string _err: ""
        property int _streams: 0
        property bool _salio: false
        property int _code: 0
        function _fin() {
            if (!_salio || _streams < 2) return
            p.cargando = false
            let ok = false
            try {
                const j = JSON.parse(_out)
                if (j && j.ok) {
                    p.lista = (j.datos && j.datos.impresoras) || []
                    p.errorLeer = ""
                    ok = true
                } else {
                    p.errorLeer = (j && j.mensaje) || "No se pudo consultar las impresoras."
                }
            } catch (e) {
                p.errorLeer = (_err || _out).trim().split("\n").pop() || "No se pudo leer la respuesta de CUPS."
            }
            if (!ok) p.lista = []
        }
        command: ["aunori", "ajustes", "impresoras", "--json"]
        stdout: StdioCollector { onStreamFinished: { leer._out = text; leer._streams++; leer._fin() } }
        stderr: StdioCollector { onStreamFinished: { leer._err = text; leer._streams++; leer._fin() } }
        onRunningChanged: if (running) { _streams = 0; _salio = false; _out = ""; _err = "" }
        onExited: code => { _code = code; _salio = true; _fin() }
    }
    Grupo {
        Fila { aj: p.aj; clave: "impresoras"; titulo: "Impresoras"; disponible: !!p.est.cups
               motivo: p.est.cups_instalado
                   ? "el servicio de impresoras (CUPS) está detenido (sudo systemctl enable --now cups)"
                   : "falta CUPS (sudo pacman -S cups y sudo systemctl enable --now cups)"
               detalle: p.cargando ? "Buscando…"
                      : p.lista === null ? "Buscando…"
                      : p.lista.length === 0 ? "Ninguna todavía"
                      : p.lista.length + (p.lista.length === 1 ? " impresora" : " impresoras")
            Row { spacing: 8
                Boton { mini: true; tipo: "secundario"; texto: p.cargando ? "Buscando…" : "Actualizar"
                        enabled: !!p.est.cups && !p.cargando; onPulsado: p.recargar() }
                // sin el asistente, la página de CUPS en el navegador
                Boton { mini: true; texto: "Agregar…"
                        onPulsado: { if (p.hayAsistente) Estado.abrir("system-config-printer")
                                     else Quickshell.execDetached(["xdg-open", "http://localhost:631/admin"])
                                     p.aj.cerrar() } }
            }
        }
        Texto { visible: p.errorLeer !== ""; x: 14; width: parent.width - 28; wrapMode: Text.WordWrap
                estilo: "meta"; color: Tema.error; text: p.errorLeer; bottomPadding: 8 }
        Repeater {
            model: p.lista || []
            Fila {
                required property var modelData
                readonly property string nombre: typeof modelData === "string" ? modelData : (modelData.nombre || "")
                readonly property bool pred: typeof modelData === "object" && !!modelData.predeterminada
                readonly property string estado: typeof modelData === "object" ? (modelData.estado || (modelData.activa === false ? "Pausada" : "Lista")) : "Configurada"
                aj: p.aj; clave: "imp-" + nombre
                titulo: "· " + nombre + (pred ? " (predeterminada)" : "")
                detalle: estado
            }
        }
    }
}
