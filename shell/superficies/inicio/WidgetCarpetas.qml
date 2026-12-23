// SPDX-License-Identifier: GPL-3.0-or-later
// Carpetas de un elemento: sus subcarpetas (Apuntes, Tareas, Exámenes…) como accesos
// que abren Dolphin ahí, la carpeta entera y lo último que tocaste en ella. Se relee al llegar y cada vez que cambia el elemento.
import QtQuick
import Quickshell
import Quickshell.Io
import qs.comun
import qs.controles

Column {
    id: w
    property var elemento: null
    property int llegada: 0
    spacing: 10
    readonly property string ruta: elemento && elemento.carpeta ? elemento.carpeta.replace(/^~/, Quickshell.env("HOME")) : ""
    property var subs: []
    // apagar y prender en el mismo instante no lo relanza: se prende en el siguiente ciclo
    function leer() { lector.running = false; if (ruta) Qt.callLater(() => lector.running = true); else subs = [] }
    onRutaChanged: leer()
    onLlegadaChanged: leer()
    Component.onCompleted: leer()
    Process {
        id: lector
        command: ["sh", "-c", 'mkdir -p "$1" 2>/dev/null; find "$1" -mindepth 1 -maxdepth 1 -type d -not -name ".*" -printf "%f\\n" | sort', "_", w.ruta]
        stdout: StdioCollector { onStreamFinished: w.subs = text.split("\n").filter(x => x) }
    }
    function abrir(r) {
        const rol = Estado.atajos.find(a => a.id === "rol-archivos" && a.activo && a.app)
        const ent = rol ? Estado.entrada(rol.app) : null
        const bin = ent && ent.command && ent.command.length ? ent.command[0] : (rol ? rol.app : "")
        if (bin && /dolphin|nautilus|thunar|nemo|pcmanfm|caja/i.test(bin)) Abrir.app([bin, r])
        else Abrir.cosa(r)
    }

    Flow {
        width: w.width; spacing: 8
        Repeater {
            model: w.subs
            Chip { required property string modelData; texto: modelData; icono: "carpeta"; onPulsado: w.abrir(w.ruta + "/" + modelData) }
        }
    }
    Texto { visible: w.subs.length === 0; text: Idioma.t("Sin subcarpetas todavía."); estilo: "meta"; color: Tema.textoSecundario }
    // lo último que tocaste en ella, para seguir donde lo dejaste
    Texto { visible: (ultimos.lista || []).length > 0; text: Idioma.t("Lo último"); estilo: "meta"; font.weight: 600; color: Tema.textoSecundario }
    WidgetRecientes { id: ultimos; width: w.width; donde: w.ruta; cuantos: 3; callado: true; llegada: w.llegada }
    Boton { mini: true; tipo: "secundario"; texto: w.elemento ? Idioma.t("Abrir {nombre}", { nombre: w.elemento.nombre }) : Idioma.t("Abrir carpeta"); onPulsado: w.abrir(w.ruta) }
}
