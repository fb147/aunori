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
    readonly property string nombreElementos: ent.plantilla === "juegos" ? "Juegos" : (modelo.elementos || "Elementos")
    readonly property var pestanas: [
        { id: "widgets", texto: "Widgets", icono: "estrella" }, { id: "muelle", texto: "Muelle", icono: "apps" },
        { id: "lateral", texto: "Barra lateral", icono: "carpeta" }, { id: "barra", texto: "Barra superior", icono: "ventana" },
        { id: "paisaje", texto: "Paisaje y fondo", icono: "sol" }, { id: "atajos", texto: "Atajos", icono: "teclado" }]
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
                        readonly property var textos: ["Tab recorre · Ctrl + Tab pestaña · Supr quita · Ctrl + Z deshace · Esc", "Ctrl + Tab pestaña · Ctrl + Z deshace · Esc"]
                        Texto { id: medLargo; visible: false; text: ayuda.textos[0]; estilo: "meta" }
                        Texto { id: medCorto; visible: false; text: ayuda.textos[1]; estilo: "meta" }
                        Texto { anchors.centerIn: parent; horizontalAlignment: Text.AlignHCenter
                                visible: medCorto.implicitWidth <= ayuda.width - 24
                                text: medLargo.implicitWidth <= ayuda.width - 24 ? ayuda.textos[0] : ayuda.textos[1]
                                estilo: "meta"; color: Tema.textoTenue }
                    }
                    Row {
                        id: fin; spacing: 8
                        Boton { mini: true; tipo: "secundario"; texto: "Deshacer (" + Estado.cambiosEditor + ")"
                                enabled: Estado.cambiosEditor > 0; onPulsado: Estado.deshacerEditor() }
                        Boton { mini: true; texto: "Listo"; onPulsado: Estado.salirEditor() }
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
        ["sugerencias", "Sugerencias", "estrella", "Propuestas de apps y orden para el entorno", ["escuela", "trabajo", "personal", "medios", "juegos"]],
        ["proxima-clase", "Próxima clase", "libro", "La clase que sigue y cuánto falta", ["escuela"]],
        ["hoy", "Hoy", "calendario", "Clases, entregas, eventos y tareas del día", ["escuela"]],
        ["pendientes", "Pendientes", "hecho", "Entregas y tareas de la semana", ["escuela", "trabajo", "personal"]],
        ["examenes", "Próximos exámenes", "calendario", "Los exámenes de todas tus materias, con cuánto falta", ["escuela"]],
        ["entregas", "Entregas", "hecho", "Lo que hay que entregar, lo más próximo primero", ["escuela", "trabajo", "personal"]],
        ["promedios", "Promedios", "estrella", "El promedio de cada materia", ["escuela"]],
        ["proyectos", "Proyectos", "maletin", "Cada proyecto con sus pendientes", ["trabajo"]],
        ["agenda", "Agenda de hoy", "calendario", "Los eventos de hoy", ["personal", "trabajo"]],
        ["seguir-viendo", "Seguir viendo", "video", "Lo último que viste o escuchaste", ["medios"]],
        ["biblioteca", "Biblioteca", "mando", "Tus tiendas, actualizar juegos y el modo juegos", ["juegos"]],
        ["seguir-jugando", "Seguir jugando", "mando", "Lo último que jugaste", ["juegos"]],
        ["elementos", "Elementos", "carpeta", "Accesos grandes a tus elementos", ["personal", "medios", "juegos"]],
        ["misiones", "Misiones y notas", "estrella", "Lo que quieres lograr en cada juego, y tus apuntes", ["juegos"]],
        ["clima", "Clima", "sol", "Temperatura, cielo y máximas", []],
        ["notas", "Notas rápidas", "lapiz", "Una libreta para este entorno", []],
        ["sistema", "Sistema", "pantalla", "CPU, memoria, disco y batería", []]]
    readonly property var enInicio: (ent.inicio || []).map(x => x.split(":")[0])

    readonly property var nombresTam: ({ "": "Automático", p: "Pequeño", m: "Mediano", g: "Grande" })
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
                    Texto { text: "Muelle de " + v.ent.nombre + " · " + parent.parent.parent.visibles.length + " de 12. (−) la quita del muelle; la app sigue instalada."
                            estilo: "meta"; color: Tema.textoSecundario; anchors.verticalCenter: parent.verticalCenter }
                    Boton {
                        visible: parent.parent.parent.muelle.length > parent.parent.parent.visibles.length
                        mini: true; tipo: "secundario"; texto: "Limpiar no instaladas"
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
                    text: "El muelle está lleno · Quita una app para fijar otra." }
        }
    }

    // ── Barra lateral: elementos con (−) y flechas; (+) «Agregar <uno>» ──
    Component {
        id: cLateral
        Column {
            spacing: 8
            readonly property var suyos: Estado.elementosDe(v.numero)
            Texto { text: "(−) lo quita del entorno; su carpeta y sus archivos se quedan."; estilo: "meta"; color: Tema.textoSecundario }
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
                BotonMas { etiqueta: v.modelo.agregar; etiquetaFija: true
                           onPulsado: Estado.formulario = { tipo: "elemento", entorno: v.numero, pantalla: v.modelData.name } }
            }
            // Propuestas de la plantilla: un clic y ya está, con su carpeta y subcarpetas
            Row {
                readonly property var libres: (v.modelo.propuestas || []).filter(n => !parent.suyos.some(x => x.nombre === n))
                visible: libres.length > 0
                spacing: 8
                Texto { text: "Propuestas:"; estilo: "meta"; color: Tema.textoSecundario; anchors.verticalCenter: parent.verticalCenter }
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
                Texto { text: "Siempre a la vista"; estilo: "control"; font.weight: 700; color: Tema.textoFuerte }
                Texto { width: parent.width; wrapMode: Text.WordWrap; estilo: "base"; color: Tema.texto
                        text: "A la izquierda, el entorno y tus grupos; al centro, la isla con la hora; a la derecha, el estado del equipo. Son la base y no se quitan." }
            }
            Column {
                width: 380; spacing: 10
                Texto { text: "Botones opcionales"; estilo: "control"; font.weight: 700; color: Tema.textoFuerte }
                Repeater {
                    model: [["atajos", "Atajos", "teclado"], ["apagado", "Apagado", "apagado"]]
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
                    model: [["Cambia cada día", "diario", "diario"], ["Los colores siguen la hora", "sigue_hora", "hora"], ["Fondo vivo", "profundidad", "profundidad"]]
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
                Texto { text: "Efectos"; estilo: "meta"; font.weight: 700; color: Tema.textoSecundario }
                Segmentado { id: segEfectos; anchoMax: colEfectos.width
                             readonly property var niveles: ["fuerte", "equilibrado", "suave", "ninguno"]
                             opciones: ["Fuerte", "Equilibrado", "Suave", "Ninguno"]
                             actual: Math.max(0, niveles.indexOf((Estado.ajustes.apariencia || {}).efectos || "fuerte"))
                             onElegido: i => Estado.cambiar(["apariencia", "luz", niveles[i]]) }
                Texto { text: "Acento"; estilo: "meta"; font.weight: 700; color: Tema.textoSecundario }
                Segmentado { id: segAcento; anchoMax: colEfectos.width
                             readonly property var vs: ((v.paisajes[Tema.paisaje] || {}).variantes || [])
                             opciones: ["Original"].concat(vs.map(x => x.nombre)); actual: Tema.variante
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
                Texto { text: Estado.atajos.length + " atajos · " + Estado.atajos.filter(a => a.origen === "propio").length + " propios"
                        estilo: "control"; font.weight: 700; color: Tema.textoFuerte }
                Texto { width: parent.width; wrapMode: Text.WordWrap; estilo: "base"; color: Tema.texto
                        text: "Asigna una tecla a una app, una carpeta, una página o una acción de Aunori. Funciona al instante." }
                Row {
                    spacing: 8
                    Boton { mini: true; tipo: "secundario"; texto: "Abrir Atajos"; onPulsado: { Estado.salirEditor(); Estado.abrirPanel("atajos") } }
                    Boton { mini: true; texto: "+ Agregar uno"; onPulsado: { Estado.salirEditor(); Estado.atajosAgregar = true; Estado.abrirPanel("atajos") } }
                }
            }
            Column {   // los que más sirven en este entorno, con sus teclas
                spacing: 7
                Texto { text: "Los que más sirven en " + v.ent.nombre; estilo: "control"; font.weight: 700; color: Tema.textoFuerte }
                Grid { columns: 2; columnSpacing: 20; rowSpacing: 8
                Repeater {
                    // de la lista real (con las teclas que la persona eligió), sin aclaraciones
                    model: ["apps", "inicio", "anterior", v.ent.plantilla === "juegos" ? "misiones" : "a-libre", "editar-inicio"]
                        .map(id => Estado.atajos.find(a => a.id === id)).filter(a => a && a.activo && a.teclas)
                        .map(a => [a.teclas.split(" · ")[0].replace(/ \(.*\)/, ""), a.nombre.split(/[;(]/)[0].trim()])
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
