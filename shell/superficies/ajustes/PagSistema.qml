// SPDX-License-Identifier: GPL-3.0-or-later
// Ajustes › Sistema: este equipo, actualizar, respaldo, primer uso, acerca de Aunori y el registro de acciones
// (con Deshacer).
import QtQuick
import Quickshell
import Quickshell.Io
import qs.comun
import qs.controles

Pagina {
    id: p
    titulo: Idioma.t("Sistema")
    readonly property var s: p.est.sistema || ({})
    property var lineas: []
    Connections {
        target: p.aj; ignoreUnknownSignals: true
        function onHecha(fila, ok) { if (!reg.running) reg.running = true }
    }
    Process {
        id: reg; running: true
        property string _out: ""
        property string _err: ""
        property int _streams: 0
        property bool _salio: false
        function _fin() {
            if (!_salio || _streams < 2) return
            try { p.lineas = (JSON.parse(_out).datos.lineas || []).slice().reverse().slice(0, 15) } catch (e) {}
        }
        command: ["aunori", "accion", "listar", "--json"]
        stdout: StdioCollector { onStreamFinished: { reg._out = text; reg._streams++; reg._fin() } }
        stderr: StdioCollector { onStreamFinished: { reg._err = text; reg._streams++; reg._fin() } }
        onRunningChanged: if (running) { _streams = 0; _salio = false; _out = ""; _err = "" }
        onExited: { _salio = true; _fin() }
    }
    Grupo {
        Fila { aj: p.aj; clave: "equipo"; titulo: Idioma.t("Este equipo"); detalle: (p.s.equipo || "") + " · " + (p.s.nombre || "") }
        Fila { aj: p.aj; titulo: "· " + Idioma.t("Procesador"); detalle: p.s.cpu || "" }
        Fila { aj: p.aj; titulo: "· " + Idioma.t("Memoria"); detalle: p.s.memoria ? Math.round(p.s.memoria / 1073741824) + " GB" : "" }
        Fila { aj: p.aj; titulo: "· " + Idioma.t("Núcleo y Aunori"); detalle: "Linux " + (p.s.nucleo || "") + " · Aunori " + (p.s.aunori || "") }
    }
    Grupo {
        Fila { aj: p.aj; clave: "actualizar"; titulo: Idioma.t("Actualizar el sistema"); detalle: Idioma.t("Abre una terminal que pide tu contraseña y actualiza todo")
            Boton { mini: true; texto: Idioma.t("Actualizar…"); onPulsado: p.hacer(["sis", "actualizar"], "actualizar") } }
    }
    GrupoRespaldo { pag: p }
    Grupo {
        titulo: Idioma.t("Primer uso")
        Fila { aj: p.aj; clave: "bienvenida"; titulo: Idioma.t("Bienvenida"); detalle: Idioma.t("Vuelve a pasar por los siete pasos: idioma, nombre y ciudad, red, paisaje, entornos, cuentas y resumen")
            Boton { mini: true; tipo: "secundario"; texto: Idioma.t("Abrir"); onPulsado: { Estado.ajustesVentana = null; Estado.bienvenida = Estado.pantallaFoco } } }
        Fila { aj: p.aj; clave: "recorrido"; titulo: Idioma.t("Recorrido"); detalle: Idioma.t("Diez pasos por las partes de Aunori")
            Boton { mini: true; tipo: "secundario"; texto: Idioma.t("Ver"); onPulsado: { Estado.ajustesVentana = null; Estado.recorrer() } } }
        Fila { aj: p.aj; clave: "recorrido-al-entrar"; titulo: Idioma.t("Preguntar por el recorrido al entrar"); detalle: Idioma.t("Cada vez que entras, con «Más tarde» y «No volver a mostrar»")
            Interruptor { encendido: (Estado.ajustes.primer_uso || {}).recorrido !== false
                          onCambiado: x => p.hacer(["ajustes", "recorrido", x ? "sí" : "no"], "recorrido-al-entrar") } }
    }
    Grupo {
        titulo: Idioma.t("Acerca de Aunori")
        Fila { aj: p.aj; clave: "acerca"; titulo: "Aunori"; detalle: Idioma.t("Versión {version} · libre, con licencia GPL 3.0", { version: p.s.aunori || "" }) }
        Fila { aj: p.aj; clave: "codigo"; titulo: Idioma.t("Código y novedades"); detalle: "github.com/fb147/aunori"
            Boton { mini: true; tipo: "secundario"; texto: Idioma.t("Abrir"); onPulsado: Quickshell.execDetached(["xdg-open", Estado.urlRepo]) } }
        Fila { aj: p.aj; clave: "videos"; titulo: Idioma.t("Videos"); detalle: Idioma.t("Los primeros pasos, en YouTube")
            Boton { mini: true; tipo: "secundario"; texto: Idioma.t("Abrir"); onPulsado: Quickshell.execDetached(["xdg-open", Estado.urlVideos]) } }
        Fila { aj: p.aj; clave: "apoyar"; titulo: Idioma.t("Apoyar a Aunori"); detalle: Idioma.t("Si te sirve, un café en Ko-fi ayuda a seguir mejorándolo")
            Boton { mini: true; texto: Idioma.t("Apoyar en Ko-fi"); onPulsado: Quickshell.execDetached(["xdg-open", Estado.urlKofi]) } }
        Fila { aj: p.aj; clave: "apoyo-al-entrar"; titulo: Idioma.t("Recordar el apoyo"); detalle: Idioma.t("Una vez por encendido, a los 30 minutos, con «No volver a mostrar»")
            Interruptor { encendido: (Estado.ajustes.primer_uso || {}).apoyo !== false
                          onCambiado: x => p.hacer(["ajustes", "apoyo", x ? "sí" : "no"], "apoyo-al-entrar") } }
    }
    Grupo {
        titulo: Idioma.t("Registro")
        Fila { aj: p.aj; clave: "registro"; titulo: Idioma.t("Registro"); detalle: Idioma.t("Lo último que cambió, de quien sea (tú, un atajo o el sistema)") }
        Repeater {
            model: p.lineas
            Fila { required property var modelData; aj: p.aj; clave: "r-" + modelData.id
                   titulo: "· " + modelData.mensaje
                   detalle: modelData.ya_deshecha
                       ? Idioma.t("{hora} · {accion} · {origen} · ya deshecha", { hora: modelData.hora.slice(11, 16), accion: modelData.accion, origen: modelData.origen || "" })
                       : modelData.hora.slice(11, 16) + " · " + modelData.accion + " · " + (modelData.origen || "")
                Boton { mini: true; tipo: "secundario"; texto: Idioma.t("Deshacer")
                        visible: !!modelData.deshacible && modelData.ok && !modelData.ya_deshecha && !modelData.deshace
                        enabled: !(p.aj && p.aj.ocupadas["r-" + modelData.id])
                        onPulsado: p.hacer(["accion", "deshacer", modelData.id], "r-" + modelData.id) } }
        }
    }
}
