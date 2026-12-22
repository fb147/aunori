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
    function leer() { lector.running = false; recientes.running = false; if (ruta) Qt.callLater(() => lector.running = true); else { subs = []; ultimos = [] } }
    onRutaChanged: leer()
    onLlegadaChanged: leer()
    Component.onCompleted: leer()
    Process {
        id: lector
        command: ["sh", "-c", 'mkdir -p "$1" 2>/dev/null; find "$1" -mindepth 1 -maxdepth 1 -type d -not -name ".*" -printf "%f\\n" | sort', "_", w.ruta]
        stdout: StdioCollector { onStreamFinished: { w.subs = text.split("\n").filter(x => x); recientes.running = true } }
    }
    // lo último que tocaste en su carpeta, para seguir donde lo dejaste: tres archivos,
    // sin ocultos ni su «CONTEXTO <nombre>.md», con la fecha de su último cambio
    property var ultimos: []
    Process {
        id: recientes
        command: ["sh", "-c", 'find "$1" -type f -not -name "CONTEXTO*.md" -not -path "*/.*" -printf "%T@\t%P\n" 2>/dev/null | sort -rn | head -3', "_", w.ruta]
        stdout: StdioCollector { onStreamFinished: w.ultimos = text.split("\n").filter(x => x).map(x => { const c = x.split("\t"); return { cuando: +c[0], ruta: c[1] } }) }
    }
    function hace(seg) {
        const m = Math.max(0, Math.round((Date.now() / 1000 - seg) / 60))
        if (m < 60) return Idioma.n(Math.max(1, m), "hace 1 min", "hace {n} min")
        if (m < 1440) return Idioma.n(Math.round(m / 60), "hace 1 h", "hace {n} h")
        if (m < 2880) return Idioma.t("ayer")
        return Idioma.n(Math.round(m / 1440), "hace 1 día", "hace {n} días")
    }
    function abrir(r) {
        const rol = Estado.atajos.find(a => a.id === "rol-archivos" && a.activo && a.app)
        const ent = rol ? Estado.entrada(rol.app) : null
        const bin = ent && ent.command && ent.command.length ? ent.command[0] : (rol ? rol.app : "")
        if (bin && /dolphin|nautilus|thunar|nemo|pcmanfm|caja/i.test(bin)) Quickshell.execDetached([bin, r])
        else Quickshell.execDetached(["xdg-open", r])
    }

    Flow {
        width: w.width; spacing: 8
        Repeater {
            model: w.subs
            Chip { required property string modelData; texto: modelData; icono: "carpeta"; onPulsado: w.abrir(w.ruta + "/" + modelData) }
        }
    }
    Texto { visible: w.subs.length === 0; text: Idioma.t("Sin subcarpetas todavía."); estilo: "meta"; color: Tema.textoSecundario }
    Texto { visible: w.ultimos.length > 0; text: Idioma.t("Lo último"); estilo: "meta"; font.weight: 600; color: Tema.textoSecundario }
    Repeater {
        model: w.ultimos
        Rectangle {
            id: fa
            required property var modelData
            readonly property string nombre: modelData.ruta.split("/").pop()
            width: w.width; height: 40; radius: 12
            color: Tema.alfa(Tema.tinte, za.containsMouse ? 0.12 : 0.05)
            Behavior on color { MovColor { clave: "hover" } }
            Icono { x: 12; anchors.verticalCenter: parent.verticalCenter; nombre: "archivo"; lado: 18 }
            Column {
                anchors { left: parent.left; leftMargin: 40; right: parent.right; rightMargin: 12; verticalCenter: parent.verticalCenter }
                Texto { width: parent.width; elide: Text.ElideMiddle; text: fa.nombre; estilo: "control"; color: Tema.textoFuerte }
                Texto { width: parent.width; elide: Text.ElideRight; estilo: "meta"; color: Tema.textoSecundario
                        text: (fa.modelData.ruta.indexOf("/") > 0 ? fa.modelData.ruta.split("/").slice(0, -1).join(" › ") + " · " : "") + w.hace(fa.modelData.cuando) }
            }
            MouseArea { id: za; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                        onClicked: Quickshell.execDetached(["xdg-open", w.ruta + "/" + fa.modelData.ruta]) }
        }
    }
    Boton { mini: true; tipo: "secundario"; texto: w.elemento ? Idioma.t("Abrir {nombre}", { nombre: w.elemento.nombre }) : Idioma.t("Abrir carpeta"); onPulsado: w.abrir(w.ruta) }
}
