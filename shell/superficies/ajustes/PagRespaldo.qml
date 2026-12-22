// SPDX-License-Identifier: GPL-3.0-or-later
// Ajustes › Respaldo (08 §9): apagado de fábrica; qué, dónde y cuándo; cómo va la copia, su clave y recuperar. La copia no
// es de esta ventana: sigue al cerrarla. Cómo va lo escribe el motor en un archivo; aquí se mira, sin preguntar cada rato.
import Qt.labs.folderlistmodel
import QtQuick
import Quickshell
import Quickshell.Io
import qs.comun
import qs.controles

Pagina {
    id: p
    titulo: Idioma.t("Respaldo")
    explica: Idioma.t("Una copia cifrada de tus carpetas en otro disco o en Drive, con versiones: para recuperar un archivo como estaba ayer o hace un mes.")
    property var r: ({})                 // «aunori respaldo estado»
    property var va: ({})                // cómo va: { fase, parte, faltan, hechos, total, archivos }, o cómo terminó lo último
    property string claveVista: ""
    property string errorClave: ""
    property string errorAhora: ""
    property bool copiada: false
    readonly property bool enMarcha: !!va.fase
    readonly property var carpetas: r.carpetas || []
    readonly property bool puede: !!r.abierto && !!r.conectado
    function nombre(x) { return (r.nombres || {})[x] || x.split("/").pop() }
    function leer() { if (!estado.pedir(["respaldo", "estado"])) _relee = true }
    property bool _relee: false

    Pedido {
        id: estado
        onRespuesta: (ok, mensaje, datos) => {
            if (ok) p.r = datos
            if (p._relee) { p._relee = false; p.leer() }
        }
    }
    Component.onCompleted: leer()
    Connections {
        target: p.aj; ignoreUnknownSignals: true
        function onEstChanged() { p.leer() }              // al volver a la ventana, y tras cada cambio
        function onHecha(fila, ok) { if (fila === "respaldo" && ok && !p.r.activo) p._recien = true }
    }
    // recién encendido: la primera copia empieza a la vista, si se puede
    property bool _recien: false
    onRChanged: if (_recien && r.activo) { _recien = false; if (r.toca && !r.espera) p.copiar() }
    function copiar() { errorAhora = ""; ahora.pedir(["respaldo", "ahora"]) }
    Pedido { id: ahora; onRespuesta: (ok, mensaje) => { p.errorAhora = ok ? "" : mensaje } }
    Pedido { id: detener; onRespuesta: p.leer() }

    FileView {
        path: Quickshell.env("XDG_RUNTIME_DIR") + "/aunori/respaldo.json"
        watchChanges: true; printErrors: false
        onFileChanged: reload()
        onLoaded: {
            const antes = p.enMarcha
            try { p.va = JSON.parse(text()) } catch (e) { p.va = ({}) }
            if (antes && !p.enMarcha) p.leer()
        }
        onLoadFailed: p.va = ({})
    }
    // si se cayó a media copia nadie escribe el final: sin noticias, se pregunta
    Timer { interval: 15000; repeat: true; running: p.enMarcha; onTriggered: p.leer() }
    // un disco que se conecta o se va, mientras se mira la página
    FolderListModel { folder: "file:///run/media/" + Quickshell.env("USER"); showFiles: false; onCountChanged: p.leer() }

    // «mañana a las 10:32», «lunes 28 de diciembre»
    function luego(iso) {
        const d = new Date(iso), x = new Date()
        if (d.toDateString() === x.toDateString()) return Idioma.t("hoy a las {hora}", { hora: Tema.hora(d) })
        x.setDate(x.getDate() + 1)
        return d.toDateString() === x.toDateString() ? Idioma.t("mañana a las {hora}", { hora: Tema.hora(d) }) : Idioma.fechaLarga(d)
    }
    function falta(s) {
        if (s < 60) return Idioma.t("menos de un minuto")
        const m = Math.round(s / 60)
        return m < 60 ? Idioma.t("{n} min", { n: m }) : Idioma.t("{h} h {m} min", { h: Math.floor(m / 60), m: m % 60 })
    }
    readonly property string fase: {
        void Idioma.rev
        switch (va.fase || "") {
        case "contando": return Idioma.t("Contando archivos: {n}", { n: Idioma.num(va.archivos || 0, 0) })
        case "copiando": return Idioma.t("Copiando · {n} %", { n: Math.floor((va.parte || 0) * 100) })
        case "recuperando": return Idioma.t("Recuperando · {n} %", { n: Math.floor((va.parte || 0) * 100) })
        case "ordenando": return Idioma.t("La copia ya está. Ordenando las versiones…")
        case "comprobando": return Idioma.t("La copia ya está. Comprobando que se puede leer…")
        default: return Idioma.t("Empezando…")
        }
    }
    readonly property string siguiente: {
        void Idioma.rev
        if (!r.activo) return Idioma.t("Enciéndelo primero")
        if (r.cuando === "manual") return Idioma.t("Solo cuando tú lo pides")
        if (!r.toca) return r.siguiente ? Idioma.t("La siguiente empieza sola: {cuando}", { cuando: luego(r.siguiente) }) : ""
        switch (r.espera || "") {
        case "corriente": return Idioma.t("Ya toca: empieza sola al enchufar el equipo")
        case "disco": return Idioma.t("Ya toca: empieza sola al conectar el disco")
        case "llavero": return Idioma.t("Ya toca: empieza sola al abrirse el llavero")
        case "red": return Idioma.t("Ya toca: empieza sola cuando haya conexión")
        case "datos": return Idioma.t("Ya toca: espera una red que no sea de datos móviles")
        default: return Idioma.t("Ya toca: empieza sola en unos minutos")
        }
    }

    component Nota: Texto {
        x: 14; width: parent.width - 28; wrapMode: Text.WordWrap; estilo: "meta"; color: Tema.textoSecundario; bottomPadding: 10
    }

    Grupo {
        Fila {
            aj: p.aj; clave: "respaldo"; titulo: Idioma.t("Respaldo")
            disponible: p.r.restic !== false; preparar: "respaldo"; motivo: Idioma.t("falta restic")
            detalle: !p.r.activo ? (p.carpetas.length && p.r.destino ? Idioma.t("Apagado. Ya puedes encenderlo") : Idioma.t("Apagado. Elige qué copiar y dónde, y enciéndelo"))
                   : !p.r.ultimo_ok ? Idioma.t("Encendido, aún sin copias")
                   : Idioma.t("Última copia: {cuando}", { cuando: p.hace(p.r.ultimo_ok) })
                     + (p.r.archivos ? " · " + Idioma.n(p.r.archivos, "1 archivo", "{n} archivos") + " · " + p.tam(p.r.bytes) : "")
            Interruptor { encendido: !!p.r.activo; onCambiado: x => p.hacer(["respaldo", "activar", x ? "sí" : "no"], "respaldo") }
        }
        Nota { visible: !!p.r.danado; color: Tema.error; text: Idioma.t("La copia tiene partes dañadas: conviene empezar una nueva en otro disco.") }
        Column {
            visible: p.enMarcha
            x: 14; width: parent.width - 28; spacing: 8; bottomPadding: 12
            Item {
                width: parent.width; height: Math.max(tFase.implicitHeight, bDetener.height)
                Texto { id: tFase; width: parent.width - bDetener.width - 12; anchors.verticalCenter: parent.verticalCenter
                        wrapMode: Text.WordWrap; estilo: "control"; tabular: true; color: Tema.textoFuerte; text: p.fase }
                Boton { id: bDetener; mini: true; tipo: "secundario"; texto: Idioma.t("Detener"); enabled: !detener.ocupado
                        anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter
                        onPulsado: detener.pedir(["respaldo", "detener"]) }
            }
            BarraDatos { width: parent.width; barre: false; visible: p.va.total > 0 && !!p.va.parte; valor: Math.min(1, p.va.parte || 0) }
            Texto { visible: p.va.total > 0 && !!p.va.parte; width: parent.width; wrapMode: Text.WordWrap; estilo: "meta"; tabular: true; color: Tema.textoSecundario
                    text: Idioma.t("{hechos} de {total}", { hechos: p.tam(p.va.hechos), total: p.tam(p.va.total) })
                          + (p.va.faltan > 0 ? " · " + Idioma.t("faltan {tiempo}", { tiempo: p.falta(p.va.faltan) }) : "") }
            Texto { width: parent.width; wrapMode: Text.WordWrap; estilo: "meta"; color: Tema.textoTenue; text: Idioma.t("Puedes cerrar esta ventana: sigue hasta terminar.") }
        }
        Fila { aj: p.aj; clave: "r-ahora"; titulo: Idioma.t("Respaldar ahora"); detalle: p.enMarcha ? "" : p.siguiente
            Boton { mini: true; texto: Idioma.t("Respaldar"); enabled: !!p.r.activo && !p.enMarcha && !ahora.ocupado; onPulsado: p.copiar() } }
        Nota { visible: !p.enMarcha && text !== ""; color: Tema.error
               text: p.errorAhora || (p.r.activo && p.r.ultimo_error ? Idioma.t("La última vez no se pudo ({cuando}): {error}", { cuando: p.hace(p.r.ultimo_intento), error: p.r.ultimo_error }) : "") }
        Nota { visible: !p.enMarcha && !p.r.ultimo_error && (p.r.peros || []).length > 0; color: Tema.aviso
               text: Idioma.t("En la última copia, {peros}.", { peros: (p.r.peros || []).join("; ") }) + ((p.r.no_leidos || []).length ? "\n" + p.r.no_leidos.slice(0, 5).join("\n") : "") }
    }

    Grupo {
        Fila { aj: p.aj; clave: "r-que"; titulo: Idioma.t("Qué respaldar"); detalle: p.carpetas.length ? p.carpetas.map(p.nombre).join(", ") : Idioma.t("Elige una o más") }
        Flow {
            x: 14; width: parent.width - 28; spacing: 8; bottomPadding: 10
            Repeater {
                model: ScriptModel { values: (p.r.sugeridas || []).concat(["aunori"], p.carpetas).filter((x, i, l) => l.indexOf(x) === i) }
                Chip {
                    required property string modelData
                    readonly property bool elegida: p.carpetas.indexOf(modelData) >= 0
                    texto: p.nombre(modelData); icono: elegida ? "hecho" : "mas"; elegido: elegida
                    enabled: !(p.r.activo && elegida && p.carpetas.length <= 1)          // encendido, al menos una
                    opacity: enabled ? 1 : 0.6
                    onPulsado: p.hacer(["respaldo", "carpetas", (elegida ? p.carpetas.filter(x => x !== modelData) : p.carpetas.concat([modelData])).join(",")], "r-que")
                }
            }
            Boton { mini: true; tipo: "secundario"; icono: "carpeta"; texto: Idioma.t("Otra carpeta…"); enabled: !elige.ocupado; onPulsado: elige.abrir("carpeta") }
        }
        Nota { text: Idioma.t("No se copian las cachés, los temporales, node_modules ni lo que esté montado de la red.") }
    }

    Pedido {
        id: elige
        property string que: ""
        function abrir(x) { que = x; pedir(["respaldo", "elegir", x]) }
        onRespuesta: (ok, mensaje, datos) => {
            if (!ok) { const er = Object.assign({}, p.aj.errores); er[que === "carpeta" ? "r-que" : "r-donde"] = mensaje; p.aj.errores = er }
            else if (!datos.ruta) return
            else if (que === "destino") p.hacer(["respaldo", "destino", datos.ruta], "r-donde")
            else if (p.carpetas.indexOf(datos.ruta) < 0) p.hacer(["respaldo", "carpetas", p.carpetas.concat([datos.ruta]).join(",")], "r-que")
        }
    }
    Grupo {
        Fila { aj: p.aj; clave: "r-donde"; titulo: Idioma.t("Dónde")
               detalle: !p.r.destino ? Idioma.t("Un disco externo, una carpeta de la red o Drive")
                      : p.r.destino === "drive" ? Idioma.t("Google Drive (carpeta «Aunori-Respaldo»)")
                      : !p.r.conectado ? Idioma.t("{ruta} · no está conectado", { ruta: p.r.destino })
                      : Idioma.t("{ruta} · quedan {libre}", { ruta: p.r.destino, libre: p.tam(p.r.libre) }) }
        Flow {
            x: 14; width: parent.width - 28; spacing: 8; bottomPadding: 10
            Repeater {
                model: ScriptModel { values: (p.r.discos || []).concat(p.r.drive ? ["drive"] : [], p.r.destino ? [p.r.destino] : []).filter((x, i, l) => l.indexOf(x) === i) }
                Chip { required property string modelData
                       texto: modelData === "drive" ? "Google Drive" : modelData.split("/").pop(); icono: modelData === "drive" ? "nube" : "carpeta"
                       elegido: p.r.destino === modelData; enabled: !p.enMarcha
                       onPulsado: if (!elegido) p.hacer(["respaldo", "destino", modelData], "r-donde") }
            }
            Boton { mini: true; tipo: "secundario"; icono: "carpeta"; texto: Idioma.t("Elegir carpeta…"); enabled: !elige.ocupado && !p.enMarcha; onPulsado: elige.abrir("destino") }
        }
        Nota { visible: !!p.r.mismo_disco; color: Tema.aviso; text: Idioma.t("Está en el mismo disco que tus archivos: si falla, se pierden los dos. Mejor otro disco o Drive.") }
        Column {
            visible: !!p.r.pide_clave
            x: 14; width: parent.width - 28; spacing: 8; bottomPadding: 12
            Texto { width: parent.width; wrapMode: Text.WordWrap; estilo: "base"; color: Tema.textoFuerte
                    text: Idioma.t("Ahí ya hay un respaldo. Escribe su clave: verás sus versiones, y las copias nuevas se suman.") }
            Flow {
                width: parent.width; spacing: 8
                Campo { id: suClave; secreto: true; width: Math.min(320, parent.width); pista: Idioma.t("Clave del respaldo"); onAceptado: abre.click() }
                Boton { id: bAbre; mini: true; texto: abre.ocupado ? Idioma.t("Abriendo…") : Idioma.t("Abrir"); enabled: suClave.texto.trim() !== "" && !abre.ocupado; onPulsado: abre.click() }
            }
            Texto { visible: p.errorClave !== ""; width: parent.width; wrapMode: Text.WordWrap; estilo: "meta"; color: Tema.error; text: p.errorClave }
        }
        Pedido {
            id: abre
            function click() { p.errorClave = ""; if (suClave.texto.trim()) pedir(["respaldo", "usar-clave"], suClave.texto.trim()) }
            onRespuesta: (ok, mensaje) => { p.errorClave = ok ? "" : mensaje; if (ok) { suClave.texto = ""; Estado.aviso(mensaje) } p.leer() }
        }
    }

    Grupo {
        Fila { aj: p.aj; clave: "r-cuando"; titulo: Idioma.t("Cuándo"); detalle: Idioma.t("Sola, con el equipo enchufado, el disco conectado y sin estorbar")
            Segmentado { opciones: [Idioma.t("A mano"), Idioma.t("Diario"), Idioma.t("Semanal")]; actual: Math.max(0, ["manual", "diario", "semanal"].indexOf(p.r.cuando || "manual"))
                         onElegido: i => p.hacer(["respaldo", "cuando", ["manual", "diario", "semanal"][i]], "r-cuando") } }
        Fila { aj: p.aj; clave: "r-clave"; titulo: Idioma.t("Clave del respaldo"); disponible: !!p.r.abierto; motivo: Idioma.t("se crea al encenderlo")
               detalle: p.r.clave_guardada === false ? Idioma.t("Guárdala fuera de este equipo, en tu teléfono o en papel: si el equipo se pierde, sin ella las copias no se abren")
                                                     : Idioma.t("Sin ella no se recupera nada. Está en el llavero de este equipo")
            Boton { mini: true; tipo: p.r.clave_guardada === false ? "principal" : "secundario"; texto: p.claveVista ? Idioma.t("Ocultar") : Idioma.t("Ver la clave"); enabled: !verClave.ocupado
                    onPulsado: if (p.claveVista) p.claveVista = ""; else verClave.pedir(["respaldo", "clave"]) } }
        Pedido { id: verClave; onRespuesta: (ok, mensaje, datos) => { p.copiada = false; p.claveVista = datos.clave || ""; if (!ok) Estado.aviso(mensaje) } }
        Pedido { id: copiaClave; onRespuesta: (ok, mensaje) => { p.copiada = ok; if (!ok) Estado.aviso(mensaje) } }
        Pedido { id: guardada; onRespuesta: { p.claveVista = ""; p.leer() } }
        Column {
            visible: p.claveVista !== ""
            x: 14; width: parent.width - 28; spacing: 10; bottomPadding: 12
            Texto { width: parent.width; wrapMode: Text.WrapAnywhere; estilo: "titulo_panel"; font.family: Tema.letra.mono; color: Tema.textoFuerte; text: p.claveVista }
            Flow {
                width: parent.width; spacing: 8
                Boton { mini: true; tipo: "secundario"; icono: p.copiada ? "hecho" : "copiar"; texto: p.copiada ? Idioma.t("Copiada") : Idioma.t("Copiar"); onPulsado: copiaClave.pedir(["respaldo", "clave", "copiar"]) }
                Boton { mini: true; visible: p.r.clave_guardada === false; texto: Idioma.t("Ya la guardé"); onPulsado: guardada.pedir(["respaldo", "clave-guardada"]) }
            }
        }
    }

    GrupoRecuperar { pag: p }
}
