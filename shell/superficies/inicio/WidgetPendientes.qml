// SPDX-License-Identifier: GPL-3.0-or-later
// Lo que falta por hacer y los exámenes (09 §2.4). En el Inicio del entorno, lo de todos sus elementos con su sigla; en el
// de un elemento, solo lo suyo. El cuadro lo marca hecho, un toque en su texto lo abre abajo para cambiarlo, y la fila de
// abajo agrega. Los exámenes son eventos de la agenda: se cambian en el calendario, con su hora.
import QtQuick
import qs.comun
import qs.controles

Column {
    id: w
    property string tipo            // entregas · pendientes · examenes
    property int entorno: 1
    property var elemento: null     // el del Inicio de un elemento; null en el del entorno
    spacing: 8
    readonly property var modelo: Estado.modelo(Estado.entorno(entorno).plantilla)
    readonly property bool deTareas: tipo !== "examenes"
    readonly property var suyos: elemento ? [elemento] : Estado.elementosDe(entorno)
    readonly property var ids: suyos.map(x => x.id)
    function de(id) { return suyos.find(x => x.id === id) || null }

    function dias(f) { return Math.round((Date.parse(f + "T12:00:00") - Date.parse(Semana.fecha + "T12:00:00")) / 86400000) }
    function cuando(f) {
        if (!f) return Idioma.t("sin fecha")
        const d = dias(f)
        return d < 0 ? Idioma.t("venció") : d === 0 ? Idioma.t("hoy") : d === 1 ? Idioma.t("mañana")
             : d < 7 ? Idioma.n(d, "en 1 día", "en {n} días") : Idioma.fechaCorta(f)
    }
    function urgente(f) { return !!f && dias(f) <= 2 }

    // las más próximas primero; las que no tienen fecha, al final
    readonly property var esExamen: /exam|parcial|quiz|prueba|final|test|prova|экзам|контрольн/i
    function clave(x) { return (x.fecha || "9999") + (x.hora || "") }
    readonly property var todas: (deTareas
        ? Estado.tareas.filter(t => !t.hecha && !Rumbo.sobra(t.id, !!elemento) && (elemento ? t.elemento === elemento.id : tipo === "pendientes" || ids.indexOf(t.elemento) >= 0))
        : Estado.eventos.filter(e => e.fecha >= Semana.fecha && esExamen.test(e.titulo) && ids.indexOf(e.elemento) >= 0)).sort((a, b) => clave(a) < clave(b) ? -1 : clave(a) > clave(b) ? 1 : 0)
    property bool entera: false
    readonly property int tope: 6
    readonly property var lista: entera ? todas.slice(0, 30) : todas.slice(0, tope)

    Repeater {
        model: w.lista
        Item {
            id: f
            required property var modelData
            readonly property var el: w.de(modelData.elemento)
            readonly property string fecha: modelData.fecha || ""
            readonly property string nota: Rumbo.nota(modelData.id)      // lo que vio Nori al revisarla (12 §11.3)
            width: w.width; height: nota ? 50 : 34
            Rectangle {
                anchors { fill: parent; leftMargin: -6; rightMargin: -6 }
                radius: 12; color: Tema.alfa(Tema.tinte, w.editando && w.editando.id === f.modelData.id ? 0.12 : zt.containsMouse ? 0.08 : 0)
                Behavior on color { MovColor { clave: "hover" } }
            }
            MouseArea { id: zt; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: w.tocar(f.modelData) }
            Rectangle {   // casilla (tareas) o barra del color del elemento (exámenes)
                id: casilla
                anchors.verticalCenter: parent.verticalCenter
                width: w.deTareas ? 20 : 4; height: w.deTareas ? 20 : 28; radius: w.deTareas ? 6 : 2
                color: w.deTareas ? "transparent" : Tema.elemento(f.el ? f.el.color : "")
                border.width: w.deTareas ? 1.5 : 0; border.color: Tema.alfa(Tema.textoFuerte, 0.4)
                Onda { id: luzT; radio: 6; color: Tema.brilloFin; fuerza: 0.45 }
                Toque { id: toqueT; pulsado: false }
                MouseArea {
                    anchors.fill: parent; anchors.margins: -7; enabled: w.deTareas; cursorShape: Qt.PointingHandCursor
                    onClicked: {
                        luzT.lanzar(); toqueT.latir(2)   // hecha: se enciende y late una vez, sin chispas
                        Avisos.sonar("task-complete")
                        Estado.ordenes([["tareas", "hecha", f.modelData.id, "sí"]], true)
                    }
                }
            }
            Texto {
                x: casilla.width + 10; anchors.verticalCenter: parent.verticalCenter; anchors.verticalCenterOffset: f.nota ? -9 : 0
                width: parent.width - x - fe.width - 8; elide: Text.ElideRight
                text: (f.el && !w.elemento ? f.el.sigla + " · " : "") + (f.modelData.texto || f.modelData.titulo)
                estilo: "control"; color: Tema.textoFuerte
            }
            Texto {
                visible: f.nota !== ""
                x: casilla.width + 10; anchors.verticalCenter: parent.verticalCenter; anchors.verticalCenterOffset: 11
                width: parent.width - x; elide: Text.ElideRight
                text: f.nota; estilo: "meta"; color: Tema.textoSecundario
            }
            Texto {
                id: fe
                anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; anchors.verticalCenterOffset: f.nota ? -9 : 0
                text: w.cuando(f.fecha) + (f.modelData.hora ? " · " + Tema.horaDe(f.modelData.hora) : "")
                estilo: "meta"; tabular: true; font.weight: w.urgente(f.fecha) ? 700 : 400
                color: w.urgente(f.fecha) ? Tema.acento : Tema.textoSecundario
            }
        }
    }
    Texto {
        visible: w.todas.length > w.tope
        text: w.entera ? Idioma.t("Ver menos") : Idioma.n(w.todas.length - w.tope, "y 1 más", "y {n} más"); estilo: "meta"; color: Tema.textoSecundario
        MouseArea { anchors { fill: parent; margins: -4 } cursorShape: Qt.PointingHandCursor; onClicked: w.entera = !w.entera }
    }
    Texto {
        visible: w.lista.length === 0
        width: w.width; wrapMode: Text.WordWrap; estilo: "base"; color: Tema.textoSecundario
        text: !w.deTareas ? Idioma.t("Sin exámenes próximos. Agrégalos abajo y aparecerán con cuánto falta.")
            : !w.puedeAgregar ? Idioma.t("Nada pendiente. Primero agrega un {elemento}.", { elemento: Idioma.t(w.modelo.elemento || "elemento") }) : Idioma.t("Nada pendiente. Lo que agregues abajo aparece aquí.")
    }

    // ── Agregar, o cambiar el que se tocó ──
    property var editando: null
    property string para: elemento ? elemento.id : ""       // de quién es
    readonly property bool exigeDe: !elemento && tipo !== "pendientes"
    readonly property bool puedeAgregar: !exigeDe || suyos.length > 0
    readonly property bool escribiendo: que.texto.trim() !== "" || editando !== null
    function limpiar() { editando = null; que.texto = ""; dato.texto = ""; que.error = ""; dato.error = ""; para = elemento ? elemento.id : "" }
    function tocar(x) {
        if (!deTareas) { Fechas.editar = x.id; Fechas.abrir = new Date(x.fecha + "T12:00:00"); Estado.abrirPanel("calendario"); return }
        limpiar(); editando = x; que.texto = x.texto; dato.texto = x.fecha ? Idioma.fechaCorta(x.fecha) : ""; para = x.elemento || ""; que.enfocar()
    }
    HoverHandler { id: cerca }
    Row {
        visible: w.puedeAgregar
        // en Modo simple aparece al acercarse; su lugar no cambia, para que nada salte
        opacity: !Tema.simple || cerca.hovered || w.escribiendo || que.foco || dato.foco || w.lista.length === 0 ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: Tema.tiempo("hover") } }
        spacing: 8
        Campo { id: que; width: w.width - dato.width - 8
                pista: w.deTareas ? Idioma.t("+ {tarea}", { tarea: w.modelo.unaTarea }) : Idioma.t("+ Examen")
                onTextoChanged: if (error) error = ""
                onAceptado: w.guardar()
                alTeclear: ev => w.tecla(ev) }
        Campo { id: dato; width: Tema.ancho(100); pista: foco ? Idioma.t("viernes, 25 dic…") : Idioma.t("Fecha")
                onTextoChanged: if (error) error = ""
                onAceptado: w.guardar()
                alTeclear: ev => w.tecla(ev) }
    }
    Fluye {
        visible: !w.elemento && w.escribiendo && w.suyos.length > 0
        maximo: w.width; spacing: 6
        Repeater {
            model: w.escribiendo && !w.elemento ? w.suyos : []
            Chip { required property var modelData; filtro: true; texto: w.suyos.length > 6 ? modelData.sigla : modelData.nombre; elegido: w.para === modelData.id
                   onPulsado: { que.error = ""; w.para = elegido && !w.exigeDe ? "" : modelData.id } }
        }
    }
    Row {
        visible: w.escribiendo
        anchors.right: parent.right; spacing: 6
        Boton { visible: w.editando !== null; mini: true; tipo: "secundario"; texto: Idioma.t("Quitar"); onPulsado: { const id = w.editando.id; w.limpiar(); Estado.ordenes([["tareas", "borrar", id]], true) } }
        Boton { mini: true; tipo: "secundario"; texto: Idioma.t("Cancelar"); onPulsado: w.limpiar() }
        Boton { mini: true; texto: w.editando ? Idioma.t("Guardar") : Idioma.t("Agregar"); enabled: que.texto.trim() !== ""; onPulsado: w.guardar() }
    }
    function tecla(ev) { if (ev.key === Qt.Key_Escape && w.escribiendo) { w.limpiar(); ev.accepted = true } }
    function guardar() {
        const t = que.texto.trim(), d = dato.texto.trim(), x = editando
        if (!t || !puedeAgregar) return
        if (exigeDe && !para) {
            if (suyos.length > 1) { que.error = Idioma.t("Elige de cuál es"); return }
            para = suyos[0].id
        }
        if (!deTareas && !d) { dato.enfocar(); return }
        const cmd = !deTareas ? ["agenda", "agregar", esExamen.test(t) ? t : Idioma.t("Examen: {titulo}", { titulo: t }), d, "", "", para]
                  : !x ? ["tareas", "agregar", t, d || "-", para]
                  : ["tareas", "editar", x.id, "texto=" + t, "elemento=" + (para || "-")].concat(d === (x.fecha ? Idioma.fechaCorta(x.fecha) : "") ? [] : ["fecha=" + (d || "-")])
        Estado.ordenLuego(cmd, (ok, msg) => { if (ok) w.limpiar(); else dato.error = msg })
    }
}
