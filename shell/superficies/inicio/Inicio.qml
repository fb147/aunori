// SPDX-License-Identifier: GPL-3.0-or-later
// Inicio (05 §10): la portada del entorno de esta pantalla, sobre el fondo y bajo las ventanas.
// Nunca tiene ventanas. Saludo con la fecha, el clima y lo próximo de hoy, y los widgets de la
// plantilla, acomodados sin huecos, que entran en cascada cada vez que se llega. En un escritorio vacío
// (no Inicio) muestra solo una tarjeta discreta: «Escritorio 2 de Álgebra».
import QtQuick
import Quickshell
import Quickshell.Hyprland
import Quickshell.Io
import Quickshell.Wayland
import qs.comun
import qs.controles
import "../../comun/encaje.js" as Calculo

PanelWindow {
    id: v
    required property var modelData
    screen: modelData
    WlrLayershell.layer: WlrLayer.Bottom
    WlrLayershell.namespace: "aunori-inicio"
    contentItem.opacity: Llegada.vela   // «¿Qué haremos hoy?» (05 §19): escondida mientras se elige
    anchors { top: true; bottom: true; left: true; right: true }
    // toda la pantalla: los márgenes de adentro (48 de la barra, 78 del muelle) ya dejan su lugar; sin esto
    // se restaban dos veces y a escala 2.0 los widgets no cabían
    exclusionMode: ExclusionMode.Ignore
    color: "transparent"

    readonly property var mapa: Estado.pantalla(modelData.name)
    readonly property var lugar: mapa.lugar || ({ tipo: "inicio" })
    readonly property bool enInicio: lugar.tipo === "inicio"
    readonly property int numero: mapa.entorno || 1
    readonly property var ent: Estado.entorno(numero)
    readonly property bool editando: Estado.editando === modelData.name
    property bool quieto: false             // con el fondo vivo: «qs ipc call fondo quieto <s>» (pruebas de reposo)
    // lo que respira aquí sigue la regla del fondo vivo (Fondo.qml): solo en la pantalla que se usa; con juego o ahorro, quieto
    readonly property bool enUso: !quieto && (Quickshell.screens.length < 2 || !Estado.pantallaFoco || Estado.pantallaFoco === modelData.name)
                                  && !Latido.bloqueada && Jugando.id === "" && Estado.energia.perfil !== "ahorro"
    readonly property var rejilla: Calculo.rejilla(width - 160, Tema.ancho(342), 16, (ent.inicio || []).map(x => x.split(":")[1] || "m"))
    // Un widget nuevo entra con 14 partículas (09 §2.4); se lanzan donde estaba el (+)
    readonly property int nWidgets: (ent.inicio || []).length
    property int _nAntes: -1
    onNWidgetsChanged: {
        if (editando && _nAntes >= 0 && nWidgets > _nAntes) {
            const p = mas.mapToItem(rafagas, mas.width / 2, mas.height / 2)
            rafagas.rafaga(p.x - 120, p.y, 14, "agregar")
        }
        _nAntes = nWidgets
    }
    readonly property var monitor: Hyprland.monitors.values.find(m => m.name === modelData.name) || null
    readonly property bool vacio: !enInicio && monitor && monitor.activeWorkspace
                                  && monitor.activeWorkspace.toplevels.values.length === 0
    // El escritorio 0 de un grupo es el Inicio de su elemento: nunca tiene ventanas
    readonly property var elVacio: lugar.tipo === "grupo" && lugar.escritorio === 0 ? Estado.elementoEn(numero, lugar.posicion) : null
    visible: enInicio || vacio || !!elVacio
    mask: Region { item: v.enInicio ? marcoInicio : v.elVacio ? portada.marco : null }
    // El teclado solo al hacer clic en un widget (notas, agregar una entrega): nunca se lo quita a una ventana
    WlrLayershell.keyboardFocus: enInicio || elVacio ? WlrKeyboardFocus.OnDemand : WlrKeyboardFocus.None

    // Cada llegada a Inicio (o cambio de entorno) repite la cascada
    property int llegada: 0
    // en Modo simple, los tres primeros; el resto, con «Ver todo». Al editar, siempre todos
    property bool entero: false
    readonly property var widgets: ent.inicio || []
    readonly property var aLaVista: Tema.simple && !editando && !entero ? widgets.slice(0, 3) : widgets
    onEnInicioChanged: { entero = false; if (enInicio) llegada++; else if (editando) Estado.salirEditor() }   // ir a otro lado sale del modo editar
    onNumeroChanged: { llegada++; if (editando) Estado.salirEditor() }
    onElVacioChanged: if (elVacio) llegada++

    SystemClock { id: reloj; precision: SystemClock.Minutes }
    readonly property int hora: reloj.date.getHours()
    readonly property string saludo: Persona.saludo(hora)
    readonly property string fecha: Idioma.fechaLarga(reloj.date)
    // lo próximo de hoy: el evento o la clase que sigue (sin la rutina diaria); si no hay, lo que vence hoy
    readonly property string proximo: {
        const ahora = Qt.formatTime(reloj.date, "HH:mm"), x = Fechas.marcadas(reloj.date).find(y => y.hora && y.hora > ahora)
        if (x) return Idioma.t("{titulo} a las {hora}", { titulo: x.titulo, hora: Tema.horaDe(x.hora) })
        const dia = Qt.formatDate(reloj.date, "yyyy-MM-dd"), n = Rumbo.urge ? 0 : Estado.tareas.filter(t => !t.hecha && t.fecha === dia).length      // si algo urge, ya se dice abajo
        return n ? Idioma.n(n, "1 pendiente para hoy", "{n} pendientes para hoy") : ""
    }
    readonly property string clima: !Clima.fresco ? "" : Clima.temperatura + "° " + Clima.nombre.toLowerCase()
        + (Clima.lluvia ? ", " + Idioma.t("lluvia a las {hora}", { hora: Tema.hora(new Date(Date.parse(Clima.lluvia.hora))) }) : "")

    Item { id: marcoInicio; anchors.fill: parent; anchors.topMargin: 48; anchors.bottomMargin: v.editando ? Estado.altoEditor + 38 : 78 }

    // Modo editar (09 §2.2): el fondo se apaga un poco e Inicio se aleja (escala 0.92, sube 30 px)
    Rectangle {
        anchors.fill: parent
        color: Tema.velo
        opacity: v.editando ? 0.28 : 0
        Behavior on opacity { NumberAnimation { duration: Tema.tiempo("editar"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") } }
    }
    // Pulsación larga (600 ms) o clic derecho en una zona vacía: entra a editar
    MouseArea {
        anchors.fill: marcoInicio
        enabled: v.enInicio
        acceptedButtons: Qt.LeftButton | Qt.RightButton
        pressAndHoldInterval: 600
        onPressAndHold: if (!v.editando) Estado.editar(v.modelData.name, "")
        onClicked: e => { if (e.button === Qt.RightButton && !v.editando) Estado.editar(v.modelData.name, "") }
    }

    Item {
        id: contenido
        visible: v.enInicio
        anchors.fill: parent
        anchors.topMargin: 48; anchors.bottomMargin: 78
        transformOrigin: Item.Top
        scale: v.editando ? 0.92 : 1
        transform: Translate { y: v.editando ? -30 : 0; Behavior on y { NumberAnimation { duration: Tema.tiempo("editar"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") } } }
        Behavior on scale { NumberAnimation { duration: Tema.tiempo("editar"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") } }

        // Con muchos widgets, Inicio se desplaza (en el modo editar, hasta por encima del editor)
        Flickable {
            id: hoja
            anchors.fill: parent
            contentWidth: width
            // a escala 2.0 o con texto grande no cabe: primero sube el saludo y luego los widgets se achican
            // un poco (hasta 85 %) para verse enteros; solo con muchos widgets se desplaza
            readonly property bool apretado: !v.editando && col.height + height * 0.07 + 52 > height
            readonly property real ajuste: v.editando ? 1 : Math.max(0.85, Math.min(1, (height - 16 - 52) / Math.max(1, col.height)))
            contentHeight: col.y + col.height * col.scale + (v.editando ? Estado.altoEditor + 48 : 52)
            interactive: contentHeight > height + 1
            boundsBehavior: Flickable.StopAtBounds
            // si no cabe (escala 2.0, muchos widgets), el borde se desvanece en vez de cortar un widget contra el muelle
            layer.enabled: mascara.activa
            layer.effect: Desvanece { maskSource: mascara }
            Rueda { onEmpieza: bajar.stop() }
            NumberAnimation { id: bajar; target: hoja; property: "contentY"; duration: Tema.tiempo("paneles"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") }
            Column {
                id: col
                anchors.horizontalCenter: parent.horizontalCenter
                // la hora ya está en la isla: el saludo sube y los widgets ganan el espacio
                y: v.editando ? 56 + 44 + 28 : (hoja.apretado ? 16 : Math.max(28, hoja.height * 0.07))   // editando, debajo del aviso
                transformOrigin: Item.Top
                scale: hoja.ajuste
                Behavior on scale { NumberAnimation { duration: Tema.tiempo("editar"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") } }
                Behavior on y { NumberAnimation { duration: Tema.tiempo("editar"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") } }
                spacing: 22
                width: v.rejilla.ancho

                Pieza {
                    orden: 0; llegada: v.llegada; width: col.width
                    Column {
                        spacing: 12
                        Texto { text: v.saludo; estilo: "saludo"; color: Tema.textoVivo }
                        Texto { width: col.width; elide: Text.ElideRight; estilo: "base"; color: Tema.textoFuerte
                                text: [v.fecha, v.clima, v.proximo || v.ent.nombre].filter(x => x).join(" · ") }
                    }
                }

                Pieza {
                    visible: !!Rumbo.urge && !v.editando
                    orden: 1; llegada: v.llegada; width: col.width
                    LoUrgente { tope: col.width; enUso: v.enUso }
                }

                Encaje {
                    id: flujo
                    width: col.width
                    Repeater {
                        // por tipo: al ordenar, agrandar o quitar uno, los demás siguen siendo los mismos y se acomodan
                        model: ScriptModel { values: v.aLaVista.map(x => x.split(":")[0]) }
                        Pieza {
                            id: pz
                            required property string modelData
                            required property int index
                            readonly property string tipo: modelData
                            readonly property string tam: ((v.ent.inicio || []).find(x => x.split(":")[0] === tipo) || "").split(":")[1] || ""
                            lugar: index
                            orden: 2 + index; llegada: v.llegada
                            width: v.rejilla[tam] || v.rejilla.m; height: w.height
                            Behavior on width { Mov { clave: "paneles"; curvaNombre: "entra" } }
                            Widget { id: w; width: parent.width; tipo: pz.tipo; entorno: v.numero; pantalla: v.modelData.name
                                     property bool velado: v.editando }   // bajo el velo del editor (el revisor no lo cuenta)
                            ControlesWidget {
                                anchors.fill: parent
                                opacity: v.editando ? 1 : 0
                                visible: opacity > 0.01
                                scale: v.editando ? 1 : 0.96
                                Behavior on opacity { Mov { clave: "hover" } }
                                Behavior on scale { Mov { clave: "hover"; curvaNombre: "entra" } }
                                tipo: pz.tipo; tam: pz.tam; entorno: v.ent.id; chispas: rafagas
                                primero: pz.index === 0; ultimo: pz.index === (v.ent.inicio || []).length - 1
                            }
                        }
                    }
                    BotonMas {   // (+) «Agregar widget»: abre la pestaña Widgets del editor
                        id: mas
                        opacity: v.editando ? 1 : 0
                        visible: opacity > 0.01
                        Behavior on opacity { Mov { clave: "hover" } }
                        etiqueta: Idioma.t("Agregar widget"); etiquetaFija: true
                        onPulsado: Estado.pestanaEditor = "widgets"
                    }
                }

                Texto {
                    visible: Tema.simple && !v.editando && v.widgets.length > 3
                    text: v.entero ? Idioma.t("Ver menos") : Idioma.t("Ver todo"); estilo: "control"; color: Tema.textoSecundario
                    MouseArea { anchors { fill: parent; margins: -8 } cursorShape: Qt.PointingHandCursor; onClicked: v.entero = !v.entero }
                }

                Pieza {   // sin widgets: qué es Inicio
                    visible: (v.ent.inicio || []).length === 0
                    orden: 2; llegada: v.llegada; width: col.width
                    Tarjeta {
                        titulo: Idioma.t("Este es Inicio de {entorno}", { entorno: v.ent.nombre })
                        icono: "casa"; width: 520
                        Texto {
                            width: parent.width; wrapMode: Text.WordWrap; estilo: "base"; color: Tema.texto
                            text: Idioma.t("Aquí nunca hay ventanas: lo que abras va a Libre. Arriba están tus grupos; a la izquierda, al entrar a un grupo, tus {elementos}; abajo, el muelle. Agrega widgets con «Editar Inicio».",
                                           { elementos: Idioma.t(Estado.modelo(v.ent.plantilla).elementos || "Elementos").toLowerCase() })
                        }
                    }
                }
            }
        }
    }

    MascaraBordes { id: mascara; hoja: hoja; parent: contenido; anchors.fill: parent }
    // hay más abajo: una flecha discreta sobre el muelle; un clic baja una hoja
    Vidrio {
        visible: v.enInicio && !v.editando
        opacity: mascara.abajo ? (zMas.containsMouse ? 1 : 0.75) : 0
        Behavior on opacity { NumberAnimation { duration: Tema.tiempo("hover") } }
        anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: 92 }
        width: 44; height: 26; radio: 13
        Icono { anchors.centerIn: parent; nombre: "adelante"; lado: 14; rotation: 90 }
        MouseArea { id: zMas; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; enabled: mascara.abajo
                    onClicked: { bajar.to = Math.min(hoja.contentHeight - hoja.height, hoja.contentY + hoja.height * 0.6); bajar.restart() } }
    }

    Particulas { id: rafagas; anchors.fill: parent; z: 50 }

    Marca { clave: "widgets"; objetivo: flujo; pantalla: v.modelData.name; oy: 48 }
    // Botón «Editar Inicio» (09 §2.1): abajo a la derecha, sobre el muelle
    Vidrio {
        visible: v.enInicio
        opacity: v.editando ? 0 : ze.containsMouse ? 1 : Tema.simple && Estado.recorrido === 0 ? 0 : 0.7
        Behavior on opacity { NumberAnimation { duration: Tema.tiempo("hover") } }
        anchors { right: parent.right; bottom: parent.bottom; rightMargin: 24; bottomMargin: 92 }
        width: fe.implicitWidth + 28; height: 34; radio: 17
        Marca { clave: "editar"; pantalla: v.modelData.name; oy: 48 }
        Row {
            id: fe
            anchors.centerIn: parent; spacing: 8
            Icono { nombre: "lapiz"; lado: 15; anchors.verticalCenter: parent.verticalCenter }
            Texto { text: Idioma.t("Editar Inicio"); estilo: "control"; color: Tema.textoFuerte; anchors.verticalCenter: parent.verticalCenter }
            Tecla { texto: "Super"; anchors.verticalCenter: parent.verticalCenter }
            Tecla { texto: "E"; anchors.verticalCenter: parent.verticalCenter }
        }
        MouseArea { id: ze; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; enabled: !v.editando
                    onClicked: Estado.editar(v.modelData.name, "") }
    }

    // Banner del modo editar (09 §2.2): baja desde arriba
    Vidrio {
        id: banner
        anchors.horizontalCenter: parent.horizontalCenter
        y: v.editando ? 56 : -60
        opacity: v.editando ? 1 : 0
        Behavior on y { NumberAnimation { duration: Tema.tiempo("editar"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") } }
        Behavior on opacity { NumberAnimation { duration: Tema.tiempo("desvanecer") } }
        width: fb.implicitWidth + 24; height: 44; radio: 22
        elevado: true
        Row {
            id: fb
            anchors.centerIn: parent; spacing: 12
            Rectangle { id: latidoEditar; width: 8; height: 8; radius: 4; color: Tema.acento; anchors.verticalCenter: parent.verticalCenter
                        SequentialAnimation on opacity { running: v.editando && !Tema.reducido && Tema.conEfectos; loops: Animation.Infinite
                            onRunningChanged: if (!running) latidoEditar.opacity = 1
                            NumberAnimation { to: 0.35; duration: Tema.tiempo("latido"); easing.type: Easing.InOutQuad }
                            NumberAnimation { to: 1; duration: Tema.tiempo("latido"); easing.type: Easing.InOutQuad } } }
            Texto { anchors.verticalCenter: parent.verticalCenter; estilo: "control"; color: Tema.textoFuerte
                    text: Idioma.t("Editando Inicio de <b>{entorno}</b> · las flechas ordenan · (−) quita · (+) agrega", { entorno: String(v.ent.nombre).replace(/&/g, "&amp;").replace(/</g, "&lt;") }); textFormat: Text.StyledText }
            Boton { mini: true; texto: Idioma.t("Listo"); onPulsado: Estado.salirEditor(); anchors.verticalCenter: parent.verticalCenter }
        }
    }

    InicioElemento {
        id: portada
        visible: !!v.elVacio
        anchors.fill: parent; anchors.topMargin: 48; anchors.bottomMargin: 78
        elemento: v.elVacio; entorno: v.numero; pantalla: v.modelData.name
        escritorio: v.lugar.escritorio || 1; llegada: v.llegada
    }

    // Escritorio vacío (no Inicio): para no confundirlo
    Vidrio {
        opacity: v.vacio && !v.elVacio ? 1 : 0
        visible: opacity > 0.01
        Behavior on opacity { Mov { clave: "desvanecer" } }
        anchors.centerIn: parent
        width: et.implicitWidth + 40; height: 44; radio: 22
        readonly property var el: v.lugar.tipo === "grupo" ? Estado.elementoEn(v.numero, v.lugar.posicion) : null
        Texto {
            id: et
            anchors.centerIn: parent
            estilo: "control"; color: Tema.textoSecundario
            text: Idioma.t("Escritorio {n} de {nombre}", { n: v.lugar.escritorio || 1, nombre: parent.el ? parent.el.nombre : Idioma.t("Libre") })
        }
    }
}
