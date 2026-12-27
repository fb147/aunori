// SPDX-License-Identifier: GPL-3.0-or-later
// Lo de dentro de la tarjeta del asistente (05 §20), aparte de su ventana para poder dibujarla en
// pruebas con datos de mentira: «d» es el singleton Asistente o un objeto con sus mismas claves.
// Mientras hablas (13 §10.10): el borde encendido, tus palabras conforme las dices y su respuesta anterior tenue.
// Tarjeta: cabecera (orbe, nombre, lo que hace, cerrar), lo entendido, la respuesta (hasta 8 líneas,
// luego se desplaza), lo hecho con Deshacer, la confirmación con Enter/Esc, el aviso y el cuadro para escribirle.
// Píldora: una línea.
import QtQuick
import qs.comun
import qs.controles

Item {
    id: c
    property var d: Asistente
    property bool pildora: false
    property bool ver: true
    property var pantalla: null
    property point ventana
    readonly property bool encima: hh.hovered
    readonly property bool conTeclado: cuadro.foco
    readonly property bool sigue: d.estado === "escuchando" && !!d.sigue     // espera otra frase, con la respuesta a la vista
    readonly property bool escuchando: d.estado === "escuchando" && !sigue
    readonly property bool conNivel: d.estado === "escuchando" || d.estado === "aprendiendo"
    readonly property bool hablas: d.estado === "escuchando" && !!d.oigo     // ya oyó tu voz
    readonly property bool tuTurno: hablas || d.estado === "transcribiendo"
    onHablasChanged: if (hablas && !Tema.reducido) brilla.restart()
    property real destello: 0
    NumberAnimation { id: brilla; target: c; property: "destello"; from: 1; to: 0; duration: Tema.tiempo("brillo_ficha"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
    function limpio(t) { return t.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;") }
    readonly property bool confirmando: d.estado === "confirmando"
    readonly property var guia: d.guia || ({})
    width: c.pildora ? linea.implicitWidth + 32 : 420
    height: c.pildora ? 32 : cuerpo.implicitHeight + 28
    Behavior on height { enabled: !Tema.reducido; NumberAnimation { duration: Tema.tiempo("contenido"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") } }
    opacity: c.ver ? 1 : 0
    scale: c.ver ? 1 : 0.94
    transform: Translate { y: c.ver ? 0 : -10; Behavior on y { NumberAnimation { duration: Tema.tiempo(c.ver ? "pildora_entra" : "pildora_sale"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva(c.ver ? "rebote" : "sale") } } }
    Behavior on opacity { NumberAnimation { duration: Tema.tiempo(c.ver ? "pildora_entra" : "pildora_sale"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva(c.ver ? "calma" : "sale") } }
    Behavior on scale { NumberAnimation { duration: Tema.tiempo(c.ver ? "pildora_entra" : "pildora_sale"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva(c.ver ? "rebote" : "sale") } }
    HoverHandler { id: hh }

    Vidrio {
        anchors.fill: parent
        radio: c.pildora ? height / 2 : Tema.radios.panel
        elevado: true; flotante: true
        pantalla: c.pantalla; abierto: c.ver; ventana: c.ventana
        activo: c.confirmando
    }

    Rectangle {   // «te oigo»: un destello al oírte, y el borde encendido mientras hablas
        anchors.fill: parent
        anchors.margins: -c.destello * 3
        radius: (c.pildora ? c.height / 2 : Tema.radios.panel) + c.destello * 3
        color: "transparent"
        border.width: 2 + 2 * c.destello; border.color: Tema.acento
        opacity: c.hablas ? 0.55 + 0.45 * c.destello : 0
        visible: opacity > 0.01
        Behavior on opacity { enabled: !Tema.reducido && !brilla.running; NumberAnimation { duration: Tema.tiempo("desvanecer") } }
    }

    // ── La píldora: una línea ──
    Row {
        id: linea
        visible: c.pildora
        anchors.centerIn: parent
        spacing: 8
        OrbeAsistente { lado: 16; estado: c.d.estado; nivel: c.d.nivel; oyendo: c.d.oyendo; anchors.verticalCenter: parent.verticalCenter }
        Texto {
            anchors.verticalCenter: parent.verticalCenter
            width: Math.min(implicitWidth, 520); elide: c.hablas ? Text.ElideLeft : Text.ElideRight   // hablando, se ven las últimas palabras
            estilo: "control"; color: c.d.aviso ? Tema.aviso : Tema.textoFuerte
            text: c.hablas && c.d.texto ? c.d.texto : c.d.trabajando ? (c.d.estado === "aprendiendo" ? c.d.decir : c.d.texto && !c.conNivel ? c.d.enPalabras + " " + c.d.texto : c.d.enPalabras)
                  : (c.d.aviso || (c.d.dictando ? c.d.texto : c.d.decir))
        }
    }

    // ── La tarjeta ──
    Column {
        id: cuerpo
        visible: !c.pildora
        x: 16; y: 14; width: parent.width - 32
        spacing: 10

        Row {   // cabecera: el orbe, el nombre, lo que hace y cerrar
            width: parent.width; spacing: 10
            OrbeAsistente { id: orbe; lado: 22; estado: c.d.estado; nivel: c.d.nivel; oyendo: c.d.oyendo; anchors.verticalCenter: parent.verticalCenter }
            Column {
                width: parent.width - orbe.width - cerrar.width - 20
                anchors.verticalCenter: parent.verticalCenter
                Texto { text: c.d.nombre; estilo: "control"; font.weight: 700; color: Tema.textoFuerte; width: parent.width; elide: Text.ElideRight }
                Texto { visible: text !== ""; text: c.d.enPalabras; width: parent.width; elide: Text.ElideRight
                        // mientras trabaja, bien visible: es lo que dice si escucha, piensa o contesta
                        estilo: c.d.trabajando ? "control" : "meta"; font.weight: c.d.trabajando ? 600 : 400
                        color: c.d.trabajando ? Tema.textoFuerte : Tema.textoSecundario }
            }
            BotonRedondo { id: cerrar; icono: "cerrar"; anchors.verticalCenter: parent.verticalCenter; onPulsado: Asistente.cerrar() }
        }

        Texto {   // lo último que dijo, mientras hablas tú: arriba y tenue, como en una plática
            visible: c.tuTurno && c.d.decir !== ""
            width: parent.width; wrapMode: Text.WordWrap; maximumLineCount: 2; elide: Text.ElideRight
            estilo: "meta"; color: Tema.textoSecundario; text: c.d.decir
        }

        // lo entendido; mientras escucha, la invitación y el nivel de la voz
        Column {
            width: parent.width; spacing: 6
            visible: c.escuchando || c.hablas || c.d.texto !== ""
            Texto {   // lo que vas diciendo: lo que ya no cambia, firme; lo último, tenue, y un cursor
                visible: c.hablas
                width: parent.width; wrapMode: Text.WordWrap
                estilo: "titulo_panel"; color: Tema.textoFuerte
                textFormat: Text.StyledText
                property bool late: true
                Timer { interval: Tema.tiempo("parpadeo"); repeat: true; running: c.hablas && c.ver && !Tema.reducido; onTriggered: parent.late = !parent.late }
                readonly property string firme: c.d.texto.slice(0, c.d.seguro)
                readonly property string tenue: c.d.texto.slice(c.d.seguro)
                text: c.limpio(firme) + "<font color=\"" + Tema.textoSecundario + "\">" + c.limpio(tenue) + "</font>"
                      + "<font color=\"" + (late ? Tema.acento : Tema.alfa(Tema.acento, 0.15)) + "\">&nbsp;▍</font>"
            }
            Texto {
                visible: !c.hablas
                width: parent.width; wrapMode: Text.WordWrap
                readonly property bool pista: c.escuchando && c.d.texto === ""    // aún no ha dicho nada; luego, lo que va entendiendo
                estilo: "base"; font.italic: !pista; color: pista ? Tema.textoSecundario : Tema.texto
                text: !pista ? "«" + c.d.texto + "»" : c.d.oyendo ? Idioma.t("Habla; termino cuando hagas una pausa.") : Idioma.t("Espera un momento: aún no te oigo.")
            }
        }

        // la respuesta (o, aprendiendo el nombre, qué decir): hasta 8 líneas; si es más larga, se desplaza
        Flickable {
            id: hoja
            visible: c.d.decir !== "" && !c.escuchando && !c.tuTurno && !(c.guia.texto && c.d.decir.indexOf(c.guia.texto) >= 0)   // el paso ya se lee abajo
            width: parent.width
            height: Math.min(respuesta.implicitHeight, respuesta.font.pixelSize * 1.45 * 8)
            contentHeight: respuesta.implicitHeight
            clip: true
            boundsBehavior: Flickable.StopAtBounds
            Rueda {}
            Texto { id: respuesta; width: hoja.width; wrapMode: Text.WordWrap; estilo: "base"; color: Tema.textoFuerte; text: c.d.decir }
        }

        // ── La guía en curso (13 §5.12): en qué paso va, qué hacer y sus botones ──
        Column {
            visible: !!c.guia.id && !c.confirmando
            width: parent.width; spacing: 8
            enabled: ["pensando", "transcribiendo"].indexOf(c.d.estado) < 0
            Row {
                visible: !!c.guia.paso; width: parent.width; spacing: 8
                Texto { id: van; text: Idioma.t("Paso {n} de {total}", { n: c.guia.paso || 0, total: c.guia.de || 0 }); estilo: "meta"; font.weight: 700; color: Tema.textoSecundario }
                Row {
                    anchors.verticalCenter: van.verticalCenter; spacing: 4
                    Repeater { model: c.guia.de || 0
                        Rectangle { required property int index; width: 16; height: 5; radius: 2.5
                                    color: index < c.guia.paso ? Tema.acento : Tema.alfa(Tema.tinte, 0.18) } }
                }
            }
            Texto { visible: text !== ""; width: parent.width; wrapMode: Text.WordWrap; estilo: "base"; color: Tema.textoFuerte; text: c.guia.texto || "" }
            Flow {   // lo que se abre y lo que se copia en este paso
                visible: (c.guia.enlaces || []).length + (c.guia.copiar || []).length > 0
                width: parent.width; spacing: 6
                Repeater { model: c.guia.enlaces || []
                    Chip { required property var modelData; filtro: true; icono: "enlace"; texto: modelData.texto; onPulsado: Abrir.cosa(modelData.url) } }
                Repeater { model: c.guia.copiar || []
                    Chip { required property string modelData; filtro: true; icono: "copiar"; texto: modelData.replace("https://", "")
                           onPulsado: { Abrir.app(["wl-copy", modelData]); Estado.pildora(Idioma.t("Copiado")) } } }
            }
            Flow {
                width: parent.width; spacing: 8
                Repeater { model: c.guia.opciones || []
                    Boton { required property string modelData; mini: true; texto: modelData; onPulsado: Asistente.enviar(modelData) } }
                Boton { visible: !!c.guia.paso; mini: true; texto: Idioma.t("Listo"); onPulsado: Asistente.enviar("listo") }
                Boton { visible: !!c.guia.abre; mini: true; tipo: "secundario"; texto: c.guia.abre === "ajustes" ? Idioma.t("Abrir Ajustes") : Idioma.t("Abrir la página"); onPulsado: Asistente.enviar("abre la página") }
                Boton { visible: (c.guia.paso || 0) > 1; mini: true; tipo: "secundario"; texto: Idioma.t("Atrás"); onPulsado: Asistente.enviar("atrás") }
                Boton { mini: true; tipo: "secundario"; texto: Idioma.t("Dejar la guía"); onPulsado: Asistente.enviar("sal de la guía") }
            }
        }

        OndaAsistente {   // tu voz, la suya, o que está pensando (05 §20)
            visible: c.conNivel || c.d.estado === "transcribiendo" || c.d.estado === "pensando" || c.d.estado === "hablando" || (c.confirmando && !!c.d.oye)
            width: parent.width
            estado: c.d.estado; nivel: c.d.nivel; cierre: c.d.cierre; oyendo: c.d.oyendo; mira: c.d.mirando !== ""
        }

        // lo hecho: ✓ o ✗, el mensaje del motor y Deshacer
        Repeater {
            model: c.escuchando || c.tuTurno ? [] : c.d.pasos
            Row {
                id: paso
                required property var modelData
                readonly property bool deshecho: !!c.d.deshechos[modelData.registro]
                width: cuerpo.width; spacing: 8
                Icono { nombre: paso.modelData.ok ? "hecho" : "cerrar"; lado: 16; color: paso.modelData.ok ? Tema.exito : Tema.error
                        anchors.verticalCenter: parent.verticalCenter }
                Texto {
                    width: parent.width - 24 - (boton.visible ? boton.width + 8 : 0)
                    anchors.verticalCenter: parent.verticalCenter
                    wrapMode: Text.WordWrap; maximumLineCount: 3; elide: Text.ElideRight
                    estilo: "meta"; color: Tema.textoSecundario
                    text: paso.modelData.mensaje || paso.modelData.orden
                }
                Boton {
                    id: boton
                    visible: paso.modelData.ok && paso.modelData.deshacible && !!paso.modelData.registro
                    anchors.verticalCenter: parent.verticalCenter
                    mini: true; tipo: "secundario"
                    enabled: !paso.deshecho
                    texto: paso.deshecho ? Idioma.t("Deshecho") : Idioma.t("Deshacer")
                    onPulsado: Asistente.deshacer(paso.modelData.registro)
                }
            }
        }

        // la confirmación: lo que no se puede deshacer, y Enter o Esc
        Column {
            visible: c.confirmando
            width: parent.width; spacing: 8
            Texto { width: parent.width; wrapMode: Text.WordWrap; estilo: "base"; color: Tema.textoFuerte
                    text: Idioma.t("Necesito tu permiso:") }
            Repeater {
                model: c.d.pendiente
                Texto { required property var modelData; width: cuerpo.width; wrapMode: Text.WrapAtWordBoundaryOrAnywhere; maximumLineCount: 16; elide: Text.ElideRight; estilo: "meta"; color: Tema.texto
                        text: "· " + modelData }
            }
            Row {
                spacing: 8
                Boton { texto: Idioma.t("Hacerlo (Enter)"); onPulsado: Asistente.orden(["confirmar", "si"]) }
                Boton { texto: Idioma.t("No (Esc)"); tipo: "secundario"; onPulsado: Asistente.orden(["confirmar", "no"]) }
            }
            Texto { visible: text !== ""; width: parent.width; wrapMode: Text.WordWrap; estilo: "meta"; color: Tema.textoSecundario
                    text: c.d.firme ? Idioma.t("No se puede deshacer: confírmalo con Enter.") : c.d.oye ? Idioma.t("O dime «sí» o «no».") : "" }
        }

        Texto {   // el aviso: una línea, en «aviso»
            visible: c.d.aviso !== ""
            width: parent.width; wrapMode: Text.WordWrap; maximumLineCount: 3; elide: Text.ElideRight
            estilo: "meta"; color: Tema.aviso; text: c.d.aviso
        }

        Campo {   // escribirle (13 §11.1): un clic, o el atajo, y el teclado es suyo
            id: cuadro
            visible: !c.d.dictando && c.d.estado !== "aprendiendo"
            width: parent.width
            simFoco: !!c.d.simFoco
            pista: Idioma.t("Escribe aquí y pulsa Enter")
            onAceptado: { Asistente.enviar(texto); texto = "" }
            alTeclear: ev => { if (ev.key === Qt.Key_Escape && texto === "") { Asistente.escapar(); ev.accepted = true } }
            readonly property bool abierto: c.ver && !!c.d.escribiendo
            onAbiertoChanged: if (abierto) enfocar(); else cuerpo.forceActiveFocus()      // lo escrito a medias se queda
            Component.onCompleted: if (abierto) enfocar()
            MouseArea { anchors.fill: parent; enabled: !cuadro.abierto; visible: enabled; cursorShape: Qt.IBeamCursor; onClicked: Asistente.escribir(false) }
        }
    }
}
