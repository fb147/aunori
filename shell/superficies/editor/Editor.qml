// SPDX-License-Identifier: GPL-3.0-or-later
// Editor del modo editar (09 §2.2–§2.3): nace del muelle hasta 1360 × 252, a 12 px del borde, radio 26;
// su contenido aparece 150 ms después. Pestañas a la izquierda; «Deshacer (n)» y «Listo» a la derecha.
// El cuerpo se desplaza en horizontal (también con la rueda vertical). Esc sale.
// Teclado: al abrir recibe el teclado, con el foco en las pestañas (←/→ las cambian).
// Tab y Shift + Tab recorren todo; Ctrl + Tab o Ctrl + 1…6 cambian de pestaña; Intro o Espacio
// hacen; en una ficha, ←/→ pasan a la vecina, Ctrl + ←/→ la mueven y Supr la quita; Ctrl + Z
// deshace; Esc sale. Lo enfocado siempre queda a la vista (el cuerpo se desliza solo).
import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import qs.comun
import qs.controles

PanelWindow {
    id: v
    required property var modelData
    screen: modelData
    readonly property bool abierto: Estado.editando === modelData.name
    visible: abierto || caja.opacity > 0.01
    // al cerrarse sigue visible mientras se desvanece: ya no toma el puntero
    mask: abierto ? null : sinPuntero
    Region { id: sinPuntero }
    WlrLayershell.layer: WlrLayer.Top
    WlrLayershell.namespace: "aunori-editor"
    // Exclusivo: abierto con Super + E, el teclado debe llegar aquí (en Inicio no hay ventanas que lo pidan)
    WlrLayershell.keyboardFocus: abierto ? WlrKeyboardFocus.Exclusive : WlrKeyboardFocus.None
    exclusionMode: ExclusionMode.Ignore
    anchors { bottom: true; left: true; right: true }
    implicitHeight: 252 + 12
    color: "transparent"

    readonly property var mapa: Estado.pantalla(modelData.name)
    readonly property int numero: mapa.entorno || 1
    readonly property var ent: Estado.entorno(numero)
    readonly property var modelo: Estado.modelo(ent.plantilla)
    // el widget «elementos»: en Juegos muestra los juegos (sus elementos son tiendas)
    readonly property string nombreElementos: ent.plantilla === "juegos" ? Idioma.t("Juegos") : Idioma.t(modelo.elementos || "Elementos")
    readonly property var pestanas: [
        { id: "widgets", texto: Idioma.t("Widgets"), icono: "estrella" }, { id: "muelle", texto: Idioma.t("Muelle"), icono: "apps" },
        { id: "lateral", texto: Idioma.t("Barra lateral"), icono: "carpeta" }, { id: "barra", texto: Idioma.t("Barra superior"), icono: "ventana" },
        { id: "paisaje", texto: Idioma.t("Paisaje y fondo"), icono: "sol" }, { id: "atajos", texto: Idioma.t("Atajos"), icono: "teclado" }]
    readonly property int actual: Math.max(0, pestanas.findIndex(p => p.id === Estado.pestanaEditor))
    function pestana(i) { Estado.pestanaEditor = pestanas[(i + pestanas.length) % pestanas.length].id; alCuerpo.restart() }
    // tras mover o quitar con el teclado, a quién vuelve el foco (la ficha se rehace)
    property string recordar: ""
    onAbiertoChanged: { recordar = ""; if (abierto) alAbrir.restart() }
    // al abrir, el teclado llega al editor sin marcar nada: el primer Tab va a las pestañas
    Timer { id: alAbrir; interval: 200; onTriggered: alcance.forceActiveFocus() }
    Timer { id: alCuerpo; interval: 60; onTriggered: { const nx = carga.nextItemInFocusChain(true); if (nx) nx.forceActiveFocus(Qt.TabFocusReason) } }
    // lo enfocado, a la vista: el cuerpo se desliza hasta él
    readonly property Item foco: cuerpo.Window.activeFocusItem
    onFocoChanged: {
        if (!foco || !carga.item) return
        let p = foco
        while (p && p !== carga.item) p = p.parent
        if (!p) return
        const x = foco.mapToItem(carga, 0, 0).x
        if (x < cuerpo.contentX + 8) cuerpo.contentX = Math.max(0, x - 24)
        else if (x + foco.width > cuerpo.contentX + cuerpo.width - 8)
            cuerpo.contentX = Math.min(cuerpo.contentWidth - cuerpo.width, x + foco.width - cuerpo.width + 24)
    }

    FocusScope {
        id: alcance
        anchors.fill: parent
        focus: v.abierto
        Keys.onEscapePressed: Estado.salirEditor()
        Keys.onPressed: ev => {
            const ctrl = ev.modifiers & Qt.ControlModifier
            if (ctrl && (ev.key === Qt.Key_Tab || ev.key === Qt.Key_Backtab)) { v.pestana(v.actual + (ev.key === Qt.Key_Tab && !(ev.modifiers & Qt.ShiftModifier) ? 1 : -1)); ev.accepted = true }
            else if (ctrl && ev.key >= Qt.Key_1 && ev.key <= Qt.Key_6) { v.pestana(ev.key - Qt.Key_1); ev.accepted = true }
            else if (ctrl && ev.key === Qt.Key_Z) { Estado.deshacerEditor(); ev.accepted = true }
        }

        Vidrio {
            id: caja
            anchors.horizontalCenter: parent.horizontalCenter
            y: 0
            width: Math.min(1360, v.width - 24); height: 252
            radio: 26; elevado: true; flotante: true
            // nace del muelle: de 520 × 72 abajo al tamaño completo
            opacity: v.abierto ? 1 : 0
            transformOrigin: Item.Bottom
            scale: v.abierto ? 1 : 0.4
            Behavior on opacity { Mov { clave: v.abierto ? "desvanecer" : "cerrar_ventana"; curvaNombre: v.abierto ? "entra" : "sale" } }
            Behavior on scale { Mov { clave: v.abierto ? "editar" : "cerrar_ventana"; curvaNombre: v.abierto ? "entra" : "sale" } }
            MouseArea { anchors.fill: parent; hoverEnabled: false }

            Item {
                id: dentro
                anchors { fill: parent; margins: 16 }
                opacity: 0
                states: State { when: v.abierto; PropertyChanges { target: dentro; opacity: 1 } }
                transitions: Transition { to: "*"; SequentialAnimation {
                    PauseAnimation { duration: v.abierto ? Tema.tiempo("contenido") : 0 }
                    Mov { property: "opacity"; clave: "desvanecer" } } }

                Row {
                    id: cabeza
                    width: parent.width
                    Pestanas { id: tabs; opciones: v.pestanas; actual: v.actual; onElegido: i => Estado.pestanaEditor = v.pestanas[i].id }
                    Item {   // la ayuda entera si cabe, una corta si no, y nada antes que cortada a la mitad
                        id: ayuda
                        width: Math.max(0, parent.width - tabs.width - fin.width); height: tabs.height
                        readonly property var textos: [Idioma.t("Tab recorre · Ctrl + Tab pestaña · Supr quita · Ctrl + Z deshace · Esc"), Idioma.t("Ctrl + Tab pestaña · Ctrl + Z deshace · Esc")]
                        Texto { id: medLargo; visible: false; text: ayuda.textos[0]; estilo: "meta" }
                        Texto { id: medCorto; visible: false; text: ayuda.textos[1]; estilo: "meta" }
                        Texto { anchors.centerIn: parent; horizontalAlignment: Text.AlignHCenter
                                visible: medCorto.implicitWidth <= ayuda.width - 24
                                text: medLargo.implicitWidth <= ayuda.width - 24 ? ayuda.textos[0] : ayuda.textos[1]
                                estilo: "meta"; color: Tema.textoTenue }
                    }
                    Row {
                        id: fin; spacing: 8
                        Boton { mini: true; tipo: "secundario"; texto: Idioma.t("Deshacer ({n})", { n: Estado.cambiosEditor })
                                enabled: Estado.cambiosEditor > 0; onPulsado: Estado.deshacerEditor() }
                        Boton { mini: true; texto: Idioma.t("Listo"); onPulsado: Estado.salirEditor() }
                    }
                }

                Flickable {
                    id: cuerpo
                    anchors { left: parent.left; right: parent.right; top: cabeza.bottom; bottom: parent.bottom; topMargin: 14 }
                    contentWidth: carga.width; contentHeight: height
                    flickableDirection: Flickable.HorizontalFlick
                    boundsBehavior: Flickable.StopAtBounds
                    clip: true
                    Behavior on contentX { enabled: !cuerpo.dragging; Mov { clave: "hover"; curvaNombre: "entra" } }
                    Loader {
                        id: carga; height: cuerpo.height; active: v.visible
                        sourceComponent: [cWidgets, cMuelle, cLateral, cBarra, cPaisaje, cAtajos][v.actual]
                        onSourceComponentChanged: { cuerpo.contentX = 0; carga.opacity = 0; cargaFade.restart() }
                        NumberAnimation on opacity { id: cargaFade; from: 0; to: 1; duration: Tema.tiempo("contenido"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") }
                    }
                }
                // la rueda desplaza la galería aunque el puntero esté sobre una tarjeta (encima de todo,
                // sin tomar clics; el WheelHandler dentro del Flickable no la recibía)
                MouseArea {
                    anchors.fill: cuerpo; acceptedButtons: Qt.NoButton
                    onWheel: e => { const d = e.angleDelta.y || e.angleDelta.x
                                    cuerpo.contentX = Math.max(0, Math.min(cuerpo.contentWidth - cuerpo.width, cuerpo.contentX - d)) }
                }
                // se desvanece en el borde por donde sigue
                Rectangle {
                    visible: cuerpo.contentX + cuerpo.width < cuerpo.contentWidth - 2
                    anchors { right: parent.right; top: cuerpo.top; bottom: cuerpo.bottom }
                    width: 72
                    gradient: Gradient { orientation: Gradient.Horizontal
                        GradientStop { position: 0; color: Tema.alfa(Tema.vidrioElevado, 0) }
                        GradientStop { position: 1; color: Tema.alfa(Tema.vidrioElevado, 0.55) } }
                }
            }
        }
    }

    // ── Widgets: galería de tarjetas de 176 px ──
    readonly property var catalogo: [
        ["sugerencias", Idioma.t("Sugerencias"), "estrella", Idioma.t("Apps para este entorno"), ["escuela", "trabajo", "personal", "medios", "juegos"]],
        ["proxima-clase", Idioma.t("Próxima clase"), "libro", Idioma.t("La clase que sigue y cuánto falta"), ["escuela"]],
        ["hoy", Idioma.t("Hoy"), "calendario", Idioma.t("Clases, entregas, eventos y tareas del día"), ["escuela"]],
        ["pendientes", Idioma.t("Pendientes"), "hecho", Idioma.t("Entregas y tareas de la semana"), ["escuela", "trabajo", "personal"]],
        ["examenes", Idioma.t("Próximos exámenes"), "calendario", Idioma.t("Los exámenes de todas tus materias, con cuánto falta"), ["escuela"]],
        ["entregas", Idioma.t("Entregas"), "hecho", Idioma.t("Lo que hay que entregar, lo más próximo primero"), ["escuela", "trabajo", "personal"]],
        ["promedios", Idioma.t("Promedios"), "estrella", Idioma.t("El promedio de cada materia"), ["escuela"]],
        ["proyectos", Idioma.t("Proyectos"), "maletin", Idioma.t("Cada proyecto con sus pendientes"), ["trabajo"]],
        ["agenda", Idioma.t("Agenda de hoy"), "calendario", Idioma.t("Los eventos de hoy"), ["personal", "trabajo"]],
        ["seguir-viendo", Idioma.t("Seguir viendo"), "video", Idioma.t("Lo último que viste o escuchaste"), ["medios"]],
        ["biblioteca", Idioma.t("Biblioteca"), "mando", Idioma.t("Tus tiendas, actualizar juegos y el modo juegos"), ["juegos"]],
        ["seguir-jugando", Idioma.t("Seguir jugando"), "mando", Idioma.t("Lo último que jugaste"), ["juegos"]],
        ["elementos", Idioma.t("Elementos"), "carpeta", Idioma.t("Accesos grandes a tus elementos"), ["personal", "medios", "juegos"]],
        ["misiones", Idioma.t("Misiones y notas"), "estrella", Idioma.t("Lo que quieres lograr en cada juego, y tus apuntes"), ["juegos"]],
        ["clima", Idioma.t("Clima"), "sol", Idioma.t("Temperatura, cielo y máximas"), []],
        ["notas", Idioma.t("Notas rápidas"), "lapiz", Idioma.t("Una libreta para este entorno"), []],
        ["sistema", Idioma.t("Sistema"), "pantalla", Idioma.t("CPU, memoria, disco y batería"), []]]
    readonly property var enInicio: (ent.inicio || []).map(x => x.split(":")[0])

    readonly property var nombresTam: ({ "": Idioma.t("Automático"), p: Idioma.t("Pequeño"), m: Idioma.t("Mediano"), g: Idioma.t("Grande") })
    function datosWidget(tipo) { return catalogo.find(x => x[0] === tipo) || [tipo, tipo.charAt(0).toUpperCase() + tipo.slice(1).replace(/-/g, " "), "estrella", "", []] }
    Component { id: cWidgets; PestanaWidgets { ed: v } }

    // ── Muelle: fichas con (−) y flechas; (+) «Fijar app» con búsqueda ──
    Component {
        id: cMuelle
        Row {
            spacing: 12
            readonly property var muelle: v.ent.muelle || []
            readonly property var visibles: Estado.muelleDe(v.numero)
            readonly property var excluidos: {
                const l = muelle.slice()
                visibles.forEach(m => { if (m.app) l.push(m.app); const d = Estado.entrada(m.app); if (d && d.id) l.push(d.id) })
                return l
            }
            Column {
                spacing: 8
                Row {
                    spacing: 8
                    Texto { text: Idioma.t("Muelle de {entorno} · {n} de 12. (−) la quita del muelle; la app sigue instalada.", { entorno: v.ent.nombre, n: parent.parent.parent.visibles.length })
                            estilo: "meta"; color: Tema.textoSecundario; anchors.verticalCenter: parent.verticalCenter }
                    Boton {
                        visible: parent.parent.parent.muelle.length > parent.parent.parent.visibles.length
                        mini: true; tipo: "secundario"; texto: Idioma.t("Limpiar no instaladas")
                        onPulsado: {
                            const vivas = new Set(parent.parent.parent.visibles.map(x => x.clave))
                            const fuera = parent.parent.parent.muelle.filter(k => !vivas.has(k))
                            if (fuera.length) Estado.cambiar(["entorno", "editar", v.ent.id, "muelle", fuera.map(k => "-" + k).join(",")])
                        }
                    }
                }
                Row {
                    spacing: 10
                    Repeater {
                        id: rm
                        model: parent.parent.visibles
                        Ficha {
                            required property var modelData
                            required property int index
                            texto: modelData.nombre; app: modelData.app
                            primero: index === 0; ultimo: index === rm.count - 1
                            quiereFoco: v.recordar === "m:" + modelData.clave
                            onTomoFoco: Qt.callLater(() => v.recordar = "")
                            onQuitar: {
                                const otro = rm.model[index + 1] || rm.model[index - 1]
                                v.recordar = otro ? "m:" + otro.clave : ""
                                Estado.cambiar(["entorno", "editar", v.ent.id, "muelle", "-" + modelData.clave])
                            }
                            onMover: d => {
                                v.recordar = "m:" + modelData.clave
                                const l = (v.ent.muelle || []).slice(), otra = rm.model[index + d].clave
                                const a = l.indexOf(modelData.clave), b = l.indexOf(otra)
                                l[a] = otra; l[b] = modelData.clave
                                Estado.cambiar(["entorno", "editar", v.ent.id, "muelle", l.join(",")])
                            }
                        }
                    }
                }
            }
            SelectorApps {
                visible: muelle.length < 12
                excluir: excluidos; numero: v.numero
                plantilla: v.ent.plantilla || ""; nombreEntorno: v.ent.nombre || ""
                onElegida: id => Estado.cambiar(["entorno", "editar", v.ent.id, "muelle", "+" + id])
            }
            Texto { visible: muelle.length >= 12; width: 260; wrapMode: Text.WordWrap; estilo: "base"; color: Tema.textoSecundario
                    text: Idioma.t("El muelle está lleno · Quita una app para fijar otra.") }
        }
    }

    // ── Barra lateral: elementos con (−) y flechas; (+) «Agregar <uno>» ──
    Component {
        id: cLateral
        Column {
            spacing: 8
            readonly property var suyos: Estado.elementosDe(v.numero)
            Texto { text: Idioma.t("(−) lo quita del entorno; su carpeta y sus archivos se quedan."); estilo: "meta"; color: Tema.textoSecundario }
            Row {
                spacing: 10
                Repeater {
                    model: parent.parent.suyos
                    Ficha {
                        required property var modelData
                        required property int index
                        texto: modelData.nombre; sigla: modelData.sigla; colorFicha: Tema.elemento(modelData.color)
                        primero: index === 0; ultimo: index === parent.parent.suyos.length - 1
                        quiereFoco: v.recordar === "l:" + modelData.id
                        onTomoFoco: Qt.callLater(() => v.recordar = "")
                        onQuitar: Estado.formulario = { tipo: "quitar-elemento", id: modelData.id, pantalla: v.modelData.name }
                        onMover: d => {
                            v.recordar = "l:" + modelData.id
                            const l = parent.parent.suyos.map(x => x.id); const j = index + d
                            l.splice(j, 0, l.splice(index, 1)[0])
                            Estado.cambiar(["elemento", "ordenar", v.ent.id, l.join(",")])
                        }
                    }
                }
                BotonMas { etiqueta: Idioma.t(v.modelo.agregar || "Agregar elemento"); etiquetaFija: true
                           onPulsado: Estado.formulario = { tipo: "elemento", entorno: v.numero, pantalla: v.modelData.name } }
            }
            // Propuestas de la plantilla: un clic y ya está, con su carpeta y subcarpetas
            Row {
                readonly property var libres: (v.modelo.propuestas || []).map(n => Idioma.t(n)).filter(n => !parent.suyos.some(x => x.nombre.toLowerCase() === n.toLowerCase()))
                visible: libres.length > 0
                spacing: 8
                Texto { text: Idioma.t("Propuestas:"); estilo: "meta"; color: Tema.textoSecundario; anchors.verticalCenter: parent.verticalCenter }
                Repeater {
                    model: parent.libres.slice(0, 8)
                    Chip { required property string modelData; texto: "+ " + modelData
                           onPulsado: Estado.cambiar(["elemento", "agregar", v.ent.id, modelData]) }
                }
            }
        }
    }

    // ── Barra superior: lo fijo y los botones opcionales ──
    Component {
        id: cBarra
        Row {
            spacing: 24
            Column {
                width: 420; spacing: 6
                Texto { text: Idioma.t("Siempre a la vista"); estilo: "control"; font.weight: 700; color: Tema.textoFuerte }
                Texto { width: parent.width; wrapMode: Text.WordWrap; estilo: "base"; color: Tema.texto
                        text: Idioma.t("A la izquierda, el entorno y tus grupos; al centro, la isla con la hora; a la derecha, el estado del equipo. Son la base y no se quitan.") }
            }
            Column {
                width: 380; spacing: 10
                Texto { text: Idioma.t("Botones opcionales"); estilo: "control"; font.weight: 700; color: Tema.textoFuerte }
                Repeater {
                    model: [["atajos", Idioma.t("Atajos"), "teclado"], ["apagado", Idioma.t("Apagado"), "apagado"]]
                    Row { required property var modelData; spacing: 10
                          Icono { nombre: modelData[2]; lado: 18; anchors.verticalCenter: parent.verticalCenter }
                          Texto { text: modelData[1]; estilo: "base"; color: Tema.texto; width: 240; anchors.verticalCenter: parent.verticalCenter }
                          Interruptor { encendido: ((Estado.ajustes.apariencia || {}).botones || {})[modelData[0]] !== false
                                        onCambiado: x => Estado.cambiar(["apariencia", "boton", modelData[0], x ? "sí" : "no"]) } }
                }
            }
        }
    }
    FileView { id: fFuente; path: v.visible ? Quickshell.shellDir + "/../tema/paletas/fuente.json" : ""; printErrors: false }
    readonly property var paisajes: { try { return JSON.parse(fFuente.text()).paisajes } catch (e) { return {} } }
    Component {
        id: cPaisaje
        Row {
            id: filaPaisaje
            spacing: 14
            // en una pantalla angosta (escala 2.0: 1280 px) los paisajes se achican antes que los efectos se salgan
            readonly property real anchoPaisaje: Math.max(96, Math.min(124, (caja.width - 32 - 250 - 2 * 14 - 4 * 14
                                                  - Math.max(segEfectos.natural, segAcento.natural) - 6 - 14) / 5))
            Repeater {
                model: ["tierra", "pradera", "bosque", "mar", "montana"]
                MiniPaisaje { required property string modelData; width: filaPaisaje.anchoPaisaje; datos: v.paisajes[modelData] || {}; elegido: Tema.paisaje === modelData
                              onPulsado: Estado.cambiar(["apariencia", "paisaje", modelData]) }
            }
            Column {
                spacing: 8; width: 250
                Repeater {
                    model: [[Idioma.t("Cambia cada día"), "diario", "diario"], [Idioma.t("Los colores siguen la hora"), "sigue_hora", "hora"], [Idioma.t("Fondo vivo"), "profundidad", "profundidad"]]
                    Row { required property var modelData
                          Texto { text: modelData[0]; estilo: "base"; color: Tema.texto; width: 196; anchors.verticalCenter: parent.verticalCenter }
                          Interruptor { encendido: (Estado.ajustes.apariencia || {})[modelData[1]] !== false
                                        onCambiado: x => Estado.cambiar(["apariencia", modelData[2], x ? "sí" : "no"]) } }
                }
            }
            Column {
                id: colEfectos
                spacing: 8
                width: Math.max(170, caja.width - 32 - x)
                Texto { text: Idioma.t("Efectos"); estilo: "meta"; font.weight: 700; color: Tema.textoSecundario }
                Segmentado { id: segEfectos; anchoMax: colEfectos.width
                             readonly property var niveles: ["fuerte", "equilibrado", "suave", "ninguno"]
                             opciones: [Idioma.t("Fuerte"), Idioma.t("Equilibrado"), Idioma.t("Suave"), Idioma.t("Ninguno")]
                             actual: Math.max(0, niveles.indexOf((Estado.ajustes.apariencia || {}).efectos || "fuerte"))
                             onElegido: i => Estado.cambiar(["apariencia", "luz", niveles[i]]) }
                Texto { text: Idioma.t("Acento"); estilo: "meta"; font.weight: 700; color: Tema.textoSecundario }
                Segmentado { id: segAcento; anchoMax: colEfectos.width
                             readonly property var vs: ((v.paisajes[Tema.paisaje] || {}).variantes || [])
                             opciones: [Idioma.t("Original")].concat(vs.map(x => Idioma.t(x.nombre))); actual: Tema.variante
                             onElegido: i => Estado.cambiar(["apariencia", "variante", String(i)]) }
            }
        }
    }

    // ── Atajos: resumen y botones ──
    Component {
        id: cAtajos
        Row {
            spacing: 20
            Column {
                width: 460; spacing: 8
                Texto { text: Idioma.n(Estado.atajos.length, "1 atajo", "{n} atajos") + " · " + Idioma.n(Estado.atajos.filter(a => a.origen === "propio").length, "1 propio", "{n} propios")
                        estilo: "control"; font.weight: 700; color: Tema.textoFuerte }
                Texto { width: parent.width; wrapMode: Text.WordWrap; estilo: "base"; color: Tema.texto
                        text: Idioma.t("Asigna una tecla a una app, una carpeta, una página o una acción de Aunori. Funciona al instante.") }
                Row {
                    spacing: 8
                    Boton { mini: true; tipo: "secundario"; texto: Idioma.t("Abrir Atajos"); onPulsado: { Estado.salirEditor(); Estado.abrirPanel("atajos") } }
                    Boton { mini: true; texto: Idioma.t("+ Agregar uno"); onPulsado: { Estado.salirEditor(); Estado.atajosAgregar = true; Estado.abrirPanel("atajos") } }
                }
            }
            Column {   // los que más sirven en este entorno, con sus teclas
                spacing: 7
                Texto { text: Idioma.t("Los que más sirven en {entorno}", { entorno: v.ent.nombre }); estilo: "control"; font.weight: 700; color: Tema.textoFuerte }
                Grid { columns: 2; columnSpacing: 20; rowSpacing: 8
                Repeater {
                    // de la lista real (con las teclas que la persona eligió), sin aclaraciones
                    model: ["apps", "inicio", "anterior", v.ent.plantilla === "juegos" ? "misiones" : "a-libre", "editar-inicio"]
                        .map(id => Estado.atajos.find(a => a.id === id)).filter(a => a && a.activo && a.teclas)
                        .map(a => [a.teclas.split(" · ")[0].replace(/ \(.*\)/, ""), Idioma.t(a.nombre.split(/[;(]/)[0].trim())])
                    Row { required property var modelData; spacing: 10
                        Row { spacing: 4
                              Repeater { model: parent.parent.modelData[0].split(" + "); Tecla { required property string modelData; texto: modelData } } }
                        Texto { text: modelData[1]; estilo: "base"; color: Tema.texto; anchors.verticalCenter: parent.verticalCenter }
                    }
                } }
            }
        }
    }
}
