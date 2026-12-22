// SPDX-License-Identifier: GPL-3.0-or-later
// Tarjeta del elemento (05 §7): crece desde la barra lateral. Cabecera con la cara de 64 px,
// nombre, la próxima clase o fecha clave y los botones Trabajar y cerrar.
// Secciones: en una tienda de Juegos, sus juegos con sus misiones; si no, Pendientes (tareas.json; se marcan aquí y se agregan con «+ Pendiente»), Archivos
// recientes de su carpeta y sus Notas (las primeras líneas de su «CONTEXTO <nombre>.md», con Editar).
// «Trabajar» cierra la tarjeta y abre la carpeta en su grupo. Esc o clic fuera: vuelve a la ficha.
import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import Quickshell.Widgets
import qs.comun
import qs.controles

PanelWindow {
    id: t
    required property var modelData
    screen: modelData
    // se crea al pedirse (shell.qml, SuperficieDiferida): «abierto» espera a que exista, para que su
    // entrada se anime y sus preparativos (onAbiertoChanged) corran como siempre
    property bool _nacido: false
    Component.onCompleted: Qt.callLater(() => _nacido = true)
    readonly property bool abierto: _nacido && !!Estado.tarjeta && Estado.tarjeta.pantalla === modelData.name
    readonly property var el: abierto ? (Estado.elementos.find(x => x.id === Estado.tarjeta.id) || null) : _ultimo
    property var _ultimo: null
    onElChanged: if (el) _ultimo = el
    visible: abierto || velo.opacity > 0.01
    mask: abierto ? null : sinPuntero
    Region { id: sinPuntero }
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.namespace: "aunori-tarjeta"
    WlrLayershell.keyboardFocus: abierto ? WlrKeyboardFocus.Exclusive : WlrKeyboardFocus.None
    exclusionMode: ExclusionMode.Ignore
    anchors { top: true; bottom: true; left: true; right: true }
    color: "transparent"

    readonly property var tienda: Estado.tiendaDe(el)   // en Juegos, el elemento es una tienda
    readonly property var modelo: el ? Estado.modelo((Estado.entornos.find(x => x.id === el.entorno) || {}).plantilla) : ({})
    readonly property var pendientes: el ? Estado.tareas.filter(x => x.elemento === el.id)
        .sort((a, b) => (a.hecha - b.hecha) || ((a.fecha || "9") < (b.fecha || "9") ? -1 : ((a.fecha || "9") > (b.fecha || "9") ? 1 : 0))) : []
    readonly property string proxima: {
        if (!el || !(el.horario || []).length) return ""
        const dias = Idioma.meta("dias")
        const hoy = (new Date().getDay() + 6) % 7 + 1, ahora = Qt.formatTime(new Date(), "HH:mm")
        const l = el.horario.slice().sort((a, b) => ((a.dia - hoy + 7) % 7) - ((b.dia - hoy + 7) % 7) || (a.inicio < b.inicio ? -1 : (a.inicio > b.inicio ? 1 : 0)))
        const h = l.find(x => x.dia !== hoy || x.fin > ahora) || l[0]
        const raw = dias[h.dia - 1] || ""
        const diaNom = Idioma.codigo === "en" ? raw : raw.toLowerCase()
        return h.dia === hoy ? Idioma.t("Próxima clase: hoy a las {hora}", { hora: h.inicio })
                             : Idioma.t("Próxima clase: {dia} a las {hora}", { dia: diaNom, hora: h.inicio })
    }
    readonly property string tareas: ({ pendiente: Idioma.t("Pendientes"), entrega: Idioma.t("Entregas"), tarea: Idioma.t("Tareas"), "misión": Idioma.t("Misiones") })[t.modelo.tarea] || Idioma.t("Pendientes")
    readonly property string _tareaSing: ({ pendiente: Idioma.t("Pendiente"), entrega: Idioma.t("Entrega"), tarea: Idioma.t("Tarea"), "misión": Idioma.t("Misión") })[t.modelo.tarea] || Idioma.t("Pendiente")
    FileView { id: fMisiones; path: t.visible && t.tienda ? (Quickshell.env("XDG_CONFIG_HOME") || Quickshell.env("HOME") + "/.config") + "/aunori/juegos/misiones.json" : ""
               watchChanges: true; onFileChanged: reload(); printErrors: false }
    readonly property var misiones: { try { return JSON.parse(fMisiones.text() || "{}") } catch (e) { return {} } }
    function cerrar() { Estado.tarjeta = null }

    onAbiertoChanged: if (abierto && el) { archivos.running = true; contexto.reload(); nuevo.texto = "" }
    Process {   // los seis archivos más recientes de su carpeta
        id: archivos
        property var lista: []
        command: ["sh", "-c", 'find "$1" -type f -not -name "CONTEXTO*.md" -not -path "*/.*" -printf "%T@\\t%p\\n" 2>/dev/null | sort -rn | head -6 | cut -f2', "_",
                  t.el && t.el.carpeta ? t.el.carpeta.replace(/^~/, Quickshell.env("HOME")) : "/nonexistent"]
        stdout: StdioCollector { onStreamFinished: archivos.lista = text.split("\n").filter(x => x) }
    }
    // su biografía, «CONTEXTO <nombre>.md», con el nombre armado como el de su carpeta (13 §8.1;
    // motor/aunori/entornos.py, nombre_contexto). El motor migra el CONTEXTO.md de antes al arrancar la sesión.
    function archivoContexto(nombre) {
        const n = (nombre || "").replace(/[\/\\\u0000]/g, "-").trim().replace(/^\.+/, "").trim()
        return "CONTEXTO " + (n || "elemento") + ".md"
    }
    FileView {
        id: contexto
        path: t.el && t.el.carpeta ? t.el.carpeta.replace(/^~/, Quickshell.env("HOME")) + "/" + t.archivoContexto(t.el.nombre) : ""
        printErrors: false
        // sin los títulos de Markdown (repetían el nombre) y con viñetas de verdad
        readonly property string inicio: { const l = (text() || "").split("\n").filter(x => x.trim() && !x.startsWith("<!--") && !/^#+\s/.test(x))
                                           return l.slice(0, 6).map(x => x.replace(/^\s*[-*]\s+/, "• ").replace(/\*\*([^*]+)\*\*/g, "$1")).join("\n") }
    }

    Rectangle {
        id: velo
        anchors.fill: parent
        color: Tema.velo
        opacity: t.abierto ? 0.4 : 0
        Behavior on opacity { NumberAnimation { duration: Tema.tiempo("paneles"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") } }
        MouseArea { anchors.fill: parent; enabled: t.abierto; onClicked: t.cerrar() }
    }

    Item {
        id: caja
        x: 96; y: Math.round((parent.height - height) / 2)
        width: Math.min(parent.width - 40, Tema.ancho(440)); height: Math.min(parent.height - 120, col.implicitHeight + 40)
        // crece desde la ficha (a la izquierda) y vuelve a ella al cerrar
        transformOrigin: Item.Left
        // como los paneles (04 §5.1): crece y se asienta con un rebote medido, la luz llega antes
        opacity: t.abierto ? 1 : 0
        scale: t.abierto ? 1 : 0.6
        Behavior on opacity { NumberAnimation { duration: t.abierto ? Tema.tiempo("contenido") : Tema.tiempo("cerrar_ventana") * 1.2
                              easing.type: Easing.BezierSpline; easing.bezierCurve: t.abierto ? Tema.curva("entra") : Tema.curva("sale") } }
        Behavior on scale { NumberAnimation { duration: t.abierto ? Tema.tiempo("paneles") * 1.3 : Tema.tiempo("cerrar_ventana") * 1.2
                            easing.type: Easing.BezierSpline; easing.bezierCurve: t.abierto ? Tema.curva("rebote") : Tema.curva("sale") } }
        focus: t.abierto
        Keys.onEscapePressed: t.cerrar()
        MouseArea { anchors.fill: parent; hoverEnabled: false }   // los clics dentro no cierran sin robar Halo

        Vidrio { anchors.fill: parent; radio: 30; elevado: true; flotante: true }
        Flickable {
            anchors.fill: parent; anchors.margins: 20
            contentHeight: col.implicitHeight; clip: true
            boundsBehavior: Flickable.StopAtBounds
            Column {
                id: col
                width: parent.width; spacing: 16

                // ── Cabecera ──
                Row {
                    spacing: 14
                    Rectangle {
                        id: cara
                        width: 64; height: 64; radius: 20
                        readonly property color b: t.el ? Tema.elemento(t.el.color) : Tema.acento
                        gradient: Gradient {
                            GradientStop { position: 0; color: Tema.mezcla(cara.b, Tema.blanco, 0.30 * Tema.luz) }
                            GradientStop { position: 1; color: Tema.mezcla(cara.b, Tema.fondo, 0.30) }
                        }
                        border.width: 1; border.color: Tema.alfa(Tema.blanco, 0.28)
                        Texto { anchors.centerIn: parent; text: t.el ? t.el.sigla : ""; estilo: "titulo_panel"; font.weight: 700; color: Tema.blanco }
                    }
                    Column {
                        anchors.verticalCenter: parent.verticalCenter
                        width: col.width - 64 - 14 - 44
                        Texto { width: parent.width; elide: Text.ElideRight; text: t.el ? t.el.nombre : ""; estilo: "titulo_panel"; color: Tema.textoFuerte }
                        Texto { width: parent.width; elide: Text.ElideRight; estilo: "meta"; color: Tema.textoSecundario
                                text: {
                                    if (t.tienda) return t.tienda.instalada
                                        ? Idioma.t("Tienda · {juegos}", { juegos: Idioma.n(t.tienda.juegos, "1 juego", "{n} juegos") })
                                        : Idioma.t("Tienda · sin instalar")
                                    if (t.proxima) return t.proxima
                                    if (!t.modelo.elemento) return ""
                                    const s = Idioma.t(t.modelo.elemento)
                                    return s.charAt(0).toUpperCase() + s.slice(1)
                                } }
                    }
                    BotonBarraTarjeta { icono: "cerrar"; onPulsado: t.cerrar() }
                }
                Texto { visible: !!t.tienda; width: col.width; wrapMode: Text.WordWrap; estilo: "base"; color: Tema.texto
                        text: t.tienda ? (t.tienda.instalada ? Idioma.t(t.tienda.texto)
                            : Idioma.t("{texto} Al terminar de instalarse aparece sola en Juegos, con sus juegos en el muelle.", { texto: Idioma.t(t.tienda.texto) })) : "" }
                Row {
                    visible: !!t.tienda
                    spacing: 8
                    Boton { texto: t.tienda && t.tienda.instalada ? Idioma.t("Abrir {nombre}", { nombre: t.tienda.nombre }) : Idioma.t("Instalar"); icono: t.tienda && t.tienda.instalada ? "reproducir" : "descargar"
                            onPulsado: { const id = t.el.id, tn = t.tienda; t.cerrar(); if (tn.instalada) Estado.irA(id); else Estado.ordenes([["juegos", "instalar", tn.id]], true) } }
                    Boton { tipo: "secundario"; texto: Idioma.t("Carpeta"); icono: "carpeta"; onPulsado: { const id = t.el.id; t.cerrar(); Estado.orden(["elemento", "carpeta", id]) } }
                }
                Row {
                    visible: !t.tienda
                    spacing: 8
                    Boton { texto: Idioma.t("Trabajar"); icono: "carpeta"
                            onPulsado: { const id = t.el.id; t.cerrar(); Estado.ordenes([["grupo", "ir", id], ["elemento", "carpeta", id]]) } }
                }

                // ── Una tienda: sus juegos, con sus misiones abiertas; ▷ juega, el nombre abre sus misiones ──
                Seccion { visible: !!t.tienda; titulo: Idioma.t("Sus juegos"); icono: "mando" }
                Repeater {
                    model: t.tienda ? Estado.juegos.filter(j => (j.origen || "").toLowerCase() === t.tienda.id) : []
                    Item {
                        id: jg
                        required property var modelData
                        readonly property int abiertas: ((t.misiones[modelData.id] || {}).misiones || []).filter(x => !x.hecha).length
                        width: col.width; height: 40
                        ClippingRectangle { width: 30; height: 30; radius: 8; color: "transparent"; anchors.verticalCenter: parent.verticalCenter
                            IconoImagen { anchors.fill: parent; source: Estado.iconoJuego(jg.modelData) } }
                        Column { x: 42; anchors.verticalCenter: parent.verticalCenter; width: parent.width - 90
                            Texto { width: parent.width; elide: Text.ElideRight; text: jg.modelData.nombre; estilo: "control"; color: Tema.textoFuerte }
                            Texto { text: jg.abiertas ? Idioma.n(jg.abiertas, "1 misión por hacer", "{n} misiones por hacer") : Idioma.t("Sin misiones · anota una")
                                    estilo: "meta"; color: Tema.textoSecundario } }
                        MouseArea { width: parent.width - 40; height: parent.height; cursorShape: Qt.PointingHandCursor
                                    onClicked: { Jugando.id = jg.modelData.id; t.cerrar(); Estado.abrirPanel("misiones") } }
                        BotonBarraTarjeta { anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; icono: "reproducir"
                                            onPulsado: { t.cerrar(); Estado.jugar(jg.modelData) } }
                    }
                }

                // ── Pendientes (con la palabra de su entorno: Entregas, Tareas…) ──
                Seccion { visible: !t.tienda; titulo: t.tareas; icono: "hecho" }
                Repeater {
                    model: t.tienda ? [] : t.pendientes
                    Item {
                        id: p
                        required property var modelData
                        width: col.width; height: 36
                        Casilla { id: casilla; marcada: !!p.modelData.hecha; anchors.verticalCenter: parent.verticalCenter
                                  onCambiada: v => Estado.orden(["tareas", "hecha", p.modelData.id, v ? "sí" : "no"]) }
                        Texto { x: 34; anchors.verticalCenter: parent.verticalCenter; width: parent.width - 120; elide: Text.ElideRight
                                text: p.modelData.texto; estilo: "control"; color: p.modelData.hecha ? Tema.textoTenue : Tema.textoFuerte
                                font.strikeout: p.modelData.hecha }
                        Texto { anchors.right: parent.right; anchors.rightMargin: 30; anchors.verticalCenter: parent.verticalCenter
                                text: Idioma.fechaCorta(p.modelData.fecha); estilo: "meta"; tabular: true; color: Tema.textoSecundario }
                        MouseArea { x: 26; width: parent.width - 56; height: parent.height; cursorShape: Qt.PointingHandCursor
                                    onClicked: casilla.alternar() }
                        BotonBarraTarjeta { anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; icono: "basura"; pequeno: true
                                            onPulsado: Estado.ordenes([["tareas", "borrar", p.modelData.id]], true) }
                    }
                }
                Row {
                    visible: !t.tienda
                    spacing: 8
                    Campo { id: nuevo; width: col.width - cuando.width - agregar.width - 16
                            pista: Idioma.t("+ {tarea} (Intro)", { tarea: t._tareaSing })
                            onTextoChanged: if (error) error = ""
                            onAceptado: agregar.pulsado() }
                    Campo { id: cuando; width: 148; pista: Idioma.t("AAAA-MM-DD / hoy")
                            onTextoChanged: if (error) error = ""
                            onAceptado: agregar.pulsado() }
                    Boton { id: agregar; mini: true; texto: "+"; enabled: nuevo.texto.trim() !== ""
                            onPulsado: {
                                if (!nuevo.texto.trim()) return
                                Estado.ordenLuego(["tareas", "agregar", nuevo.texto.trim(), cuando.texto.trim() || "-", t.el.id],
                                    (ok, msg) => { if (ok) { nuevo.texto = ""; cuando.texto = ""; nuevo.error = ""; cuando.error = "" } else cuando.error = msg })
                            } }
                }

                // ── Archivos ──
                Seccion { titulo: Idioma.t("Archivos"); icono: "carpeta" }
                Repeater {
                    model: archivos.lista
                    Rectangle {
                        required property string modelData
                        width: col.width; height: 34; radius: 10
                        color: za.containsMouse ? Tema.alfa(Tema.tinte, 0.08) : "transparent"
                        Behavior on color { MovColor { clave: "hover" } }
                        Toque { pulsado: za.pressed; hundir: 0.98 }   // el toque de Aunori (04 §1.8)
                        Icono { x: 6; anchors.verticalCenter: parent.verticalCenter; nombre: "archivo"; lado: 16 }
                        Texto { x: 30; anchors.verticalCenter: parent.verticalCenter; width: parent.width - 36; elide: Text.ElideMiddle
                                text: modelData.split("/").pop(); estilo: "control"; color: Tema.texto }
                        MouseArea { id: za; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                    onClicked: { Quickshell.execDetached(["gio", "open", modelData]); t.cerrar() } }
                    }
                }
                Texto { visible: archivos.lista.length === 0; text: Idioma.t("Su carpeta todavía está vacía."); estilo: "base"; color: Tema.textoSecundario }

                // ── Notas (su «CONTEXTO <nombre>.md») ──
                Seccion { titulo: Idioma.t("Notas"); icono: "estrella"
                          accion: Idioma.t("Editar"); onAccionPulsada: { const id = t.el.id; t.cerrar(); Estado.orden(["elemento", "contexto", id]) } }
                Texto { width: col.width; wrapMode: Text.WordWrap; estilo: "base"; color: Tema.texto
                        text: contexto.inicio || Idioma.t("Aún nada. Anota aquí lo importante de este {elemento}: queda en su contexto, en su carpeta.", { elemento: Idioma.t(t.modelo.elemento || "elemento") }) }
            }
        }
    }

    component Seccion: Item {
        id: s
        property string titulo
        property string icono
        property string accion: ""
        signal accionPulsada()
        width: col.width; height: 28
        Row {
            anchors.verticalCenter: parent.verticalCenter; spacing: 8
            Icono { nombre: s.icono; lado: 15; anchors.verticalCenter: parent.verticalCenter }
            Texto { text: s.titulo; estilo: "control"; font.weight: 700; color: Tema.textoFuerte }
        }
        Texto { visible: s.accion !== ""; anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter
                text: s.accion; estilo: "meta"; color: Tema.acento2
                MouseArea { anchors.fill: parent; anchors.margins: -6; cursorShape: Qt.PointingHandCursor; onClicked: s.accionPulsada() } }
    }
    component BotonBarraTarjeta: Item {
        id: bb
        property string icono
        property bool pequeno: false
        signal pulsado()
        width: pequeno ? 26 : 34; height: width
        scale: zb.pressed ? 0.90 : (zb.containsMouse ? 1.06 : 1)
        Behavior on scale { Mov { clave: zb.pressed ? "pulsar" : "hover"; curvaNombre: zb.pressed ? "calma" : "rebote" } }
        Rectangle { anchors.fill: parent; radius: width / 2; color: Tema.alfa(Tema.tinte, zb.containsMouse ? 0.13 : 0.05)
                    Behavior on color { MovColor { clave: "hover" } } }
        Icono { anchors.centerIn: parent; nombre: bb.icono; lado: bb.pequeno ? 12 : 15 }
        MouseArea { id: zb; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: bb.pulsado() }
    }
}
