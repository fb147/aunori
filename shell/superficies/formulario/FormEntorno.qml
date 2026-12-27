// SPDX-License-Identifier: GPL-3.0-or-later
// Entorno nuevo o editar uno (06 §6.3): plantilla (solo al crear), nombre, ícono y color. Al crear
// se entra en él con fundido; trae la forma de su plantilla y ningún contenido.
import QtQuick
import qs.comun
import qs.controles

Column {
    id: f
    property var pedido                     // { tipo: "entorno" } o { tipo: "editar-entorno", id }
    signal listo()
    spacing: 14

    readonly property var actual: pedido.tipo === "editar-entorno" ? Estado.entornos.find(x => x.id === pedido.id) : null
    readonly property var plantillas: Object.keys(Estado.modelos.plantillas || {})
    property string plantilla: actual ? actual.plantilla : ((pedido.valores || {}).plantilla || "escuela")
    readonly property var modelo: Estado.modelo(plantilla)
    readonly property var palabras: (actual || {}).palabras || ({ varios: "", uno: "" })      // cómo les dice a sus elementos (06 §2); vacío, como su plantilla
    readonly property bool conPalabras: plantilla !== "juegos"                                // ahí son tiendas
    readonly property bool otras: conPalabras && (varios.texto.trim() !== palabras.varios || uno.texto.trim() !== palabras.uno)
    function ordenPalabras(id) { return ["entorno", "editar", id, "elementos", varios.texto.trim() || "normal"].concat(varios.texto.trim() && uno.texto.trim() ? [uno.texto.trim()] : []) }
    property string icono: actual ? actual.icono : ((pedido.valores || {}).icono || modelo.icono)
    property string color: actual ? actual.color : ((pedido.valores || {}).color || modelo.color)
    property bool tocado: !!(pedido.valores && (pedido.valores.icono || pedido.valores.color))
    property bool enviando: false
    property string errorGuardar: ""

    readonly property var descripcion: ({
        personal: Idioma.t("Un viaje, la casa, un pasatiempo"),
        escuela: Idioma.t("Materias con horario, entregas y apuntes"),
        trabajo: Idioma.t("Proyectos con repositorio y entregas"),
        medios: Idioma.t("Colecciones de videos, fotos y música"),
        juegos: Idioma.t("Tus tiendas, juegos y sus misiones"),
        vacia: Idioma.t("Solo lo básico")
    })
    // qué trae, en palabras: su barra lateral y lo que verás en su Inicio
    readonly property var nombresWidget: ({
        "proxima-clase": Idioma.t("la próxima clase"),
        examenes: Idioma.t("exámenes"),
        entregas: "",
        promedios: Idioma.t("promedios"),
        proyectos: Idioma.t("proyectos"),
        agenda: Idioma.t("la agenda de hoy"),
        "seguir-viendo": Idioma.t("lo que estabas viendo"),
        colecciones: Idioma.t("tus colecciones"),
        biblioteca: Idioma.t("tu biblioteca"),
        "seguir-jugando": Idioma.t("lo último que jugaste"),
        misiones: Idioma.t("misiones y apuntes"),
        mes: Idioma.t("el mes"),
        recientes: Idioma.t("tus archivos recientes"),
        concentracion: Idioma.t("ratos de concentración"),
        sonando: Idioma.t("lo que suena")
    })
    readonly property string trae: {
        const tarNom = ({ pendiente: Idioma.t("pendientes"), entrega: Idioma.t("entregas"), tarea: Idioma.t("tareas"), "misión": Idioma.t("misiones") })[modelo.tarea] || Idioma.t("pendientes")
        const w = (modelo.inicio || []).map(x => x === "entregas" ? tarNom : nombresWidget[x]).filter(x => x)
        const y = w.length > 1 ? Idioma.t("{lista} y {ultimo}", { lista: w.slice(0, -1).join(", "), ultimo: w[w.length - 1] }) : (w[0] || Idioma.t("lo básico"))
        return Idioma.t("Trae: una barra lateral de {elementos} y, en su Inicio, {widgets}.", { elementos: conPalabras && varios.texto.trim() ? Estado.enFrase(varios.texto.trim()) : modelo.enFrase, widgets: y })
    }
    readonly property string error: {
        const n = nombre.texto.trim()
        return Estado.entornos.some(x => x.nombre.toLowerCase() === n.toLowerCase() && (!actual || x.id !== actual.id))
            ? Idioma.t("Ya hay un entorno «{nombre}».", { nombre: n }) : ""
    }
    readonly property bool puede: !enviando && nombre.texto.trim() !== "" && error === ""

    function elegirPlantilla(p) {
        plantilla = p
        if (!tocado) { icono = Estado.modelo(p).icono; color = Estado.modelo(p).color }
        const base = nombre.texto.replace(/ \d+$/, "")
        if (!nombre.texto || plantillas.some(x => Idioma.t(Estado.modelo(x).nombre) === base || Estado.modelo(x).nombre === base)) nombre.texto = libre(Idioma.t(Estado.modelo(p).nombre))
    }
    // un nombre sin usar: «Escuela», y si ya existe, «Escuela 2»…
    function libre(base) {
        const usado = n => Estado.entornos.some(x => x.nombre.toLowerCase() === n.toLowerCase() && (!actual || x.id !== actual.id))
        if (!usado(base)) return base
        let i = 2
        while (usado(base + " " + i)) i++
        return base + " " + i
    }
    function guardar() {
        if (!puede) return
        const n = nombre.texto.trim()
        errorGuardar = ""
        if (!actual) {
            enviando = true
            const entra = () => { f.enviando = false; Estado.orden(["entorno", "entrar", n]); f.listo() }
            Estado.ordenLuego(["entorno", "crear", plantilla, n, icono, color], (ok, msg) => {
                if (!ok) { f.enviando = false; f.errorGuardar = msg }
                else if (f.otras) Estado.ordenLuego(f.ordenPalabras(n), entra)
                else entra()
            })
        } else {
            const l = []
            if (n !== actual.nombre) l.push(["entorno", "editar", actual.id, "nombre", n])
            if (icono !== actual.icono) l.push(["entorno", "editar", actual.id, "icono", icono])
            if (color !== actual.color) l.push(["entorno", "editar", actual.id, "color", color])
            if (otras) l.push(ordenPalabras(actual.id))
            if (!l.length) { f.listo(); return }
            enviando = true
            function paso(i) {
                if (i >= l.length) { f.enviando = false; f.listo(); return }
                Estado.ordenLuego(l[i], (ok, msg) => {
                    if (!ok) { f.enviando = false; f.errorGuardar = msg; return }
                    paso(i + 1)
                })
            }
            paso(0)
        }
    }
    Component.onCompleted: if (!actual) nombre.texto = (pedido.valores || {}).nombre || libre(Idioma.t(modelo.nombre))

    Texto { text: f.actual ? Idioma.t("Editar {nombre}", { nombre: f.actual.nombre }) : Idioma.t("Entorno nuevo"); estilo: "titulo_panel"; color: Tema.textoFuerte }
    Texto { visible: !f.actual; text: Idioma.t("Elige una plantilla: trae su forma y sugerencias, ningún contenido. Todo se cambia después.")
            estilo: "meta"; color: Tema.textoSecundario; width: 440; wrapMode: Text.WordWrap }

    Grid {
        visible: !f.actual
        columns: 3; spacing: 8
        Repeater {
            model: f.plantillas
            Item {
                id: t
                required property string modelData
                readonly property var m: Estado.modelo(modelData)
                readonly property bool sel: f.plantilla === modelData
                width: 142; height: Tema.ancho(112)   // texto grande: más alta, la descripción cabe
                activeFocusOnTab: true
                Keys.onReturnPressed: f.elegirPlantilla(modelData)
                Keys.onSpacePressed: f.elegirPlantilla(modelData)
                AnilloFoco { mostrar: t.activeFocus; radio: 16 }
                Rectangle {
                    anchors.fill: parent; radius: 16
                    color: Tema.alfa(Tema.tinte, t.sel ? 0.16 : (zona.containsMouse ? 0.10 : 0.05))
                    border.width: t.sel ? 2 : 1
                    border.color: t.sel ? Tema.acento2 : Tema.alfa(Tema.textoFuerte, 0.10)
                    Behavior on color { MovColor { clave: "hover" } }
                }
                Column {
                    x: 12; y: 10; width: parent.width - 24; spacing: 4
                    Icono { nombre: t.m.icono; lado: 20 }
                    Texto { text: Idioma.t(t.m.nombre); estilo: "control"; font.weight: 600; color: Tema.textoFuerte }
                    Texto { text: f.descripcion[t.modelData] || ""; estilo: "meta"; color: Tema.textoSecundario
                            width: parent.width; wrapMode: Text.WordWrap; maximumLineCount: 3; elide: Text.ElideRight }
                }
                MouseArea { id: zona; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                            onClicked: f.elegirPlantilla(t.modelData) }
            }
        }
    }

    Texto { visible: !f.actual; text: f.trae; width: 440; wrapMode: Text.WordWrap; estilo: "meta"; color: Tema.texto }

    Campo { id: nombre; width: 440; pista: Idioma.t("Nombre"); texto: f.actual ? f.actual.nombre : ""; error: f.error
            onAceptado: f.guardar(); Component.onCompleted: enfocar() }

    Texto { visible: f.conPalabras; text: Idioma.t("Cómo les dices a sus elementos"); estilo: "meta"; color: Tema.textoSecundario }
    Row {   // «Pacientes» y «paciente»; vacío, la palabra de la plantilla (06 §2)
        visible: f.conPalabras
        spacing: 8
        Campo { id: varios; width: 216; pista: f.modelo.elementos; texto: f.palabras.varios; onAceptado: f.guardar() }
        Campo { id: uno; width: 216; enabled: varios.texto.trim() !== ""; pista: varios.texto.trim() ? Idioma.t("Uno solo (opcional)") : f.modelo.elemento
                texto: f.palabras.uno; onAceptado: f.guardar() }
    }

    Texto { text: Idioma.t("Ícono"); estilo: "meta"; color: Tema.textoSecundario }
    Flow {
        width: 440; spacing: 6
        Repeater {
            model: Estado.modelos.iconos || []
            Item {
                id: ic
                required property string modelData
                width: 38; height: 38
                activeFocusOnTab: true
                Keys.onReturnPressed: { f.icono = modelData; f.tocado = true }
                AnilloFoco { mostrar: ic.activeFocus; radio: 12 }
                Rectangle {
                    anchors.fill: parent; radius: 12
                    color: Tema.alfa(Tema.tinte, f.icono === ic.modelData ? 0.18 : (z.containsMouse ? 0.10 : 0))
                    border.width: f.icono === ic.modelData ? 2 : 0; border.color: Tema.acento2
                }
                Icono { anchors.centerIn: parent; nombre: ic.modelData; lado: 20 }
                MouseArea { id: z; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                            onClicked: { f.icono = ic.modelData; f.tocado = true } }
            }
        }
    }

    Texto { text: Idioma.t("Color"); estilo: "meta"; color: Tema.textoSecundario }
    Colores { width: 440; elegido: f.color; onElige: n => { f.color = n; f.tocado = true } }

    Texto { visible: f.errorGuardar !== ""; width: 440; wrapMode: Text.WordWrap; estilo: "meta"; color: Tema.error; text: f.errorGuardar }
    Row {
        spacing: 10
        Boton { texto: f.enviando ? Idioma.t("Guardando…") : (f.actual ? Idioma.t("Guardar") : Idioma.t("Crear y entrar")); enabled: f.puede; onPulsado: f.guardar() }
        Boton { texto: Idioma.t("Cancelar"); tipo: "secundario"; onPulsado: f.listo() }
    }
}
