// SPDX-License-Identifier: GPL-3.0-or-later
// Los widgets de Inicio que trae cada plantilla (06 §2), según su «tipo». Leen lo que ya existe:
// elementos.json y sus horarios, los juegos instalados y los videos recientes.
import QtQuick
import Quickshell.Widgets
import Quickshell.Io
import Quickshell
import qs.comun
import qs.controles

Tarjeta {
    id: w
    property string tipo
    property int entorno: 1
    property string pantalla
    property var elemento: null     // en el Inicio de un elemento: solo lo suyo
    property int llegada: 0
    property var videos: []
    readonly property string _carpeta: elemento && elemento.carpeta ? elemento.carpeta.replace(/^~/, Quickshell.env("HOME")) : ""
    readonly property var videosAqui: _carpeta ? videos.filter(v => String(v.ruta || "").indexOf(_carpeta + "/") === 0) : videos
    readonly property var ent: Estado.entorno(entorno)
    readonly property var modelo: Estado.modelo(ent.plantilla)
    readonly property var elementos: Estado.elementosDe(entorno)
    readonly property var _tiendaEl: elemento ? Estado.tiendaDe(elemento) : null
    readonly property var juegosLista: !deJuegos ? [] : elemento ? (_tiendaEl ? Estado.juegos.filter(j => (j.origen || "").toLowerCase() === _tiendaEl.id) : []) : Estado.juegos

    readonly property var nombres: ({
        agenda: Idioma.t("Agenda de hoy"), hoy: Idioma.t("Hoy"), "proxima-clase": Idioma.t("Próxima clase"),
        pendientes: Idioma.t("Pendientes"), elementos: Idioma.t("Elementos"), proyectos: Idioma.t("Proyectos"), colecciones: Idioma.t("Colecciones"),
        sugerencias: Idioma.t("Sugerencias"), "seguir-viendo": Idioma.t("Seguir viendo"), "seguir-jugando": Idioma.t("Seguir jugando"),
        biblioteca: Idioma.t("Biblioteca"), clima: Idioma.t("Clima"), notas: Idioma.t("Notas rápidas"), sistema: Idioma.t("Sistema"),
        examenes: Idioma.t("Próximos exámenes"), entregas: Idioma.t("Entregas"), misiones: Idioma.t("Misiones y notas"),
        promedios: Idioma.t("Promedios"), promedio: Idioma.t("Promedio"), carpetas: Idioma.t("Carpetas"),
        mes: Idioma.t("Mes"), recientes: Idioma.t("Archivos recientes"), sonando: Idioma.t("Sonando"), concentracion: Idioma.t("Concentración"), rumbo: Idioma.t("Hacia dónde va")
    })
    readonly property var iconos: ({ agenda: "calendario", hoy: "calendario", "proxima-clase": "libro", pendientes: "hecho",
        elementos: "carpeta", proyectos: "maletin", colecciones: "estrella", sugerencias: "estrella",
        "seguir-viendo": "video", "seguir-jugando": "mando", biblioteca: "mando", clima: "sol", notas: "lapiz", sistema: "pantalla",
        examenes: "calendario", entregas: "hecho", misiones: "estrella", promedios: "estrella", promedio: "estrella", carpetas: "carpeta",
        mes: "calendario", recientes: "archivo", sonando: "musica", concentracion: "reloj", rumbo: "lugar" })
    // «Entregas» es de la escuela: cada plantilla dice cómo llama a sus tareas
    titulo: tipo === "entregas" ? modelo.tareas :
            deJuegos ? (elemento ? Idioma.t("Juegos de {nombre}", { nombre: elemento.nombre }) : Idioma.t("Juegos"))
                     : tipo === "elementos" ? Idioma.t(modelo.elementos || "Elementos") : (nombres[tipo] || tipo)
    icono: deJuegos ? "mando" : (iconos[tipo] || "")

    onVisibleChanged: if (visible && (tipo === "seguir-jugando" || tipo === "biblioteca" || tipo === "misiones" || deJuegos)) Estado.contarJuegos()
    readonly property bool deLista: ["agenda", "hoy", "proxima-clase"].indexOf(tipo) >= 0
    readonly property bool deElementos: ["elementos", "proyectos", "colecciones"].indexOf(tipo) >= 0 && !deJuegos
    // En Juegos, «elementos» son los juegos instalados, detectados solos como en su barra lateral
    readonly property bool deJuegos: tipo === "elementos" && ent.plantilla === "juegos"
    readonly property var recientes: Estado.juegos.filter(j => (j.ultimo || 0) > 0).sort((a, b) => b.ultimo - a.ultimo).slice(0, 3)

    Column {
        width: parent.width
        spacing: 10

        // ── Agenda, hoy, próxima clase ──
        Loader { active: w.deLista; visible: active; width: parent.width
                 sourceComponent: WidgetDia { tipo: w.tipo; entorno: w.entorno; pantalla: w.pantalla; elemento: w.elemento } }

        // ── Elementos, proyectos, colecciones: sus fichas ──
        Flow {
            id: fichas
            visible: w.deElementos
            width: parent.width; spacing: 6
            // con pocos, tres por fila y su nombre entero en dos líneas; con muchos, más juntos
            readonly property real celda: w.elementos.length > 8 ? Tema.ancho(60) : Math.max(Tema.ancho(60), Math.floor((width - 2 * spacing) / 3))
            Repeater {
                model: w.deElementos ? w.elementos : []
                Column {
                    id: c
                    required property var modelData
                    spacing: 4; width: fichas.celda
                    Rectangle {
                        id: cara
                        anchors.horizontalCenter: parent.horizontalCenter
                        width: 44; height: 44; radius: 14
                        readonly property color b: Tema.elemento(c.modelData.color)
                        gradient: Gradient {
                            GradientStop { position: 0; color: Tema.mezcla(cara.b, Tema.blanco, 0.30 * Tema.luz) }
                            GradientStop { position: 1; color: Tema.mezcla(cara.b, Tema.fondo, 0.30) }
                        }
                        border.width: 1; border.color: Tema.alfa(Tema.blanco, 0.28)
                        scale: z.pressed ? 0.93 : (z.containsMouse ? 1.06 : 1)
                        Behavior on scale { Mov { clave: z.pressed ? "pulsar" : "hover"; curvaNombre: z.pressed ? "calma" : "rebote" } }
                        Texto { anchors.centerIn: parent; text: c.modelData.sigla; estilo: "control"; font.weight: 700; color: Tema.blanco }
                        MouseArea { id: z; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                    onClicked: Estado.orden(["grupo", "ir", c.modelData.id]) }
                    }
                    Texto { width: parent.width; horizontalAlignment: Text.AlignHCenter; elide: Text.ElideRight
                            wrapMode: Text.WrapAtWordBoundaryOrAnywhere; maximumLineCount: 2; lineHeight: 0.9
                            text: c.modelData.nombre; estilo: "meta"; color: Tema.texto }
                }
            }
            BotonMas {
                etiqueta: w.elementos.length ? "" : Idioma.t(w.modelo.agregar || "Agregar elemento")
                etiquetaFija: true
                onPulsado: Estado.formulario = { tipo: "elemento", entorno: w.entorno, pantalla: w.pantalla }
            }
        }

        // ── Pendientes, entregas, exámenes y promedios ──
        Loader { active: ["pendientes", "entregas", "examenes"].indexOf(w.tipo) >= 0; visible: active; width: parent.width
                 sourceComponent: WidgetPendientes { width: w.width - 36; tipo: w.tipo; entorno: w.entorno; elemento: w.elemento } }
        Loader { active: w.tipo === "promedio" || w.tipo === "promedios"; visible: active; width: parent.width
                 sourceComponent: WidgetEscolar { width: w.width - 36; tipo: w.tipo; entorno: w.entorno; elemento: w.elemento } }
        // ── Biblioteca de Juegos: tiendas, «Actualizar» y modo juegos ──
        Loader { active: w.tipo === "biblioteca"; visible: active; width: parent.width
                 sourceComponent: WidgetBiblioteca { width: w.width - 36; pantalla: w.pantalla } }
        // ── Misiones y notas de cada juego ──
        Loader { active: w.tipo === "misiones"; visible: active; width: parent.width
                 sourceComponent: WidgetMisiones { width: w.width - 36; elemento: w.elemento } }
        // ── Objetivo, meta de ahora y qué sigue de un proyecto ──
        Loader { active: w.tipo === "rumbo"; visible: active; width: parent.width
                 sourceComponent: WidgetRumbo { width: w.width - 36; elemento: w.elemento } }
        // ── Carpetas de un elemento ──
        Loader { active: w.tipo === "carpetas"; visible: active; width: parent.width
                 sourceComponent: WidgetCarpetas { width: w.width - 36; elemento: w.elemento; llegada: w.llegada } }
        // ── Juegos instalados (en el entorno Juegos) ──
        Flow {
            visible: w.deJuegos
            width: parent.width; spacing: 10
            Repeater {
                // en el Inicio de una tienda, solo los suyos
                model: w.juegosLista
                Column {
                    id: cj
                    required property var modelData
                    spacing: 4; width: 64
                    Item {
                        anchors.horizontalCenter: parent.horizontalCenter
                        width: 48; height: 48
                        scale: zj.pressed ? 0.93 : (zj.containsMouse ? 1.06 : 1)
                        Behavior on scale { Mov { clave: zj.pressed ? "pulsar" : "hover"; curvaNombre: zj.pressed ? "calma" : "rebote" } }
                        ClippingRectangle {
                            anchors.fill: parent; radius: 10; color: "transparent"
                            IconoImagen { anchors.fill: parent; source: Estado.iconoJuego(cj.modelData) }
                        }
                        // clic: jugar; clic derecho: sus misiones y notas
                        MouseArea { id: zj; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                    acceptedButtons: Qt.LeftButton | Qt.RightButton
                                    onClicked: m => { if (m.button === Qt.RightButton) { Jugando.id = cj.modelData.id; Estado.abrirPanel("misiones") }
                                                      else Estado.jugar(cj.modelData) } }
                    }
                    // en dos líneas: «Hollow Knight» entero en vez de «Hollow K…»
                    Texto { width: parent.width; horizontalAlignment: Text.AlignHCenter; elide: Text.ElideRight
                            wrapMode: Text.WrapAtWordBoundaryOrAnywhere; maximumLineCount: 2; lineHeight: 0.9
                            text: cj.modelData.nombre; estilo: "meta"; color: Tema.texto }
                }
            }
        }
        Texto {
            visible: w.deJuegos && w.juegosLista.length === 0
            width: parent.width; wrapMode: Text.WordWrap; estilo: "base"; color: Tema.textoSecundario
            text: w.elemento ? Idioma.t("Aún no tienes juegos de {nombre} instalados.", { nombre: w.elemento.nombre })
                             : Idioma.t("Tus juegos aparecen aquí solos al instalarlos (Steam, Heroic, Lutris…).")
        }

        // ── Seguir jugando y seguir viendo: lo último, con un toque para volver ──
        Process { id: leeVideos; running: w.tipo === "seguir-viendo" && w.visible; command: ["aunori", "ajustes", "videos", "--json"]
                  stdout: StdioCollector { onStreamFinished: { try { w.videos = JSON.parse(text).datos.videos || [] } catch (x) { } } } }
        Repeater {
            model: w.tipo === "seguir-jugando" ? w.recientes : w.tipo === "seguir-viendo" ? w.videosAqui.slice(0, 3) : []
            Rectangle {
                id: fr
                required property var modelData
                readonly property bool esJuego: w.tipo === "seguir-jugando"
                width: parent.width; height: 52; radius: 14
                Toque { pulsado: zr.pressed; hundir: 0.98 }   // el toque de Aunori (04 §1.8)
                color: Tema.alfa(Tema.tinte, zr.containsMouse ? 0.12 : 0.05)
                Behavior on color { MovColor { clave: "hover" } }
                ClippingRectangle {
                    x: 10; anchors.verticalCenter: parent.verticalCenter; width: 34; height: 34; radius: 10
                    color: "transparent"; visible: fr.esJuego
                    IconoImagen { anchors.fill: parent; source: fr.esJuego ? Estado.iconoJuego(fr.modelData) : "" }
                }
                Icono { x: 16; anchors.verticalCenter: parent.verticalCenter; visible: !fr.esJuego; nombre: fr.modelData.tipo === "audio" ? "musica" : "video"; lado: 22 }
                Column {
                    anchors { left: parent.left; leftMargin: 54; right: jugar.left; rightMargin: 8; verticalCenter: parent.verticalCenter }
                    Texto { width: parent.width; elide: Text.ElideRight; text: fr.modelData.nombre; estilo: "control"; color: Tema.textoFuerte }
                    Texto { width: parent.width; elide: Text.ElideRight; estilo: "meta"; color: Tema.textoSecundario
                            text: fr.esJuego ? Idioma.t("Jugado {cuando}", { cuando: Fechas.hace(fr.modelData.ultimo) })
                                : fr.modelData.tipo === "audio" ? Idioma.t("Escuchado {cuando}", { cuando: Fechas.hace(Date.parse(fr.modelData.cuando) / 1000) })
                                : Idioma.t("Visto {cuando}", { cuando: Fechas.hace(Date.parse(fr.modelData.cuando) / 1000) }) }
                }
                Icono { id: jugar; nombre: "reproducir"; lado: 18
                        anchors { right: parent.right; rightMargin: 14; verticalCenter: parent.verticalCenter }
                        transform: Translate { x: zr.containsMouse ? 2 : 0; Behavior on x { Mov { clave: "hover" } } } }
                MouseArea { id: zr; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                            onClicked: fr.esJuego ? Estado.jugar(fr.modelData) : Abrir.cosa(fr.modelData.ruta) }
            }
        }
        Texto {
            visible: (w.tipo === "seguir-jugando" && w.recientes.length === 0) || (w.tipo === "seguir-viendo" && w.videosAqui.length === 0)
            width: parent.width; wrapMode: Text.WordWrap; estilo: "base"; color: Tema.textoSecundario
            text: w.tipo === "seguir-viendo"
                ? (w.elemento ? Idioma.t("Lo último que veas de {nombre} aparece aquí, para seguir donde lo dejaste.", { nombre: w.elemento.nombre })
                              : Idioma.t("Aquí aparece lo último que viste, para seguir donde lo dejaste."))
                : Idioma.t("Aquí aparece lo último que jugaste.")
        }

        // ── Clima (09 §2.4): temperatura, cielo y máximas; sin ciudad, «Elegir ciudad» ──
        Loader { active: w.tipo === "clima"; visible: active; width: parent.width; sourceComponent: WidgetClima { } }
        // ── Notas rápidas: libreta del entorno, guardada 500 ms después de dejar de escribir ──
        Loader { active: w.tipo === "notas"; visible: active; width: parent.width; sourceComponent: WidgetNotas { entorno: w.elemento ? w.ent.id + "-" + w.elemento.id : w.ent.id } }
        // ── Sistema: CPU, memoria, disco y batería, cada 5 s solo mientras está a la vista ──
        Loader { active: w.tipo === "sistema"; visible: active; width: parent.width; sourceComponent: WidgetSistema { vivo: w.visible } }

        // ── El mes, lo último que se tocó, lo que suena y un rato de concentración ──
        Loader { active: w.tipo === "mes"; visible: active; width: parent.width; sourceComponent: WidgetMes { elemento: w.elemento } }
        Loader { active: w.tipo === "recientes"; visible: active; width: parent.width; sourceComponent: WidgetRecientes { donde: w._carpeta || w.ent.id; llegada: w.llegada } }
        Loader { active: w.tipo === "sonando"; visible: active; width: parent.width; sourceComponent: WidgetSonando { } }
        Loader { active: w.tipo === "concentracion"; visible: active; width: parent.width; sourceComponent: WidgetConcentracion { } }

        // ── Sugerencias (06 §2.1): proponen, nunca hacen solas ──
        Sugerencias { visible: w.tipo === "sugerencias"; width: parent.width; entorno: w.entorno; pantalla: w.pantalla }
    }
}
