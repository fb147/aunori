// SPDX-License-Identifier: GPL-3.0-or-later
// Ajustes › Apps: la app que abre cada tipo de archivo y las que se abren al iniciar sesión.
import QtQuick
import Quickshell
import qs.comun
import qs.controles

Pagina {
    id: p
    titulo: "Apps"
    explica: "Para instalar o quitar apps, usa la tienda de tu distribución."
    readonly property var tipos: [["navegador", "Navegador", "text/html"], ["correo", "Correo", "x-scheme-handler/mailto"],
        ["pdf", "PDF", "application/pdf"], ["imagenes", "Imágenes", "image/png"], ["video", "Video", "video/mp4"],
        ["musica", "Música", "audio/mpeg"], ["archivos", "Carpetas", "inode/directory"], ["texto", "Texto", "text/plain"]]
    readonly property var todas: DesktopEntries.applications.values.filter(a => !a.noDisplay)
    function nombreDeId(id) {
        const s = (id || "").replace(/\.desktop$/, "")
        const d = s ? DesktopEntries.byId(s) : null
        return d ? d.name : (id || "")
    }
    function predObj(tipo) {
        const v = (p.est.predeterminadas || {})[tipo]
        if (!v) return { id: "", nombre: "" }
        if (typeof v === "string") return { id: v, nombre: p.nombreDeId(v) }
        return { id: v.id || "", nombre: v.nombre || p.nombreDeId(v.id) }
    }
    function inicioItem(x) {
        if (typeof x === "string") return { id: x, nombre: p.nombreDeId(x) }
        return { id: (x && x.id) || "", nombre: (x && x.nombre) || p.nombreDeId(x && x.id) }
    }
    function esElegida(tipo, cand) {
        const pr = predObj(tipo)
        return (!!pr.id && pr.id === cand.id) || (!!pr.nombre && !!cand.nombre && pr.nombre === cand.nombre)
    }
    readonly property var idsInicio: (p.est.al_iniciar || []).map(x => p.inicioItem(x).id)
    property string abierta: ""
    property string buscaInicio: ""

    Connections {
        target: p.aj; ignoreUnknownSignals: true
        function onHecha(clave, ok) { if (clave === "inicio" && ok) campoInicio.texto = "" }
    }

    Grupo {
        titulo: "Apps predeterminadas"
        Fila { aj: p.aj; clave: "pred"; titulo: "Apps predeterminadas"; detalle: "Con cuál se abre cada cosa" }
        Repeater {
            model: p.tipos
            Column {
                required property var modelData
                width: parent.width
                readonly property var candidatas: (p.est.candidatas || {})[modelData[0]] || []   // del motor
                Fila { aj: p.aj; clave: "pred-" + modelData[0]; titulo: "· " + modelData[1]
                       detalle: p.predObj(modelData[0]).nombre || "Ninguna"
                       disponible: parent.candidatas.length > 0; motivo: "no hay apps instaladas para esto"
                    Boton { mini: true; tipo: "secundario"; texto: p.abierta === modelData[0] ? "Cerrar" : "Cambiar"
                            onPulsado: p.abierta = p.abierta === modelData[0] ? "" : modelData[0] } }
                Flow {
                    visible: p.abierta === modelData[0]
                    x: 14; width: parent.width - 28; spacing: 6; bottomPadding: 10
                    Repeater { model: parent.parent.candidatas
                        Chip { required property var modelData; texto: modelData.nombre
                               elegido: p.esElegida(parent.parent.modelData[0], modelData)
                               onPulsado: { p.hacer(["apps", "predeterminada", parent.parent.modelData[0], modelData.id], "pred-" + parent.parent.modelData[0]); p.abierta = "" } } }
                }
            }
        }
    }
    Grupo {
        titulo: "Abrir al iniciar sesión"
        Fila { aj: p.aj; clave: "inicio"; titulo: "Abrir al iniciar sesión"
               detalle: (p.est.al_iniciar || []).length ? (p.est.al_iniciar || []).map(x => p.inicioItem(x).nombre).join(", ") : "Ninguna" }
        Repeater {
            model: p.est.al_iniciar || []
            Fila {
                required property var modelData
                readonly property var item: p.inicioItem(modelData)
                aj: p.aj; clave: "ini-" + item.id; titulo: "· " + item.nombre
                Boton { mini: true; tipo: "secundario"; texto: "Quitar"; onPulsado: p.hacer(["apps", "inicio", item.id, "no"], "ini-" + item.id) }
            }
        }
        Column {
            x: 14; width: parent.width - 28; spacing: 6; bottomPadding: 10
            Campo { id: campoInicio; width: Math.min(300, parent.width); icono: "buscar"; pista: "Agregar una app…"; onTextoChanged: p.buscaInicio = texto }
            Flow { width: parent.width; spacing: 6
                Repeater {
                    model: p.buscaInicio ? p.todas.filter(a => {
                        const aid = a.id.endsWith(".desktop") ? a.id : a.id + ".desktop"
                        return p.idsInicio.indexOf(aid) < 0 && p.idsInicio.indexOf(a.id) < 0
                            && a.name.toLowerCase().indexOf(p.buscaInicio.toLowerCase()) >= 0
                    }).slice(0, 8) : []
                    Chip { required property var modelData; texto: modelData.name; icono: "mas"
                           onPulsado: p.hacer(["apps", "inicio", modelData.id, "sí"], "inicio") }
                }
            }
        }
    }
}
