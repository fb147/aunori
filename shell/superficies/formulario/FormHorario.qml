// SPDX-License-Identifier: GPL-3.0-or-later
// El horario de la semana de un entorno (06 §6.3): cada clase en su día y su hora, con el color de su materia. Se arrastra
// sobre un día para ponerla, y un toque en una la abre abajo para cambiarla: sus días, sus horas o de quién es. Las que
// van a la misma hora varios días se cambian juntas. Se guarda en «horario» de cada elemento (elementos.json).
import QtQuick
import qs.comun
import qs.controles

Column {
    id: f
    property var pedido                     // { tipo: "horario", elemento: id, o entorno: número }
    signal listo()
    signal pedir(var p)
    spacing: 12

    readonly property var suyo: Estado.elementos.find(x => x.id === (pedido.elemento || pedido.id)) || null
    readonly property int numero: pedido.entorno || (Estado.entornos.find(x => x.id === (suyo || {}).entorno) || {}).numero || 1
    readonly property var ent: Estado.entorno(numero)
    readonly property var modelo: Estado.modelo(ent.plantilla)
    readonly property var elementos: Estado.elementosDe(numero)
    readonly property var codigos: ["lun", "mar", "mie", "jue", "vie", "sab", "dom"]
    readonly property var dias: Fechas.empiezaDomingo ? [7, 1, 2, 3, 4, 5, 6] : [1, 2, 3, 4, 5, 6, 7]

    // ── Lo que se está poniendo o cambiando ──
    property string el: ""
    property var marcados: []               // días, 1 a 7
    property var original: null             // { el, inicio, fin, dias } de la que se abrió; null: una nueva
    property bool enviando: false
    property string fallo: ""
    readonly property bool lleno: el !== "" && marcados.length > 0 && ini.valor !== "" && fin.valor !== "" && fin.valor > ini.valor
    Component.onCompleted: {
        el = suyo ? suyo.id : pedido.nombre ? (elementos.find(x => x.nombre === pedido.nombre) || {}).id || "" : elementos.length ? elementos[0].id : ""
    }

    // ── Todas las clases, y cuánto se ve del día ──
    readonly property var clases: { const l = []; elementos.forEach(x => (x.horario || []).forEach(h => l.push({ el: x, dia: h.dia, inicio: h.inicio, fin: h.fin }))); return l }
    function min(h) { return parseInt(h) * 60 + parseInt(h.slice(3)) }
    function hhmm(m) { const h = Math.floor(m / 60), k = m % 60; return (h < 10 ? "0" : "") + h + ":" + (k < 10 ? "0" : "") + k }
    readonly property int desde: Math.min(7, ...clases.map(c => Math.floor(min(c.inicio) / 60)))
    readonly property int hasta: Math.max(17, ...clases.map(c => Math.ceil(min(c.fin) / 60)))
    readonly property real alto: Math.max(20, Math.min(34, 380 / (hasta - desde)))        // de una hora
    function yDe(h) { return (min(h) / 60 - desde) * alto }
    // las que se enciman, una al lado de otra: { clase, columna, columnas }
    function deDia(d) {
        const l = clases.filter(c => c.dia === d).sort((a, b) => a.inicio < b.inicio ? -1 : a.inicio > b.inicio ? 1 : 0), out = []
        let junto = [], tope = ""
        const cerrar = () => { junto.forEach(x => x.columnas = junto.reduce((m, y) => Math.max(m, y.columna + 1), 1)); junto = [] }
        l.forEach(c => {
            if (junto.length && c.inicio >= tope) cerrar()
            let k = 0
            while (junto.some(x => x.columna === k && x.clase.fin > c.inicio)) k++
            const x = { clase: c, columna: k, columnas: 1 }
            junto.push(x); out.push(x); tope = junto.reduce((m, y) => y.clase.fin > m ? y.clase.fin : m, "")
        })
        cerrar()
        return out
    }
    readonly property string encima: {      // con cuál se encima lo que se va a guardar
        if (!lleno) return ""
        const c = clases.find(c => marcados.indexOf(c.dia) >= 0 && c.inicio < fin.valor && c.fin > ini.valor && !esOriginal(c))
        return c ? Idioma.t("A esa hora está {nombre} ({dia}).", { nombre: c.el.nombre, dia: Semana.diaDe(c.dia) }) : ""
    }
    function esOriginal(c) { const o = original; return !!o && c.el.id === o.el && c.inicio === o.inicio && c.fin === o.fin }

    function abrirClase(c) {
        const iguales = clases.filter(x => x.el.id === c.el.id && x.inicio === c.inicio && x.fin === c.fin)
        original = { el: c.el.id, inicio: c.inicio, fin: c.fin }
        el = c.el.id; marcados = iguales.map(x => x.dia); ini.poner(c.inicio); fin.poner(c.fin); fallo = ""
    }
    function nueva() { original = null; marcados = []; ini.texto = ""; fin.texto = ""; fallo = "" }
    function escrito(l) { return l.map(h => codigos[h.dia - 1] + " " + h.inicio + "-" + h.fin).join(",") }
    function guardar(quitar) {
        if (enviando || (!quitar && !lleno)) return
        const o = original, de = id => ((elementos.find(x => x.id === id) || {}).horario || []).filter(h => !(o && o.el === id && h.inicio === o.inicio && h.fin === o.fin))
        const pasos = []
        if (o && (quitar || o.el !== el)) pasos.push(["elemento", "horario", o.el, escrito(de(o.el))])
        if (!quitar) pasos.push(["elemento", "horario", el, escrito(de(el).concat(marcados.map(d => ({ dia: d, inicio: ini.valor, fin: fin.valor }))))])
        enviando = true; fallo = ""
        const paso = i => {
            if (i >= pasos.length) { enviando = false; nueva(); return }
            Estado.ordenLuego(pasos[i], (ok, m) => { if (ok) paso(i + 1); else { f.enviando = false; f.fallo = m } })
        }
        paso(0)
    }

    Item {
        width: rejilla.width; height: Math.max(titulos.height, arriba.height)
        Column {
            id: titulos
            width: parent.width - arriba.width - 16; spacing: 2
            Texto { width: parent.width; elide: Text.ElideRight; text: Idioma.t("Horario de {nombre}", { nombre: f.ent.nombre }); estilo: "titulo_panel"; color: Tema.textoFuerte }
            Texto { width: parent.width; wrapMode: Text.WordWrap; estilo: "meta"; color: Tema.textoSecundario
                    text: f.elementos.length ? Idioma.t("Arrastra sobre un día para poner una clase, o toca una para cambiarla.")
                                             : Idioma.t("Primero agrega un {elemento}: sus clases se ponen aquí.", { elemento: Idioma.t(f.modelo.elemento || "elemento") }) }
        }
        Row {
            id: arriba
            anchors.right: parent.right; spacing: 16
            Casilla { visible: f.clases.length > 0; anchors.verticalCenter: parent.verticalCenter; marcada: f.vuelta !== ""; texto: Idioma.t("De vacaciones")
                      onCambiada: x => { vuelve.error = ""; f.epoca(x ? "vacaciones" : "-") } }
            Boton { mini: true; tipo: "secundario"; texto: Idioma.t("Listo"); onPulsado: f.listo() }
        }
    }
    Boton { visible: !f.elementos.length; mini: true; icono: "mas"; texto: Idioma.t(f.modelo.agregar || "Agregar elemento"); onPulsado: f.pedir({ tipo: "elemento", entorno: f.numero }) }

    // ── De vacaciones: sin clases en la agenda ni avisos, hasta el día en que se vuelve (06 §6.3) ──
    readonly property string vuelta: Semana.descansa(ent.id, Semana.fecha)
    property string _epoca: ""               // lo último que se pidió: Intro y salir del campo no lo piden dos veces
    function epoca(v) {
        if (v === _epoca) return
        _epoca = v
        Estado.ordenLuego(["entorno", "editar", ent.id, "epoca", v], (ok, m) => { vuelve.error = ok ? "" : m; if (ok) vuelve.texto = Qt.binding(() => vuelve.dicho); else f._epoca = "" })
    }
    Row {
        visible: f.vuelta !== ""
        spacing: 10
        JuntoACampo { Texto { text: Idioma.t("Las clases vuelven el"); estilo: "base"; color: Tema.textoSecundario } }
        Campo {
            id: vuelve
            readonly property string dicho: f.vuelta && f.vuelta !== "9999" ? Idioma.fechaCorta(f.vuelta) : ""
            width: Tema.ancho(170); texto: dicho; pista: Idioma.t("11 ene, lunes… (opcional)")
            onTextoChanged: if (error) error = ""
            onAceptado: f.epoca(("vacaciones " + texto.trim()).trim())
            onFocoChanged: if (!foco && texto.trim() !== dicho) f.epoca(("vacaciones " + texto.trim()).trim())
        }
    }

    // ── La semana ──
    Row {
        id: rejilla
        opacity: f.vuelta ? 0.5 : 1
        Behavior on opacity { Mov { clave: "hover" } }
        readonly property real orilla: Tema.ancho(46)
        readonly property real dia: Tema.ancho(86)
        Column {
            width: rejilla.orilla
            Item { width: 1; height: 24 }
            Repeater {
                model: f.hasta - f.desde
                Texto { required property int index; width: rejilla.orilla - 8; height: f.alto; horizontalAlignment: Text.AlignRight
                        text: index % (f.alto < 26 ? 2 : 1) ? "" : Tema.reloj24 ? f.desde + index + ":00" : (f.desde + index + 11) % 12 + 1 + (f.desde + index < 12 ? " am" : " pm")
                        estilo: "meta"; tabular: true; color: Tema.textoTenue; topPadding: -7 }
            }
        }
        Repeater {
            model: f.dias
            Column {
                id: col
                required property int modelData
                readonly property bool esHoy: Semana.hoy === modelData
                width: rejilla.dia
                Texto { width: parent.width; height: 24; horizontalAlignment: Text.AlignHCenter; estilo: "meta"; font.weight: col.esHoy ? 700 : 500
                        elide: Text.ElideRight; text: Semana.diaDe(col.modelData); color: col.esHoy ? Tema.textoVivo : Tema.textoSecundario }
                Item {
                    id: hueco
                    width: parent.width; height: (f.hasta - f.desde) * f.alto
                    Rectangle { anchors.fill: parent; color: Tema.alfa(Tema.tinte, col.esHoy ? 0.07 : 0.03) }
                    Repeater { model: f.hasta - f.desde + 1
                               Rectangle { required property int index; y: index * f.alto; width: hueco.width; height: 1; color: Tema.alfa(Tema.textoFuerte, 0.07) } }
                    Rectangle { width: 1; height: parent.height; color: Tema.alfa(Tema.textoFuerte, 0.07) }
                    MouseArea {
                        id: dibujo
                        anchors.fill: parent; enabled: f.elementos.length > 0; preventStealing: true
                        property int a: -1
                        property int b: -1
                        function cuarto(y) { return f.desde * 60 + Math.max(0, Math.min((f.hasta - f.desde) * 4, Math.round(y / f.alto * 4))) * 15 }
                        onPressed: m => { a = Math.floor(cuarto(m.y) / 30) * 30; b = a }
                        onPositionChanged: m => b = cuarto(m.y)
                        onCanceled: a = b = -1
                        onReleased: {
                            const x = Math.min(a, b), y = Math.max(a, b)
                            f.original = null; f.fallo = ""; f.marcados = [col.modelData]
                            ini.poner(f.hhmm(x)); fin.poner(f.hhmm(Math.min(23 * 60 + 59, y - x < 15 ? x + 60 : y))); a = b = -1
                        }
                    }
                    Repeater {
                        model: f.deDia(col.modelData)
                        Rectangle {
                            id: clase
                            required property var modelData
                            readonly property var c: modelData.clase
                            readonly property bool abierta: f.esOriginal(c)
                            x: 2 + (hueco.width - 3) / modelData.columnas * modelData.columna; y: f.yDe(c.inicio) + 1
                            width: (hueco.width - 3) / modelData.columnas - 1; height: Math.max(16, f.yDe(c.fin) - f.yDe(c.inicio) - 2); radius: 8
                            readonly property color b: Tema.elemento(c.el.color)
                            gradient: Gradient {
                                GradientStop { position: 0; color: Tema.mezcla(clase.b, Tema.blanco, 0.22 * Tema.luz) }
                                GradientStop { position: 1; color: Tema.mezcla(clase.b, Tema.fondo, 0.25) }
                            }
                            border.width: abierta ? 2 : 1; border.color: Tema.alfa(Tema.blanco, abierta ? 0.9 : 0.25)
                            scale: zc.pressed ? 0.97 : 1
                            Behavior on scale { Mov { clave: "pulsar"; curvaNombre: "calma" } }
                            Column {
                                x: 6; width: parent.width - 8; anchors.verticalCenter: parent.verticalCenter
                                Texto { width: parent.width; elide: Text.ElideRight; estilo: "meta"; font.weight: 700; color: Tema.blanco
                                        text: clase.width > 70 ? clase.c.el.nombre : clase.c.el.sigla }
                                Texto { visible: clase.height >= 34 && clase.width > 70; width: parent.width; elide: Text.ElideRight; estilo: "meta"; tabular: true; color: Tema.alfa(Tema.blanco, 0.85)
                                        text: Tema.horaDe(clase.c.inicio) }
                            }
                            MouseArea { id: zc; anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: f.abrirClase(clase.c) }
                        }
                    }
                    Rectangle {   // la que se está dibujando, o la que se va a guardar
                        readonly property bool dibujando: dibujo.a >= 0
                        visible: dibujando || (!f.original && f.lleno && f.marcados.indexOf(col.modelData) >= 0)
                        readonly property real a: dibujando ? Math.min(dibujo.a, dibujo.b) : ini.valor ? f.min(ini.valor) : 0
                        readonly property real b: dibujando ? Math.max(dibujo.a + 15, dibujo.b, dibujo.a) : fin.valor ? f.min(fin.valor) : 0
                        x: 2; width: parent.width - 4; radius: 8
                        y: Math.max(0, (a / 60 - f.desde) * f.alto); height: Math.max(8, Math.min(parent.height - y, (b - a) / 60 * f.alto))
                        color: Tema.alfa(Tema.acento, 0.28); border.width: 1.5; border.color: Tema.acento
                    }
                }
            }
        }
    }

    // ── La clase: de quién, qué días y a qué hora ──
    Flow {
        visible: f.elementos.length > 0
        width: rejilla.width; spacing: 6
        Repeater {
            model: f.elementos
            Chip { required property var modelData; filtro: f.elementos.length > 7; texto: modelData.nombre; elegido: f.el === modelData.id; onPulsado: f.el = modelData.id }
        }
    }
    Flow {
        visible: f.elementos.length > 0
        width: rejilla.width; spacing: 10
        JuntoACampo {
            Row {
                spacing: 4
                Repeater {
                    model: f.dias
                    Chip {
                        required property int modelData
                        filtro: true; texto: Semana.diaDe(modelData).slice(0, 3)
                        elegido: f.marcados.indexOf(modelData) >= 0
                        onPulsado: f.marcados = elegido ? f.marcados.filter(d => d !== modelData) : f.marcados.concat([modelData])
                    }
                }
            }
        }
        Row {
            spacing: 6
            CampoHora { id: ini; width: Tema.ancho(96); pista: Idioma.t("Empieza"); onAceptado: f.guardar(false) }
            CampoHora { id: fin; width: Tema.ancho(96); pista: Idioma.t("Termina"); onAceptado: f.guardar(false)
                        queja: valor && ini.valor && valor <= ini.valor && !foco ? Idioma.t("Debe ser después") : "" }
        }
    }
    // lo que falta o se encima, y sus botones; siempre en su sitio, para que la ventana no brinque al tocar una clase
    Item {
        visible: f.elementos.length > 0
        width: rejilla.width; height: Math.max(botones.height, dice.implicitHeight, Tema.ancho(34))
        Texto { id: dice; width: parent.width - botones.width - 12; wrapMode: Text.WordWrap; anchors.verticalCenter: parent.verticalCenter
                estilo: "meta"; color: f.fallo ? Tema.error : Tema.textoSecundario; text: f.fallo || f.encima }
        Row {
            id: botones
            anchors { right: parent.right; verticalCenter: parent.verticalCenter }
            spacing: 6
            Boton { visible: !!f.original; mini: true; tipo: "secundario"; texto: Idioma.t("Quitar"); enabled: !f.enviando; onPulsado: f.guardar(true) }
            Boton { visible: !!f.original || f.marcados.length > 0; mini: true; tipo: "secundario"; texto: Idioma.t("Cancelar"); onPulsado: f.nueva() }
            Boton { mini: true; texto: f.original ? Idioma.t("Guardar") : Idioma.t("Agregar"); enabled: f.lleno && !f.enviando; onPulsado: f.guardar(false) }
        }
    }
}
