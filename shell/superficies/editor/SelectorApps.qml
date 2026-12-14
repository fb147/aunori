// SPDX-License-Identifier: GPL-3.0-or-later
// «Fijar app» (09 §3.1): búsqueda con foco y las apps instaladas que no están en el muelle. Un clic
// la fija y el selector sigue abierto. Sin búsqueda, las que encajan con el entorno, con su ícono.
import QtQuick
import Quickshell
import qs.comun
import qs.controles

Column {
    id: s
    property var excluir: []
    property int numero: 1
    property string plantilla: ""          // sin búsqueda, primero las que encajan con el entorno
    property string nombreEntorno: ""
    signal elegida(string id)
    spacing: 8
    width: 520
    readonly property var afines: ({ juegos: ["Game"], escuela: ["Education", "Science", "Office"], trabajo: ["Office", "Development", "ProjectManagement"],
                                     medios: ["AudioVideo", "Audio", "Video", "Graphics", "Photography"], personal: ["Office", "Network", "Graphics", "Utility"] })[plantilla] || []
    function afin(a) {
        const c = a.categories || [], n = a.name.toLowerCase()
        if (/\beac-setup\b|\breboot\b|systemctl\s+(reboot|poweroff)/.test(a.execString || "")) return false
        if (plantilla === "juegos" && Estado.elementosDe(s.numero).some(t => n.startsWith(t.nombre.toLowerCase()))) return false
        return s.afines.some(k => c.indexOf(k) >= 0)
    }
    readonly property string q: campo.texto.toLowerCase().trim()
    readonly property var juegos: Estado.juegos.map(j => j.nombre.toLowerCase())
    readonly property var _excluirLow: s.excluir.map(x => String(x || "").toLowerCase().replace(/\.desktop$/, ""))
    function _excluida(a) {
        const id = (a.id || "").toLowerCase().replace(/\.desktop$/, "")
        const cmd = a.command && a.command.length ? a.command[0].split("/").pop().toLowerCase() : ""
        return _excluirLow.indexOf(id) >= 0 || (cmd !== "" && _excluirLow.indexOf(cmd) >= 0)
    }
    readonly property var todas: DesktopEntries.applications.values.filter(a => !a.noDisplay && !s._excluida(a)
        && (a.execString || "").indexOf("rungameid") < 0 && s.juegos.indexOf(a.name.toLowerCase()) < 0)
    // con búsqueda: por nombre, descripción y palabras clave («pdf» encuentra el lector), las del nombre primero
    readonly property var lista: {
        if (!q) return todas.filter(a => s.afin(a)).sort((a, b) => a.name.localeCompare(b.name)).slice(0, 10)
        const nom = todas.filter(a => a.name.toLowerCase().indexOf(q) >= 0)
        const otras = todas.filter(a => nom.indexOf(a) < 0 && ((a.genericName || "") + " " + (a.comment || "") + " " + (a.keywords || []).join(" ")).toLowerCase().indexOf(q) >= 0)
        return nom.sort((a, b) => a.name.localeCompare(b.name)).concat(otras).slice(0, 10)
    }
    Campo { id: campo; width: parent.width; icono: "buscar"; pista: Idioma.t("Busca una app por nombre o uso · Intro fija la primera")
            onAceptado: if (s.lista.length) { s.elegida(s.lista[0].id); campo.texto = "" } }
    Texto { visible: !s.q && s.lista.length > 0; text: s.nombreEntorno ? Idioma.t("Para {entorno}", { entorno: s.nombreEntorno }) : Idioma.t("Para este entorno"); estilo: "meta"; color: Tema.textoSecundario }
    Flow {
        width: parent.width; spacing: 6
        Repeater {
            model: s.lista
            Chip { required property var modelData; texto: modelData.name; imagen: Quickshell.iconPath(modelData.icon, "application-x-executable")
                   onPulsado: s.elegida(modelData.id) }
        }
    }
    Texto { visible: s.q !== "" && s.lista.length === 0; text: Idioma.t("Ninguna app instalada se llama así ni sirve para eso."); estilo: "meta"; color: Tema.textoSecundario }
    Texto { visible: !s.q && s.lista.length === 0; text: Idioma.t("Escribe arriba para buscar entre todas tus apps."); estilo: "meta"; color: Tema.textoSecundario }
}
