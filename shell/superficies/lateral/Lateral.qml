// SPDX-License-Identifier: GPL-3.0-or-later
// Barra lateral (05 §6): columna flotante de 56 px a 8 px del borde izquierdo, entre la
// barra y el muelle; fichas de 44, separación 8. Dentro de un grupo reserva su zona (72); en Inicio se
// ve sin reservar (no hay ventanas). En Libre se aparta y deja una pestaña en el borde: al acercar el
// puntero se asoma. Con el puntero encima se despliega a 232 px con el título («Materias»…), los nombres
// y una pista de los clics. Las fichas son los elementos del entorno de esta pantalla.
import QtQuick
import Quickshell
import Quickshell.Wayland
import Quickshell.Io
import qs.comun
import qs.controles

PanelWindow {
    id: v
    required property var modelData
    screen: modelData
    WlrLayershell.layer: WlrLayer.Top
    WlrLayershell.namespace: "aunori-lateral"
    contentItem.opacity: Llegada.vela   // «¿Qué haremos hoy?» (05 §19): escondida mientras se elige
    anchors { top: true; bottom: true; left: true }
    implicitWidth: 260
    exclusiveZone: dentro ? 72 : 0
    color: "transparent"
    mask: Region { item: columna; regions: [ Region { item: asa } ] }
    Marca { clave: "lateral"; objetivo: columna; pantalla: v.modelData.name; oy: 48 }   // bajo la zona de la barra

    readonly property var mapa: Estado.pantalla(modelData.name)
    readonly property var lugar: mapa.lugar || ({ tipo: "inicio" })
    readonly property bool dentro: lugar.tipo === "grupo"
    readonly property bool enInicio: lugar.tipo === "inicio"
    property bool asomada: false                       // en Libre, asomada desde la pestaña
    // Super + Alt + ↑/↓: marcada con el teclado; al soltar Super se abre
    readonly property bool conTeclado: Estado.lateral === modelData.name
    property int marcada: -1
    readonly property int cuantas: fichas.length
    Connections {
        target: Estado
        function onLateralMover(d) {
            if (!v.conTeclado || v.cuantas === 0) return
            if (v.marcada < 0) {   // empieza en la activa
                const i = v.activa
                v.marcada = i >= 0 ? (i + d + v.cuantas) % v.cuantas : (d > 0 ? 0 : v.cuantas - 1)
            } else v.marcada = (v.marcada + d + v.cuantas) % v.cuantas
        }
        function onLateralConfirmar() {
            if (!v.conTeclado || v.marcada < 0 || v.marcada >= v.cuantas) return
            Estado.irA(v.fichas[v.marcada].id, v.modelData.name)
        }
    }
    readonly property bool aLaVista: dentro || enInicio || asomada || conTeclado
    // desplegada: el puntero encima un momento (sin parpadeos al cruzarla de paso)
    property bool desplegada: false
    // con un botón apretado no se despliega: las fichas se correrían bajo el puntero y el clic se perdía
    Timer { id: desplegar; interval: Tema.espera("hover_abrir"); onTriggered: presion.active ? restart() : (v.desplegada = encima.hovered) }
    onConTecladoChanged: { desplegada = conTeclado || encima.hovered; if (!conTeclado) marcada = -1 }
    Timer { id: recoger; interval: Tema.espera("hover_cerrar"); onTriggered: { if (!encima.hovered) { v.desplegada = false; v.asomada = false } } }
    readonly property var fichas: Estado.elementosDe(mapa.entorno || 1)
    // En Juegos también son elementos: uno por tienda (Epic, Steam); los juegos van al muelle
    readonly property int activa: dentro ? fichas.findIndex(x => x.posicion === lugar.posicion) : -1
    readonly property var abiertos: (mapa.grupos || []).map(g => g.posicion)
    readonly property var modelo: Estado.modelo(Estado.entorno(mapa.entorno || 1).plantilla)

    MenuVidrio { id: menu; lado: "derecha"; anchoCerca: 52; corrimientoY: 48 }   // bajo la barra (su zona de 48)   // clic derecho en una ficha (09 §3.2)

    Vidrio {
        // entrada a la sesión (04 §6.4): 12 px desde su borde, en 480 ms, a partir de los 200 ms
        transform: Translate { id: entrada; x: -12 }
        SequentialAnimation {
            running: true
            PauseAnimation { duration: Tema.tiempo("entrada_pausa") }
            NumberAnimation { target: entrada; property: "x"; to: 0; duration: Tema.tiempo("entrada_piezas"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") }
        }
        id: columna
        y: 0
        x: v.aLaVista ? 8 : -80
        width: v.desplegada ? 232 : 56
        Behavior on width { NumberAnimation { duration: Tema.tiempo("paneles"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") } }
        PointHandler { id: presion; acceptedButtons: Qt.AllButtons }
        HoverHandler { id: encima; onHoveredChanged: hovered ? (desplegar.restart(), recoger.stop()) : (desplegar.stop(), recoger.restart()) }
        // si no caben todas, se corta a media ficha: así se nota que sigue (fichas de 44, separación 8)
        readonly property real margenes: 4 + (v.desplegada ? pistaLateral.implicitHeight + 18 : 12)
        readonly property real tope: v.height - 28      // llena, deja 14 px arriba y abajo: los de su sombra
        height: lista.implicitHeight + margenes <= tope ? lista.implicitHeight + margenes
                                                        : margenes + 32 + 52 * Math.floor((tope - margenes - 32) / 52)
        Behavior on height { NumberAnimation { duration: Tema.tiempo("paneles"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") } }
        anchors.verticalCenter: parent.verticalCenter
        radio: 22
        flotante: true; sombraCorta: true
        // desplegada queda encima de las ventanas (su orilla, no): sobre una página en blanco no se leía
        pantalla: v.modelData; abierto: v.desplegada; soloAbierto: true; ventana: Qt.point(0, 48); detrasDe: Qt.rect(64, 0, 168, height)
        Behavior on x { NumberAnimation { duration: Tema.tiempo("escritorio"); easing.type: Easing.BezierSpline
                                          easing.bezierCurve: Tema.curva(v.aLaVista ? "entra" : "sale") } }

        MascaraBordes { id: masFichas; hoja: desplazamiento; anchors.fill: desplazamiento; arribaPx: 26; abajoPx: 26 }
        Flickable {
            id: desplazamiento
            anchors { top: parent.top; topMargin: 4; left: parent.left; right: parent.right; bottom: parent.bottom; bottomMargin: columna.margenes - 4 }
            contentWidth: width
            contentHeight: lista.implicitHeight
            clip: true
            boundsBehavior: Flickable.StopAtBounds
            // más fichas de las que caben: el borde por donde siguen se desvanece, y la activa (o la marcada con el teclado) queda a la vista
            layer.enabled: masFichas.activa
            layer.effect: Desvanece { maskSource: masFichas }
            function ver(i) {
                const f = fichero.itemAt(i); if (!f || height <= 0) return
                const y = Math.max(0, Math.min(contentHeight - height, f.y < contentY + 26 ? f.y - 30 : f.y + f.height > contentY + height - 26 ? f.y + f.height + 30 - height : contentY))
                if (Math.abs(y - contentY) > 1) { correr.to = y; correr.restart() }
            }
            Rueda { onEmpieza: correr.stop() }
            NumberAnimation { id: correr; target: desplazamiento; property: "contentY"; duration: Tema.tiempo("paneles"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") }
            Connections { target: v; function onMarcadaChanged() { if (v.marcada >= 0) desplazamiento.ver(v.marcada) } function onActivaChanged() { alVer.restart() } }
            onHeightChanged: alVer.restart()
            onContentHeightChanged: alVer.restart()
            Timer { id: alVer; interval: 60; onTriggered: if (!encima.hovered && v.activa >= 0) desplazamiento.ver(v.activa) }

            Column {
                id: lista
                x: 6
                topPadding: 8   // el globo de la primera ficha sobresale
                width: columna.width - 12
                spacing: 8
                Item {   // el título, solo desplegada: crece con la columna, sin empujar de golpe las fichas bajo el puntero
                    width: parent.width; height: v.desplegada ? titulo.implicitHeight : 0; visible: height > 0; clip: true
                    Behavior on height { NumberAnimation { duration: Tema.tiempo("paneles"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") } }
                    Texto { id: titulo; x: 6; bottomPadding: 2; text: Idioma.t(v.modelo.elementos || "Elementos"); estilo: "meta"; font.weight: 700; color: Tema.textoSecundario }
                }
                Repeater {
                    id: fichero
                    model: v.fichas.length
                    Ficha {
                        required property int index
                        readonly property var modelData: v.fichas[index] || ({ id: "", sigla: "", nombre: "", color: "", posicion: -1 })
                        elegida: v.conTeclado && v.marcada === index
                        x: 0
                        conNombre: v.desplegada
                        ancho: lista.width
                        sigla: modelData.sigla
                        nombre: modelData.nombre
                        tono: modelData.color
                        abierta: v.abiertos.indexOf(modelData.posicion) >= 0
                        activa: v.dentro && v.lugar.posicion === modelData.posicion
                        readonly property var tienda: Estado.tiendaDe(modelData)
                        atenuada: !!tienda && !tienda.instalada
                        readonly property var clase: Semana.clase(modelData)
                        detalle: Semana.resumen(modelData)
                        descansa: (modelData.horario || []).length > 0 && Semana.descansa(modelData.entorno, Semana.fecha) !== ""
                        cuenta: Semana.pendientes(modelData.id).length
                        urgente: cuenta > 0 && Semana.urgente(modelData.id)
                        avance: clase ? clase.parte : -1
                        onMenuPedido: menu.abrir(this, [
                            abierta ? { texto: Idioma.t("Ir a {nombre}", { nombre: modelData.nombre }), icono: "carpeta", hacer: () => Estado.irA(modelData.id, v.modelData.name) }
                                    : { texto: Idioma.t("Abrir {nombre}", { nombre: modelData.nombre }), icono: "carpeta", hacer: () => Estado.irA(modelData.id, v.modelData.name) },
                            { texto: Idioma.t("Ver su tarjeta"), icono: "ojo", hacer: () => Estado.tarjeta = { id: modelData.id, pantalla: v.modelData.name } },
                            ...(modelData.carpeta ? [{ texto: Idioma.t("Abrir su carpeta"), icono: "carpeta", hacer: () => Estado.orden(["elemento", "carpeta", modelData.id]) }] : []),
                            ...(activa ? [{ texto: Idioma.t("Escritorio nuevo"), icono: "mas", hacer: () => Estado.hypr("AUNORI.escritorios.nuevo()") }] : []),
                            ...(abierta ? [{ texto: Idioma.t("Cerrar {nombre} y sus ventanas…", { nombre: modelData.nombre }), icono: "cerrar",
                                             hacer: () => Estado.formulario = { tipo: "cerrar-grupo", id: modelData.id, nombre: modelData.nombre, pantalla: v.modelData.name } }] : []),
                            { texto: Idioma.t("Editar…"), icono: "lapiz", hacer: () => Estado.formulario = { tipo: "editar-elemento", id: modelData.id, pantalla: v.modelData.name } },
                            { texto: Idioma.t("Editar la barra lateral…"), icono: "ajustes", hacer: () => Estado.editar(v.modelData.name, "lateral") },
                            "-",
                            { texto: Idioma.t("Quitar del entorno…"), icono: "menos", peligro: true, hacer: () => Estado.formulario = { tipo: "quitar-elemento", id: modelData.id, pantalla: v.modelData.name } }])
                        onPulsado: { if (activa) Estado.tarjeta = { id: modelData.id, pantalla: v.modelData.name }; else Estado.irA(modelData.id, v.modelData.name) }
                    }
                }
                Item {
                    width: v.desplegada ? lista.width : 44
                    height: mas.implicitHeight
                    BotonMas {
                        id: mas
                        width: 44
                        x: 0
                        etiqueta: ""
                        etiquetaFija: v.fichas.length === 0
                        onPulsado: Estado.formulario = { tipo: "elemento", entorno: v.mapa.entorno || 1, pantalla: v.modelData.name }
                    }
                    Texto {
                        x: 56; width: Math.max(0, parent.width - 60); elide: Text.ElideRight
                        anchors.verticalCenter: parent.verticalCenter
                        text: Idioma.t(v.modelo.agregar || "Agregar"); estilo: "control"; color: Tema.textoSecundario
                        opacity: v.desplegada ? 1 : 0; visible: opacity > 0.01
                        Behavior on opacity { Mov { clave: "hover" } }
                    }
                    MouseArea {
                        anchors { left: mas.right; right: parent.right; top: parent.top; bottom: parent.bottom }
                        enabled: v.desplegada
                        cursorShape: Qt.PointingHandCursor
                        onClicked: mas.pulsado()
                    }
                }
            }
        }
    }
    // pista de los clics, abajo de la columna desplegada
    Texto {
        id: pistaLateral
        parent: columna
        opacity: v.desplegada ? 1 : 0
        visible: opacity > 0.01
        Behavior on opacity { Mov { clave: "hover" } }
        anchors { bottom: parent.bottom; bottomMargin: 10; left: parent.left; leftMargin: 12; right: parent.right; rightMargin: 10 }
        wrapMode: Text.WordWrap; estilo: "meta"; color: Tema.textoTenue
        text: v.conTeclado ? Idioma.t("↑/↓: elegir · suelta Super o Intro: abrir · Esc: nada")
                           : Idioma.t("Clic: abrir · otra vez: su tarjeta · clic derecho: cerrar y más")
    }
    // En Libre: la pestaña del borde; al acercarse, la barra se asoma
    Rectangle {
        id: asa
        x: 0; width: 6; height: 72; radius: 3
        anchors.verticalCenter: parent.verticalCenter
        opacity: !v.aLaVista && v.fichas.length > 0 ? 1 : 0
        visible: opacity > 0.01
        Behavior on opacity { Mov { clave: "hover" } }
        gradient: Gradient { GradientStop { position: 0; color: Tema.alfa(Tema.acento2, 0.15) } GradientStop { position: 0.5; color: Tema.alfa(Tema.acento2, 0.7) } GradientStop { position: 1; color: Tema.alfa(Tema.acento2, 0.15) } }
        HoverHandler { onHoveredChanged: if (hovered) { v.asomada = true; recoger.restart() } }
    }
    Pista {
        clave: "lateral"; cerca: columna
        cuando: v.aLaVista && v.modelData.name === Estado.pantallaFoco
        titulo: Idioma.t("Tus {elementos}, aquí", { elementos: Idioma.t(v.modelo.elementos || "Elementos").toLowerCase() })
        texto: v.fichas.length ? Idioma.t("Acerca el puntero y verás sus nombres. Un clic abre su grupo de escritorios, con sus apps y su carpeta; otro clic, su tarjeta.")
                               : Idioma.t("Con el (+) agregas la primera: tendrá su grupo de escritorios, su carpeta y sus apps.")
    }
}
