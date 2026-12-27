// SPDX-License-Identifier: GPL-3.0-or-later
// Ajustes › Apps: la app que abre cada tipo de archivo y las que se abren al iniciar sesión.
import QtQuick
import Quickshell
import qs.comun
import qs.controles

Pagina {
    id: p
    titulo: Idioma.t("Apps")
    readonly property var tipos: [["navegador", Idioma.t("Navegador"), "text/html"], ["correo", Idioma.t("Correo"), "x-scheme-handler/mailto"],
        ["pdf", "PDF", "application/pdf"], ["imagenes", Idioma.t("Imágenes"), "image/png"], ["video", Idioma.t("Video"), "video/mp4"],
        ["musica", Idioma.t("Música"), "audio/mpeg"], ["archivos", Idioma.t("Carpetas"), "inode/directory"], ["texto", Idioma.t("Texto"), "text/plain"]]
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
        titulo: Idioma.t("Instalar y quitar")
        Fila { aj: p.aj; clave: "app-instalar"; titulo: Idioma.t("Instalar una app"); detalle: Idioma.t("Escribe su nombre en el buscador (Super): si no la tienes, sale «Instalar»")
            Boton { mini: true; texto: Idioma.t("Abrir el buscador"); onPulsado: Estado.abrirPanel("apps") } }
        Fila { aj: p.aj; clave: "app-quitar"; titulo: Idioma.t("Quitar una app"); detalle: Idioma.t("En el buscador, clic derecho sobre ella › «Quitar del equipo…». Tus archivos se quedan") }
        Fila { aj: p.aj; clave: "app-usos"; titulo: Idioma.t("Programas por uso"); detalle: Idioma.t("Los de estudiar, oficina, programar, jugar, y foto y video, de una vez")
            Boton { mini: true; tipo: "secundario"; texto: Idioma.t("Ver"); onPulsado: Estado.abrirAjustes("sistema", "usos") } }
    }
    Grupo {
        titulo: Idioma.t("Apps predeterminadas")
        Fila { aj: p.aj; clave: "pred"; titulo: Idioma.t("Apps predeterminadas"); detalle: Idioma.t("Con cuál se abre cada cosa") }
        Repeater {
            model: p.tipos
            Column {
                id: colPred
                required property var modelData
                width: parent.width
                readonly property var candidatas: (p.est.candidatas || {})[modelData[0]] || []   // del motor
                Fila { aj: p.aj; clave: "pred-" + modelData[0]; titulo: "· " + modelData[1]
                       detalle: p.predObj(modelData[0]).nombre || Idioma.t("Ninguna")
                       disponible: colPred.candidatas.length > 0; motivo: Idioma.t("no hay apps instaladas para esto")
                    Boton { mini: true; tipo: "secundario"; texto: p.abierta === modelData[0] ? Idioma.t("Cerrar") : Idioma.t("Cambiar")
                            onPulsado: p.abierta = p.abierta === modelData[0] ? "" : modelData[0] } }
                Flow {
                    visible: p.abierta === modelData[0]
                    x: 14; width: parent.width - 28; spacing: 6; bottomPadding: 10
                    Repeater { model: colPred.candidatas
                        Chip { required property var modelData; texto: modelData.nombre
                               elegido: p.esElegida(colPred.modelData[0], modelData)
                               onPulsado: { p.hacer(["apps", "predeterminada", colPred.modelData[0], modelData.id], "pred-" + colPred.modelData[0]); p.abierta = "" } } }
                }
            }
        }
    }
    Grupo {
        titulo: Idioma.t("Abrir al iniciar sesión")
        Fila { aj: p.aj; clave: "inicio"; titulo: Idioma.t("Abrir al iniciar sesión")
               detalle: (p.est.al_iniciar || []).length ? Idioma.t("Se abren solas cuando entras") : Idioma.t("Ninguna") }
        Repeater {
            model: p.est.al_iniciar || []
            Fila {
                required property var modelData
                readonly property var item: p.inicioItem(modelData)
                aj: p.aj; clave: "ini-" + item.id; titulo: "· " + item.nombre; detalle: modelData.detalle || ""
                Boton { mini: true; tipo: "secundario"; texto: Idioma.t("Quitar"); onPulsado: p.hacer(["apps", "inicio", item.id, "no"], "ini-" + item.id) }
            }
        }
        Column {
            x: 14; width: parent.width - 28; spacing: 6; bottomPadding: 10
            Campo { id: campoInicio; width: Math.min(300, parent.width); icono: "buscar"; pista: Idioma.t("Agregar una app…"); onTextoChanged: p.buscaInicio = texto }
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
