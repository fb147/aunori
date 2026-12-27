// SPDX-License-Identifier: GPL-3.0-or-later
// Agregar o editar un elemento (06 §6.3): nombre, sigla (se propone sola), color y, al editar, sus
// carpeta, su horario, sus apps propias y su arranque. Con el vocabulario de la plantilla: «Agregar materia», «proyecto»…
import QtQuick
import qs.comun
import qs.controles

Column {
    id: f
    property var pedido                     // { tipo: "elemento", entorno } o { tipo: "editar-elemento", id }
    signal listo()
    signal pedir(var p)
    signal apartar(bool si)
    spacing: 14

    readonly property var actual: pedido.tipo === "editar-elemento" ? Estado.elementos.find(x => x.id === pedido.id) : null
    readonly property int numero: actual ? (Estado.entornos.find(x => x.id === actual.entorno) || { numero: 1 }).numero : (pedido.entorno || Estado.pantalla(pedido.pantalla || Estado.pantallaFoco).entorno || 1)
    readonly property var ent: Estado.entorno(numero)
    readonly property var modelo: Estado.modelo(ent)
    readonly property var hermanos: Estado.elementosDe(numero).filter(x => !actual || x.id !== actual.id)
    property string color: actual ? actual.color
        : ((Estado.modelos.colores || []).find(c => hermanos.every(x => x.color !== c)) || "Cielo")
    property bool siglaEditada: !!(pedido.valores && pedido.valores.sigla)
    property bool enviando: false
    property string errorGuardar: ""

    function siglaDe(n) {
        const llano = n.normalize("NFD").replace(/[̀-ͯ]/g, "").toUpperCase()
        const p = llano.split(/\s+/).filter(x => x)
        return (p.length > 1 ? p.map(x => x[0]).join("") : llano.replace(/[^A-Z0-9]/g, "")).slice(0, 3)
    }
    readonly property string error: {
        const n = nombre.texto.trim()
        if (!n) return ""
        if (hermanos.some(x => x.nombre.toLowerCase() === n.toLowerCase())) return Idioma.t("{entorno} ya tiene «{nombre}».", { entorno: ent.nombre, nombre: n })
        if (hermanos.some(x => x.sigla === sigla.texto.trim().toUpperCase())) return Idioma.t("Esa sigla ya la usa otro: cámbiala.")
        return ""
    }
    readonly property bool puede: !enviando && nombre.texto.trim() !== "" && sigla.texto.trim() !== "" && error === ""

    readonly property bool conHorario: ent.plantilla !== "juegos" && ent.plantilla !== "medios"
    function alHorario() { f.pedir({ tipo: "horario", entorno: numero, elemento: actual ? actual.id : "", nombre: nombre.texto.trim() }) }
    Pedido { id: elegir; onRespuesta: (ok, m, d) => { f.apartar(false); if (ok && d.ruta) carpeta.texto = d.ruta; else if (!ok) f.errorGuardar = m } }

    function _correrPasos(lista, luego) {
        if (!lista.length) { luego(); return }
        f.enviando = true; f.errorGuardar = ""
        function paso(i) {
            if (i >= lista.length) { f.enviando = false; luego(); return }
            Estado.ordenLuego(lista[i], (ok, msg) => {
                if (!ok) { f.enviando = false; f.errorGuardar = msg; return }
                paso(i + 1)
            })
        }
        paso(0)
    }
    function guardar(y) {
        if (!puede) return
        const luego = y || f.listo
        const n = nombre.texto.trim(), s = sigla.texto.trim().toUpperCase()
        if (!actual) {
            _correrPasos([["elemento", "agregar", ent.id, n, s, color]], luego)
        } else {
            const l = []
            if (n !== actual.nombre) l.push(["elemento", "editar", actual.id, "nombre", n])
            if (s !== actual.sigla) l.push(["elemento", "editar", actual.id, "sigla", s])
            if (color !== actual.color) l.push(["elemento", "editar", actual.id, "color", color])
            if (apps.texto.trim() !== (actual.apps || []).join(", ")) l.push(["elemento", "editar", actual.id, "apps", apps.texto.trim() || ","])
            if (arranque.texto.trim() !== (actual.arranque || []).join("; ")) l.push(["elemento", "arranque", actual.id, arranque.texto.trim()])
            if (carpeta.texto.trim() !== Persona.corta(actual.carpeta || "") && carpeta.texto.trim() !== "") l.push(["elemento", "editar", actual.id, "carpeta", carpeta.texto.trim()])
            _correrPasos(l, luego)
        }
    }

    // arriba, cómo quedará su ficha en la barra lateral, mientras escribes
    Row {
        spacing: 14
        Rectangle {
            id: cara
            width: 48; height: 48; radius: 16
            anchors.verticalCenter: parent.verticalCenter
            readonly property color b: Tema.elemento(f.color)
            gradient: Gradient {
                GradientStop { position: 0; color: Tema.mezcla(cara.b, Tema.blanco, 0.30 * Tema.luz) }
                GradientStop { position: 1; color: Tema.mezcla(cara.b, Tema.fondo, 0.30) }
            }
            border.width: 1; border.color: Tema.alfa(Tema.blanco, 0.28)
            Texto { anchors.centerIn: parent; text: sigla.texto.trim().toUpperCase() || "?"; estilo: "control"; font.weight: 700; color: Tema.blanco }
        }
        Column {
            anchors.verticalCenter: parent.verticalCenter
            spacing: 2
            Texto { text: f.actual ? Idioma.t("Editar {nombre}", { nombre: f.actual.nombre }) : Idioma.t(f.modelo.agregar || "Agregar elemento"); estilo: "titulo_panel"; color: Tema.textoFuerte }
            Texto { text: Idioma.t("En {entorno}. Tendrá su carpeta, su ficha y su color.", { entorno: f.ent.nombre }); estilo: "meta"; color: Tema.textoSecundario
                    visible: !f.actual }
        }
    }

    Row {
        spacing: 12
        Campo {
            id: nombre
            width: 300
            pista: f.modelo.propias ? Idioma.t("Nombre") : Idioma.t("Nombre (por ejemplo, {ejemplo})", { ejemplo: ({ materia: Idioma.t("Álgebra"), proyecto: Idioma.t("Tienda"), tienda: "GOG", "colección": Idioma.t("Documentales") })[f.modelo.elemento] || Idioma.t("Viaje") })
            texto: f.actual ? f.actual.nombre : ((f.pedido.valores || {}).nombre || "")   // puede llegar prellenado
            error: f.error
            onTextoChanged: if (!f.siglaEditada && !f.actual) sigla.texto = f.siglaDe(texto)
            onAceptado: f.guardar()
            Component.onCompleted: enfocar()
        }
        Campo {
            id: sigla
            width: 84
            pista: Idioma.t("Sigla")
            texto: f.actual ? f.actual.sigla : ((f.pedido.valores || {}).sigla || "")
            onTextoChanged: if (sigla.foco) f.siglaEditada = true
            onAceptado: f.guardar()
        }
    }

    // ideas de la plantilla (en Juegos, las tiendas instaladas que aún no tienen ficha): un toque llena el nombre
    readonly property var ideas: (f.ent.plantilla === "juegos" ? Estado.tiendas.map(t => t.nombre) : (f.modelo.propuestas || []).map(n => Idioma.t(n)))
        .filter(n => !f.hermanos.some(h => h.nombre.toLowerCase() === String(n).toLowerCase())).slice(0, 8)
    Column {
        visible: !f.actual && f.ideas.length > 0
        spacing: 6
        Texto { text: Idioma.t("Ideas"); estilo: "meta"; color: Tema.textoSecundario }
        Flow {
            width: 410; spacing: 6
            Repeater {
                model: f.ideas
                Chip { required property string modelData; texto: modelData; elegido: nombre.texto.trim() === modelData
                       onPulsado: { f.siglaEditada = false; nombre.texto = modelData } }
            }
        }
    }

    Texto { text: Idioma.t("Color"); estilo: "meta"; color: Tema.textoSecundario }
    Colores { width: 410; elegido: f.color; ocupados: f.hermanos.map(x => x.color); onElige: n => f.color = n }

    Column {
        visible: f.actual !== null
        spacing: 8
        Texto { text: Idioma.t("Su carpeta"); estilo: "meta"; color: Tema.textoSecundario }
        Row {
            spacing: 8
            Campo { id: carpeta; width: 400 - otra.width - 8; texto: f.actual ? Persona.corta(f.actual.carpeta || "") : "" }
            JuntoACampo { Boton { id: otra; mini: true; tipo: "secundario"; texto: Idioma.t("Elegir…"); enabled: !elegir.ocupado
                                  onPulsado: { f.errorGuardar = ""; if (elegir.pedir(["elemento", "elegir-carpeta", f.actual.id])) f.apartar(true) } } }
        }
        Texto { text: Idioma.t("Sus apps (para Super + Ctrl + 1…3), separadas por comas"); estilo: "meta"; color: Tema.textoSecundario }
        Campo { id: apps; width: 400; pista: "okular, obsidian"; texto: f.actual ? (f.actual.apps || []).join(", ") : "" }
        Texto { text: Idioma.t("Al abrir su grupo, abrir (separadas por «;», {carpeta} es su carpeta)"); estilo: "meta"; color: Tema.textoSecundario }
        Campo { id: arranque; width: 400; pista: "dolphin {carpeta}; obsidian"; texto: f.actual ? (f.actual.arranque || []).join("; ") : ""
                onAceptado: f.guardar() }
    }

    Texto { visible: f.errorGuardar !== ""; width: 410; wrapMode: Text.WordWrap; estilo: "meta"; color: Tema.error; text: f.errorGuardar }
    Row {
        spacing: 10
        Boton { texto: f.enviando ? Idioma.t("Guardando…") : (f.actual ? Idioma.t("Guardar") : Idioma.t("Agregar")); enabled: f.puede; onPulsado: f.guardar() }
        Boton { visible: f.conHorario && (f.actual !== null || f.ent.plantilla === "escuela"); tipo: "secundario"; icono: "calendario"
                texto: f.actual ? Idioma.t("Horario…") : Idioma.t("Agregar y poner su horario"); enabled: f.puede; onPulsado: f.guardar(f.alHorario) }
        Boton { texto: Idioma.t("Cancelar"); tipo: "secundario"; onPulsado: f.listo() }
    }
}
