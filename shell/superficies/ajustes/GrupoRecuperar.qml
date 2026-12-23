// SPDX-License-Identifier: GPL-3.0-or-later
// Ajustes › Respaldo › Recuperar (08 §9): se elige una versión por su fecha, se recorre como cualquier carpeta y se recupera
// un archivo o una carpeta entera en «Recuperado», sin tocar lo que hay.
import QtQuick
import Quickshell
import qs.comun
import qs.controles

Grupo {
    id: g
    property var pag                      // PagRespaldo
    property bool abierto: false
    property var versiones: null          // null: leyendo
    property var version: null            // la elegida
    property string ruta: ""              // «»: las carpetas que se eligieron
    property string raiz: ""              // de cuál de ellas se salió, para el camino
    property var entradas: null
    property string aviso: ""
    property string filtro: ""
    property int visibles: 60             // de 60 en 60: una carpeta de miles no traba la ventana
    readonly property var filtradas: { const t = filtro.trim().toLowerCase(); return (entradas || []).filter(x => !t || x.nombre.toLowerCase().indexOf(t) >= 0) }
    readonly property bool variosEquipos: (versiones || []).some(v => v.equipo !== versiones[0].equipo)

    function abrir() {
        abierto = !abierto
        version = null; ruta = ""; entradas = null; versiones = null; aviso = ""
        if (abierto) lee.pedir(["respaldo", "versiones"])
    }
    function entrar(x) {                  // «»: la raíz de esa versión
        if (lee.ocupado) return
        if (ruta === "" && x) raiz = x
        ruta = x; entradas = null; aviso = ""; filtro = ""; busca.texto = ""; visibles = 60
        lee.pedir(["respaldo", "archivos", version.id].concat(x ? [x] : []))
    }
    function subir() {
        if (ruta === "") { version = null; entradas = null; aviso = "" }
        else entrar(ruta === raiz ? "" : ruta.split("/").slice(0, -1).join("/"))
    }
    Pedido {
        id: lee
        onRespuesta: (ok, mensaje, datos) => {
            g.aviso = ok ? "" : mensaje
            if (datos.versiones || (!ok && !g.version)) g.versiones = datos.versiones || []
            else g.entradas = datos.entradas || []
            if (g.abierto) g.pag.aj.asomar(g)
        }
    }
    Pedido { id: trae; onRespuesta: (ok, mensaje) => { g.aviso = ok ? "" : mensaje } }

    Fila { aj: g.pag.aj; clave: "r-recuperar"; titulo: Idioma.t("Recuperar…")
           disponible: g.pag.puede; motivo: g.pag.r.pide_clave ? Idioma.t("falta escribir la clave de ese respaldo, en «Dónde»") : !g.pag.r.destino || !g.pag.r.abierto ? Idioma.t("aún no hay copias") : Idioma.t("el disco no está conectado")
           detalle: Idioma.t("Elige una fecha y un archivo: llega a la carpeta «Recuperado», sin tocar lo que tienes")
        Boton { mini: true; tipo: "secundario"; texto: g.abierto ? Idioma.t("Cerrar") : Idioma.t("Ver copias…"); onPulsado: g.abrir() } }

    Column {
        visible: g.abierto && g.pag.puede
        x: 14; width: parent.width - 28; spacing: 8; bottomPadding: 12

        Texto { visible: g.aviso !== ""; width: parent.width; wrapMode: Text.WordWrap; estilo: "meta"; color: Tema.error; text: g.aviso }
        Texto { visible: lee.ocupado; width: parent.width; estilo: "meta"; color: Tema.textoSecundario; text: Idioma.t("Leyendo las copias…") }

        // 1 · las versiones
        Flow {
            visible: g.version === null; width: parent.width; spacing: 6
            Repeater {
                model: ScriptModel { values: g.versiones || [] }
                Chip { required property var modelData
                       texto: g.pag.hace(modelData.hora) + (g.variosEquipos ? " · " + modelData.equipo : ""); icono: "reloj"
                       onPulsado: { g.version = modelData; g.entrar("") } }
            }
        }
        Texto { visible: g.version === null && g.versiones !== null && g.versiones.length === 0 && g.aviso === ""
                width: parent.width; estilo: "meta"; color: Tema.textoSecundario; text: Idioma.t("No se encontraron copias todavía.") }

        // 2 · dónde estoy
        Item {
            visible: g.version !== null
            width: parent.width; height: bSubir.height
            Boton { id: bSubir; mini: true; tipo: "secundario"; icono: "atras"; texto: g.ruta === "" ? Idioma.t("Versiones") : Idioma.t("Atrás"); enabled: !lee.ocupado; onPulsado: g.subir() }
            Texto { anchors { left: bSubir.right; leftMargin: 10; right: parent.right; verticalCenter: parent.verticalCenter }
                    elide: Text.ElideMiddle; estilo: "control"; color: Tema.textoFuerte
                    text: (g.version ? g.pag.hace(g.version.hora) : "") + (g.ruta ? " › " + (g.raiz.split("/").pop() + g.ruta.slice(g.raiz.length)).split("/").join(" › ") : "") }
        }
        Campo { id: busca; visible: (g.entradas || []).length > 15; width: Math.min(320, parent.width); icono: "buscar"; pista: Idioma.t("Buscar en esta carpeta"); onTextoChanged: { g.filtro = texto; g.visibles = 60 } }

        // 3 · lo que hay
        Column {
            visible: g.version !== null
            width: parent.width
            Repeater {
                model: ScriptModel { values: g.filtradas.slice(0, g.visibles); objectProp: "ruta" }
                Rectangle {
                    id: ent
                    required property var modelData
                    readonly property bool esCarpeta: modelData.tipo === "dir"
                    width: parent.width; height: Math.max(38, tNombre.implicitHeight + 14); radius: 10
                    activeFocusOnTab: esCarpeta
                    color: Tema.alfa(Tema.tinte, encima.hovered ? 0.07 : 0)
                    Behavior on color { MovColor { clave: "hover" } }
                    AnilloFoco { radio: 10; mostrar: ent.activeFocus }
                    HoverHandler { id: encima; cursorShape: ent.esCarpeta ? Qt.PointingHandCursor : Qt.ArrowCursor }
                    TapHandler { enabled: ent.esCarpeta; onTapped: g.entrar(ent.modelData.ruta) }
                    Keys.onPressed: ev => { if (esCarpeta && [Qt.Key_Return, Qt.Key_Enter, Qt.Key_Space].indexOf(ev.key) >= 0) { g.entrar(modelData.ruta); ev.accepted = true } }
                    Icono { id: dib; x: 8; lado: 16; anchors.verticalCenter: parent.verticalCenter; nombre: ent.esCarpeta ? "carpeta" : "archivo" }
                    Texto { id: tNombre; anchors { left: dib.right; leftMargin: 8; right: tDatos.left; rightMargin: 10; verticalCenter: parent.verticalCenter }
                            wrapMode: Text.WrapAnywhere; maximumLineCount: 2; elide: Text.ElideRight; estilo: "control"; color: Tema.textoFuerte; text: ent.modelData.nombre }
                    Texto { id: tDatos; anchors { right: bTrae.left; rightMargin: 10; verticalCenter: parent.verticalCenter }
                            estilo: "meta"; tabular: true; color: Tema.textoSecundario; text: ent.esCarpeta || g.width < 520 ? "" : g.pag.tam(ent.modelData.bytes) + " · " + g.pag.hace(ent.modelData.hora) }
                    Boton { id: bTrae; mini: true; tipo: "secundario"; texto: Idioma.t("Recuperar"); enabled: !g.pag.enMarcha && !trae.ocupado
                            anchors { right: parent.right; rightMargin: 6; verticalCenter: parent.verticalCenter }
                            onPulsado: trae.pedir(["respaldo", "recuperar", g.version.id, ent.modelData.ruta]) }
                }
            }
        }
        Boton { visible: g.filtradas.length > g.visibles; mini: true; tipo: "secundario"; texto: Idioma.t("Mostrar más ({n})", { n: g.filtradas.length - g.visibles }); onPulsado: g.visibles += 200 }
        Texto { visible: g.version !== null && g.entradas !== null && g.filtradas.length === 0 && g.aviso === ""
                width: parent.width; estilo: "meta"; color: Tema.textoSecundario
                text: g.filtro ? Idioma.t("Nada coincide con «{texto}»", { texto: g.filtro }) : Idioma.t("Esta carpeta está vacía.") }
    }

    MarchaRespaldo { pag: g.pag; visible: g.pag.va.fase === "recuperando"; onVisibleChanged: if (visible) g.pag.aj.asomar(g) }
    // lo último que se recuperó: al final, para no mover la lista bajo el cursor
    Item {
        visible: !!g.pag.va.carpeta && !g.pag.enMarcha
        x: 14; width: parent.width - 28; height: visible ? Math.max(tHecho.implicitHeight, bCarpeta.height) + 12 : 0
        Texto { id: tHecho; width: parent.width - bCarpeta.width - 12; y: (parent.height - 12 - implicitHeight) / 2; wrapMode: Text.WordWrap; estilo: "control"; color: Tema.textoFuerte; text: g.pag.va.mensaje || "" }
        Boton { id: bCarpeta; anchors.right: parent.right; mini: true; tipo: "secundario"; texto: Idioma.t("Abrir carpeta"); onPulsado: Abrir.cosa(g.pag.va.carpeta) }
    }
}
