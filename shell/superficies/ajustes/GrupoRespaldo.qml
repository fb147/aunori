// SPDX-License-Identifier: GPL-3.0-or-later
// Ajustes › Sistema › Respaldo (08 §9): apagado de fábrica; qué, dónde y cuándo; «Respaldar ahora»;
// la clave (sin ella no se recupera nada) y «Recuperar…» con un explorador por fecha.
import QtQuick
import Quickshell.Io
import qs.comun
import qs.controles

Column {
    id: g
    property var pag                      // la Pagina (aj, hacer)
    width: parent.width; spacing: 16
    property var r: ({})
    property string aviso: ""
    property bool avisoMalo: false
    property string avisoSeccion: "ahora"
    property bool trabajando: false
    property var versiones: []
    property string version: ""
    property string ruta: ""
    property var entradas: []
    property bool explorando: false
    property string claveVista: ""
    readonly property var carpetas: r.carpetas || []
    function nombre(x) { return x === "aunori" ? Idioma.t("Datos de Aunori") : x.split("/").pop() }
    function alternar(x) {
        const l = carpetas.slice(); const i = l.indexOf(x)
        if (i >= 0) {
            if (g.r.activo && l.length <= 1) return
            l.splice(i, 1)
        } else {
            l.push(x)
        }
        g.pag.hacer(["respaldo", "carpetas", l.join(",")], "r-que")
    }

    Connections {
        target: g.pag ? g.pag.aj : null
        ignoreUnknownSignals: true
        function onHecha(clave, ok) {
            if (!leer.running) leer.running = true
            if (clave === "r-donde" && ok) otra.texto = ""
        }
    }

    Process { id: leer; command: ["aunori", "respaldo", "estado", "--json"]
              stdout: StdioCollector { onStreamFinished: { try { g.r = JSON.parse(text).datos || {} } catch (e) {} } } }
    Timer { interval: 3000; repeat: true; running: g.visible; triggeredOnStart: true; onTriggered: if (!leer.running) leer.running = true }
    Process {
        id: largo
        property string seccion: "ahora"
        property string _out: ""
        property string _err: ""
        property int _streams: 0
        property bool _salio: false
        property int _code: 0
        function _fin() {
            if (!_salio || _streams < 2) return
            g.trabajando = false
            g.avisoSeccion = seccion
            let x = null
            try { x = JSON.parse(_out) } catch (e) {}
            if (x) {
                g.aviso = x.mensaje || ""
                g.avisoMalo = !x.ok
                if (x.datos && x.datos.versiones) g.versiones = x.datos.versiones
                if (x.datos && x.datos.entradas) g.entradas = x.datos.entradas
                if (x.datos && x.datos.clave !== undefined) g.claveVista = x.datos.clave
            } else {
                g.avisoMalo = true
                g.aviso = (_err || _out).trim().split("\n").pop() || Idioma.t("No se pudo completar la operación.")
            }
            if (!leer.running) leer.running = true
            if (g.pendiente) { const s = g.pendiente; g.pendiente = null; g.correr(s.args, s.sec) }
        }
        stdout: StdioCollector { onStreamFinished: { largo._out = text; largo._streams++; largo._fin() } }
        stderr: StdioCollector { onStreamFinished: { largo._err = text; largo._streams++; largo._fin() } }
        onRunningChanged: if (running) { _streams = 0; _salio = false; _out = ""; _err = "" }
        onExited: code => { _code = code; _salio = true; _fin() }
    }
    // una orden a la vez: mientras trabaja, lo demás espera
    property var pendiente: null
    function correr(args, sec) {
        const s = sec || (args[1] === "clave" ? "clave" : (["versiones", "archivos", "recuperar"].indexOf(args[1]) >= 0 ? "recuperar" : "ahora"))
        if (largo.running) { pendiente = { args: args, sec: s }; return }
        aviso = ""; avisoMalo = false; avisoSeccion = s
        trabajando = true; largo.seccion = s
        largo.command = ["aunori"].concat(args).concat(["--json", "--origen", "shell"])
        largo.running = true
    }

    Grupo {
        titulo: Idioma.t("Respaldo")
        Fila {
            aj: g.pag.aj; clave: "respaldo"; titulo: Idioma.t("Respaldo")
            disponible: !!g.r.restic; motivo: Idioma.t("falta restic (sudo pacman -S restic)")
            detalle: g.r.activo
                ? (g.r.ultimo_ok
                    ? (g.r.ultimo_error
                        ? Idioma.t("Copia cifrada y con versiones · último: {fecha} · {error}", { fecha: g.r.ultimo_ok.substr(0, 16).replace("T", " "), error: g.r.ultimo_error })
                        : Idioma.t("Copia cifrada y con versiones · último: {fecha}", { fecha: g.r.ultimo_ok.substr(0, 16).replace("T", " ") }))
                    : (g.r.ultimo_error
                        ? Idioma.t("Copia cifrada y con versiones · aún sin copias · {error}", { error: g.r.ultimo_error })
                        : Idioma.t("Copia cifrada y con versiones · aún sin copias")))
                : Idioma.t("Apagado. Una copia cifrada de tus carpetas en otro disco o en Drive, para recuperar un archivo como estaba ayer o hace un mes.")
            Interruptor { encendido: !!g.r.activo; onCambiado: x => g.pag.hacer(["respaldo", "activar", x ? "sí" : "no"], "respaldo") }
        }
        Fila { aj: g.pag.aj; clave: "r-que"; titulo: Idioma.t("Qué respaldar")
               detalle: g.carpetas.length ? g.carpetas.map(g.nombre).join(", ") : Idioma.t("Elige una o más") }
        Flow {
            x: 14; width: parent.width - 28; spacing: 8; bottomPadding: 10
            Repeater {
                model: (g.r.sugeridas || []).concat((Estado.elementos || []).filter(e => !!e.carpeta).map(e => e.carpeta)).concat(["aunori"])
                       .filter((x, i, l) => l.indexOf(x) === i)
                Chip {
                    required property string modelData
                    readonly property bool elegida: g.carpetas.indexOf(modelData) >= 0
                    texto: g.nombre(modelData); icono: elegida ? "hecho" : "mas"; elegido: elegida
                    enabled: !(g.r.activo && elegida && g.carpetas.length <= 1)
                    opacity: enabled ? 1 : 0.6
                    onPulsado: g.alternar(modelData)
                }
            }
        }
        Fila { aj: g.pag.aj; clave: "r-donde"; titulo: Idioma.t("Dónde")
               detalle: g.r.destino === "drive" ? Idioma.t("Google Drive (carpeta «Aunori-Respaldo»)") : (g.r.destino || Idioma.t("Un disco externo, una carpeta de la red o Drive")) }
        Flow {
            x: 14; width: parent.width - 28; spacing: 8; bottomPadding: 10
            Repeater { model: g.r.discos || []
                Chip { required property string modelData; texto: modelData.split("/").pop(); icono: "carpeta"
                       elegido: g.r.destino === modelData
                       onPulsado: g.pag.hacer(["respaldo", "destino", modelData], "r-donde") } }
            Chip { visible: !!g.r.drive; texto: "Google Drive"; icono: "wifi"; elegido: g.r.destino === "drive"
                   onPulsado: g.pag.hacer(["respaldo", "destino", "drive"], "r-donde") }
            Campo { id: otra; width: Math.min(260, parent.width); pista: Idioma.t("Otra carpeta (ruta completa)")
                    onAceptado: if (otra.texto.trim()) g.pag.hacer(["respaldo", "destino", otra.texto.trim()], "r-donde") }
            Boton { mini: true; tipo: "secundario"; texto: Idioma.t("Usar"); enabled: otra.texto.trim() !== ""
                    onPulsado: g.pag.hacer(["respaldo", "destino", otra.texto.trim()], "r-donde") }
        }
        Fila { aj: g.pag.aj; clave: "r-cuando"; titulo: Idioma.t("Cuándo"); detalle: Idioma.t("Solo enchufado y con prioridad baja, para no estorbar")
            Segmentado { opciones: [Idioma.t("A mano"), Idioma.t("Diario"), Idioma.t("Semanal")]; actual: Math.max(0, ["manual", "diario", "semanal"].indexOf(g.r.cuando || "manual"))
                         onElegido: i => g.pag.hacer(["respaldo", "cuando", ["manual", "diario", "semanal"][i]], "r-cuando") } }
        Fila { aj: g.pag.aj; clave: "r-ahora"; titulo: Idioma.t("Respaldar ahora"); disponible: !!g.r.activo; motivo: Idioma.t("activa el respaldo primero")
               detalle: g.trabajando && g.avisoSeccion === "ahora" ? Idioma.t("Trabajando…") : (g.avisoSeccion === "ahora" && !g.avisoMalo ? g.aviso : "")
            Boton { mini: true; texto: Idioma.t("Respaldar"); enabled: !g.trabajando; onPulsado: g.correr(["respaldo", "ahora"], "ahora") } }
        Texto { visible: g.avisoSeccion === "ahora" && g.avisoMalo && g.aviso !== ""
                x: 14; width: parent.width - 28; wrapMode: Text.WordWrap; estilo: "meta"; color: Tema.error; text: g.aviso; bottomPadding: 6 }
        Fila { aj: g.pag.aj; clave: "r-clave"; titulo: Idioma.t("Clave del respaldo"); disponible: !!g.r.activo; motivo: Idioma.t("se crea al activar")
               detalle: g.claveVista ? Idioma.t("{clave}  ·  anótala: sin ella no se recupera nada", { clave: g.claveVista }) : Idioma.t("Está en el llavero. Anótala en un lugar seguro: sin ella no se recupera nada.")
            Boton { mini: true; tipo: "secundario"; texto: g.claveVista ? Idioma.t("Ocultar") : Idioma.t("Ver la clave")
                    enabled: !g.trabajando
                    onPulsado: { if (g.claveVista) g.claveVista = ""; else g.correr(["respaldo", "clave"], "clave") } } }
        Texto { visible: g.avisoSeccion === "clave" && g.avisoMalo && g.aviso !== ""
                x: 14; width: parent.width - 28; wrapMode: Text.WordWrap; estilo: "meta"; color: Tema.error; text: g.aviso; bottomPadding: 6 }
        Fila { aj: g.pag.aj; clave: "r-recuperar"; titulo: Idioma.t("Recuperar…"); disponible: !!g.r.activo && !!g.r.ultimo_ok; motivo: Idioma.t("aún no hay copias")
               detalle: Idioma.t("Elige una fecha y un archivo; se recupera en la carpeta Recuperado, sin tocar lo que tienes")
            Boton { mini: true; tipo: "secundario"; texto: g.explorando ? Idioma.t("Cerrar") : Idioma.t("Recuperar…")
                    onPulsado: { g.explorando = !g.explorando; if (g.explorando) { g.version = ""; g.ruta = ""; g.entradas = []; g.correr(["respaldo", "versiones"], "recuperar") } } } }
        Column {
            visible: g.explorando
            x: 14; width: parent.width - 28; spacing: 4; bottomPadding: 10
            Texto { visible: g.avisoSeccion === "recuperar" && g.aviso !== ""
                    width: parent.width; wrapMode: Text.WordWrap; estilo: "meta"
                    color: g.avisoMalo ? Tema.error : Tema.textoSecundario; text: g.aviso }
            Texto { visible: g.trabajando && g.avisoSeccion === "recuperar"
                    width: parent.width; estilo: "meta"; color: Tema.textoSecundario; text: Idioma.t("Leyendo copias…") }
            Flow { width: parent.width; spacing: 6; visible: g.version === ""
                Repeater { model: g.versiones.slice(0, 20)
                    Chip { required property var modelData; texto: modelData.hora; icono: "calendario"
                           onPulsado: { g.version = modelData.id; g.ruta = ""; g.correr(["respaldo", "archivos", modelData.id], "recuperar") } } } }
            Texto { visible: !g.trabajando && g.version === "" && g.versiones.length === 0 && !g.avisoMalo
                    width: parent.width; estilo: "meta"; color: Tema.textoSecundario; text: Idioma.t("No se encontraron copias todavía.") }
            Row { visible: g.version !== ""; spacing: 8
                Boton { mini: true; tipo: "secundario"; texto: Idioma.t("‹ Versiones")
                        onPulsado: { g.version = ""; g.ruta = ""; g.entradas = []; g.aviso = "" } }
                Boton { mini: true; tipo: "secundario"; texto: Idioma.t("‹ Arriba"); visible: g.ruta !== ""
                        onPulsado: { const p = g.ruta.split("/").slice(0, -1).join("/"); g.ruta = p.length > 1 ? p : ""; g.correr(["respaldo", "archivos", g.version].concat(g.ruta ? [g.ruta] : []), "recuperar") } }
                Texto { text: g.ruta || Idioma.t("Versión {id}", { id: g.version }); estilo: "meta"; color: Tema.textoSecundario; anchors.verticalCenter: parent.verticalCenter
                        width: Math.max(60, parent.width - 170); elide: Text.ElideMiddle } }
            Texto { visible: !g.trabajando && g.version !== "" && g.entradas.length === 0 && !g.avisoMalo
                    width: parent.width; estilo: "meta"; color: Tema.textoSecundario; text: Idioma.t("Esta carpeta está vacía.") }
            Repeater {
                model: g.version ? g.entradas : []
                Rectangle {
                    id: entFila
                    required property var modelData
                    readonly property bool esDir: modelData.tipo === "dir"
                    width: parent.width; height: 34; radius: 10
                    activeFocusOnTab: esDir
                    color: ze.containsMouse ? Tema.alfa(Tema.textoFuerte, 0.06) : "transparent"
                    AnilloFoco { radio: 10; mostrar: entFila.activeFocus }
                    function abrirDir() { if (esDir) { g.ruta = modelData.ruta; g.correr(["respaldo", "archivos", g.version, modelData.ruta], "recuperar") } }
                    Keys.onReturnPressed: abrirDir()
                    Keys.onEnterPressed: abrirDir()
                    Keys.onSpacePressed: abrirDir()
                    Row { x: 8; width: parent.width - btnRec.width - 24; spacing: 8; anchors.verticalCenter: parent.verticalCenter
                        Icono { nombre: entFila.esDir ? "carpeta" : "hoja"; lado: 16; anchors.verticalCenter: parent.verticalCenter }
                        Texto { width: parent.width - 24; elide: Text.ElideRight; text: entFila.modelData.nombre; estilo: "control"; color: Tema.textoFuerte; anchors.verticalCenter: parent.verticalCenter } }
                    MouseArea { id: ze; anchors.fill: parent; hoverEnabled: true; cursorShape: entFila.esDir ? Qt.PointingHandCursor : Qt.ArrowCursor
                                onClicked: entFila.abrirDir() }
                    Boton { id: btnRec; mini: true; texto: Idioma.t("Recuperar"); anchors.right: parent.right; anchors.rightMargin: 6; anchors.verticalCenter: parent.verticalCenter
                            onPulsado: g.correr(["respaldo", "recuperar", g.version, entFila.modelData.ruta], "recuperar") }
                }
            }
        }
    }
}
