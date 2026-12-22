// SPDX-License-Identifier: GPL-3.0-or-later
// La isla (05 §2.2): siempre la hora en cifras tabulares y, con ubicación, el clima (ícono del
// cielo y temperatura, del motor, si el dato tiene menos de 6 h); sin ella, el sol o la luna.
// Clic en la hora: calendario. Si algo suena o está en pausa, la cápsula de medios (05 §3) al lado:
// carátula de 16, título (una sola pasada si no cabe), reproducir/pausar y siguiente; clic en la
// carátula o en el título: el banner de medios.
// Antes de todo, el orbe del asistente mientras trabaja (05 §20). Si a los lados les falta lugar, «nivel»
// le quita primero el título de lo que suena, luego sus controles, el clima y al final la carátula (05 §2.5).
import QtQuick
import Quickshell
import qs.comun

Item {
    id: i
    property int nivel: 0
    readonly property var detalle: Medidas.isla[nivel]
    // lo que mide en cada nivel, ya asentada (la barra reparte con esto, no con el ancho a media animación)
    readonly property var anchos: Medidas.isla.map(x => {
        const w = [orbeVisible ? 22 : 0, Estado.grabando ? gr.implicitWidth + 20 : 0,
                   !Medios.hay || !x.medios ? 0 : 18 + (x.controles ? 6 + 10 : 0) + (x.titulo ? 6 + Math.min(titulo.implicitWidth, 150) : 0),
                   Medios.hay && x.controles ? 44 : 0, Medios.hay && x.medios ? 1 : 0, Estado.temporizador ? cuenta.implicitWidth : 0,
                   x.clima ? 14 + (climaIsla.hay ? 5 + climaTexto.implicitWidth : 0) : 0, x.clima && climaIsla.hay ? 3 : 0, horaIsla.implicitWidth].filter(n => n > 0)
        return w.reduce((a, b) => a + b, 0) + 8 * (w.length - 1) + 28
    })
    readonly property bool orbeVisible: Asistente.trabajando || Asistente.mostrar
    implicitWidth: fila.implicitWidth + 28
    implicitHeight: 30
    // cuando aparece o se va la música, la grabación o el temporizador, la isla cambia de ancho con
    // calma en vez de saltar; lo de dentro se recorta a la cápsula mientras tanto
    Behavior on implicitWidth { Mov { clave: "paneles"; curvaNombre: "entra" } }
    Item { id: marco; anchors.fill: parent; anchors.margins: 1; clip: true }
    activeFocusOnTab: true
    Keys.onReturnPressed: Estado.alternarPanel("calendario")
    Keys.onSpacePressed: Estado.alternarPanel("calendario")
    AnilloFoco { mostrar: i.activeFocus }

    SystemClock { id: reloj; precision: SystemClock.Minutes }

    Rectangle {
        anchors.fill: parent
        radius: height / 2
        color: Tema.alfa(Tema.isla, zona.containsMouse ? 0.55 : 0.38)
        border.width: 1
        border.color: Tema.alfa(Tema.bordeVidrio, 0.5)
        Behavior on color { ColorAnimation { duration: Tema.tiempo("hover") } }
    }
    Onda { id: ondaIsla; radio: i.height / 2; color: Tema.brilloFin; fuerza: 0.18 }
    // Píldora breve («Copiado»): crece desde la isla y se va sola (05 §12). Va en su propia ventana
    // emergente: dentro de la barra quedaba recortada bajo su borde y nunca se veía.
    PopupWindow {
        anchor.item: i
        anchor.rect.x: (i.width - width) / 2
        anchor.rect.y: i.height + 6
        implicitWidth: pildora.width; implicitHeight: pildora.height
        visible: pildora.opacity > 0.01
        color: "transparent"
    Rectangle {
        id: pildora
        width: tp.implicitWidth + 28; height: 28; radius: 14; clip: true
        gradient: Gradient { orientation: Gradient.Horizontal
            GradientStop { position: 0; color: Tema.acento } GradientStop { position: 1; color: Tema.acento2 } }
        // baja apenas desde la isla y se aclara; se va subiendo un poco y desvaneciéndose (sin anillos)
        opacity: 0; scale: 0.86
        transform: Translate { id: bajaP; y: -10 }
        Rectangle {   // filo de luz arriba, como las cintas del fondo
            x: 12; y: 0; width: Math.max(0, parent.width - 24); height: 1
            gradient: Gradient { orientation: Gradient.Horizontal
                GradientStop { position: 0; color: "transparent" }
                GradientStop { position: 0.5; color: Tema.alfa(Tema.blanco, 0.45 * Tema.luz) }
                GradientStop { position: 1; color: "transparent" } }
        }
        Texto { id: tp; anchors.centerIn: parent; text: Estado.pildoraDato ? Estado.pildoraDato.texto : ""; estilo: "control"; font.weight: 700; color: Tema.sobreAcento }
        SequentialAnimation {
            id: pAnim
            ParallelAnimation {
                NumberAnimation { target: pildora; property: "opacity"; to: 1; duration: Tema.tiempo("pildora_entra"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
                NumberAnimation { target: pildora; property: "scale"; to: 1.0; duration: Tema.tiempo("pildora_entra"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("rebote") }
                NumberAnimation { target: bajaP; property: "y"; to: 0; duration: Tema.tiempo("pildora_entra"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("rebote") }
            }
            PauseAnimation { duration: Tema.tiempo("isla_muestra") }
            ParallelAnimation {
                NumberAnimation { target: pildora; property: "opacity"; to: 0; duration: Tema.tiempo("pildora_sale"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("sale") }
                NumberAnimation { target: bajaP; property: "y"; to: -4; duration: Tema.tiempo("pildora_sale"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("sale") }
            }
            PropertyAction { target: pildora; property: "scale"; value: 0.86 }
            PropertyAction { target: bajaP; property: "y"; value: -10 }
        }
        Connections {
            target: Estado
            function onPildoraDatoChanged() {
                if (!Estado.pildoraDato) return
                pAnim.restart()
            }
        }
    }
    }
    Row {
        id: fila
        parent: marco
        anchors.centerIn: parent
        spacing: 8
        Item {   // el orbe del asistente (05 §20): solo mientras trabaja o se ve su tarjeta; clic la muestra u oculta
            visible: i.orbeVisible
            width: visible ? 22 : 0; height: 22
            anchors.verticalCenter: parent.verticalCenter
            OrbeAsistente { anchors.centerIn: parent; lado: 18 }
            MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: Asistente.alternar() }
        }
        Rectangle {   // cápsula «Grabando» con Detener (05 §12)
            visible: Estado.grabando
            width: visible ? gr.implicitWidth + 20 : 0; height: 22; radius: 11
            anchors.verticalCenter: parent.verticalCenter
            color: Tema.alfa(Tema.error, 0.22)
            Row {
                id: gr
                anchors.centerIn: parent; spacing: 6
                Rectangle { width: 8; height: 8; radius: 4; color: Tema.error; anchors.verticalCenter: parent.verticalCenter
                            SequentialAnimation on opacity { running: Estado.grabando; loops: Animation.Infinite
                                NumberAnimation { to: 0.3; duration: Tema.tiempo("latido") } NumberAnimation { to: 1; duration: Tema.tiempo("latido") } } }
                Texto { text: Idioma.t("Grabando · Detener"); estilo: "meta"; font.weight: 700; color: Tema.textoFuerte }
            }
            MouseArea { anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: Estado.orden(["captura", "grabar"]) }
        }
        Item {   // cápsula de medios
            visible: Medios.hay && i.detalle.medios
            width: visible ? medios.implicitWidth : 0; height: 22
            anchors.verticalCenter: parent.verticalCenter
            Row {
                id: medios
                anchors.verticalCenter: parent.verticalCenter
                spacing: 6
                Rectangle {
                    width: 18; height: 18; radius: 5; clip: true
                    anchors.verticalCenter: parent.verticalCenter
                    color: Tema.alfa(Tema.acento, 0.35)
                    Image { anchors.fill: parent; source: Medios.activo ? Medios.activo.trackArtUrl : ""; fillMode: Image.PreserveAspectCrop; asynchronous: true }
                }
                // Ecualizador mínimo vivo mientras suena música (se calma en pausa, ahorro o juego)
                Row {
                    id: eq
                    visible: i.detalle.controles
                    readonly property bool vivo: Medios.sonando && !Tema.reducido && Tema.conEfectos && Jugando.id === "" && Estado.energia.perfil !== "ahorro"
                    anchors.verticalCenter: parent.verticalCenter
                    spacing: 2
                    height: 12
                    opacity: Medios.sonando ? 0.95 : 0.40
                    Behavior on opacity { Mov { clave: "hover" } }
                    Repeater {
                        model: [{ lo: 4, hi: 11, ms: 760 }, { lo: 3, hi: 12, ms: 980 }, { lo: 4, hi: 10, ms: 840 }]
                        Rectangle {
                            id: bar
                            required property var modelData
                            width: 2; radius: 1
                            height: eq.vivo ? modelData.lo : 4
                            anchors.bottom: parent.bottom
                            color: Tema.acento2
                            SequentialAnimation on height {
                                running: eq.vivo
                                loops: Animation.Infinite
                                onRunningChanged: if (!running) bar.height = 4
                                NumberAnimation { to: bar.modelData.hi; duration: bar.modelData.ms; easing.type: Easing.InOutQuad }
                                NumberAnimation { to: bar.modelData.lo; duration: bar.modelData.ms; easing.type: Easing.InOutQuad }
                            }
                        }
                    }
                }
                Item {
                    visible: i.detalle.titulo
                    width: Math.min(titulo.implicitWidth, 150); height: 20; clip: true
                    anchors.verticalCenter: parent.verticalCenter
                    Texto {
                        id: titulo
                        text: Medios.activo ? Medios.activo.trackTitle : ""
                        estilo: "meta"; color: Tema.textoFuerte; anchors.verticalCenter: parent.verticalCenter
                        // si no cabe: una sola pasada hasta el final y de vuelta al principio, nunca en bucle;
                        // en reposo se corta con «…» en vez de quedar mocho a media palabra
                        width: pasada.running ? implicitWidth : Math.min(implicitWidth, 150)   // corto: su caja es su texto
                        elide: pasada.running ? Text.ElideNone : Text.ElideRight
                        SequentialAnimation {
                            id: pasada
                            PauseAnimation { duration: Tema.tiempo("isla_muestra") }
                            NumberAnimation { target: titulo; property: "x"; from: 0; to: -(titulo.implicitWidth - 150); duration: Math.max(0, titulo.implicitWidth - 150) * 30 }
                            PauseAnimation { duration: Tema.tiempo("isla_muestra") }
                            NumberAnimation { target: titulo; property: "x"; to: 0; duration: Tema.tiempo("desvanecer")
                                              easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
                        }
                        onTextChanged: { pasada.stop(); x = 0; if (implicitWidth > 150 && !Tema.reducido) pasada.restart() }
                    }
                }
            }
            MouseArea { anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: Estado.alternarPanel("medios") }
        }
        Row {
            visible: Medios.hay && i.detalle.controles; spacing: 0
            anchors.verticalCenter: parent.verticalCenter
            Repeater {
                model: ["reproducir", "siguiente"]
                Item {
                    required property string modelData
                    width: 22; height: 22
                    Rectangle { anchors.fill: parent; radius: 11; color: Tema.alfa(Tema.tinte, zMed.pressed ? 0.20 : (zMed.containsMouse ? 0.12 : 0))
                                Behavior on color { MovColor { clave: "hover" } } }
                    Onda { id: ondaMed; recortar: false }
                    Icono { anchors.centerIn: parent; lado: 14
                            nombre: modelData === "reproducir" && Medios.sonando ? "pausa" : modelData }
                    MouseArea { id: zMed; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                onClicked: { ondaMed.lanzar(); const p = Medios.activo; if (!p) return
                                             if (modelData === "siguiente") { if (p.canGoNext) p.next() } else if (p.canTogglePlaying) p.togglePlaying() } }
                }
            }
        }
        Rectangle { visible: Medios.hay && i.detalle.medios; width: 1; height: 16; anchors.verticalCenter: parent.verticalCenter; color: Tema.alfa(Tema.textoFuerte, 0.2) }
        Item {   // cuenta atrás («qs ipc call shell temporizador 600 Pomodoro»); clic la cancela
            visible: !!Estado.temporizador
            width: visible ? cuenta.implicitWidth : 0; height: 22
            anchors.verticalCenter: parent.verticalCenter
            property int resta: 0
            Timer { interval: 500; repeat: true; running: !!Estado.temporizador; triggeredOnStart: true
                    onTriggered: parent.resta = Estado.temporizador ? Math.max(0, Math.round((Estado.temporizador.fin - Date.now()) / 1000)) : 0 }
            Row {
                id: cuenta; spacing: 6; anchors.verticalCenter: parent.verticalCenter
                Item {
                    width: 16; height: 16; anchors.verticalCenter: parent.verticalCenter
                    Rectangle { anchors.fill: parent; radius: 8; color: "transparent"; border.width: 2; border.color: Tema.alfa(Tema.textoFuerte, 0.25) }
                    Rectangle {   // lo que falta, como una barrita que se vacía
                        anchors.bottom: parent.bottom; anchors.horizontalCenter: parent.horizontalCenter
                        width: 6; radius: 3; color: Tema.acento2
                        height: Estado.temporizador ? 14 * parent.parent.parent.resta / Math.max(1, Estado.temporizador.total) : 0
                    }
                }
                Texto { text: Math.floor(parent.parent.resta / 60) + ":" + String(parent.parent.resta % 60).padStart(2, "0")
                        estilo: "meta"; tabular: true; font.weight: 700; color: Tema.textoFuerte }
            }
            MouseArea { anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: { Estado.pildora(Idioma.t("Cuenta atrás cancelada")); Estado.temporizador = null } }
        }
        Row {   // el clima: el cielo y la temperatura; si cambia, se funde y se asienta
            id: climaIsla
            visible: i.detalle.clima
            spacing: 5
            anchors.verticalCenter: parent.verticalCenter
            readonly property var d: Estado.clima
            readonly property bool fresco: { void reloj.date; const t = Date.parse(d.hora || ""); return !!d.hora && (isNaN(t) || Date.now() - t < 6 * 3600000) }
            readonly property bool hay: fresco && d.temperatura !== undefined && d.temperatura !== null
            readonly property string cielo: hay ? (d.clima || "despejado") : "despejado"
            Icono {
                nombre: climaIsla.cielo === "nublado" ? "nube" : climaIsla.cielo === "lluvia" ? "lluvia"
                      : climaIsla.cielo === "tormenta" ? "tormenta" : (Tema.noche > 0.5 ? "luna" : "sol")
                lado: 14
                color: climaIsla.cielo === "despejado" ? (Tema.noche > 0.5 ? Tema.enlace : Tema.acento2) : Tema.texto
                anchors.verticalCenter: parent.verticalCenter
                Behavior on nombre { SequentialAnimation {
                    NumberAnimation { target: climaIsla; property: "opacity"; to: 0; duration: Tema.tiempo("contenido") }
                    PropertyAction {}
                    NumberAnimation { target: climaIsla; property: "opacity"; to: 1; duration: Tema.tiempo("contenido") } } }
            }
            Texto {
                id: climaTexto
                visible: climaIsla.hay
                text: Math.round(climaIsla.d.temperatura || 0) + "°"
                estilo: "control"; tabular: true; font.weight: 600
                color: Tema.texto
                anchors.verticalCenter: parent.verticalCenter
            }
        }
        Rectangle {   // un punto entre el clima y la hora
            visible: climaIsla.hay && i.detalle.clima
            width: 3; height: 3; radius: 1.5
            color: Tema.alfa(Tema.textoFuerte, 0.35)
            anchors.verticalCenter: parent.verticalCenter
        }
        Texto {
            id: horaIsla
            text: Tema.hora(reloj.date)
            estilo: "control"; tabular: true; font.weight: 600
            color: Tema.textoVivo
            // solo el reloj abre el calendario al posar el puntero: de paso hacia los botones de la
            // música o las demás cápsulas no se abre nada
            HoverHandler { onHoveredChanged: Estado.hoverBarra("calendario", hovered, Estado.pantallaFoco) }
        }
    }
    // Debajo de la fila (z: -1): la cápsula de medios, sus botones y las demás cápsulas tienen su propio
    // clic y toman el ratón; antes esta zona iba encima y todo abría el calendario
    MouseArea { id: zona; z: -1; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                onClicked: ev => { ondaIsla.lanzar(ev.x, ev.y); if (Estado.porHover && Estado.panel && Estado.panel.nombre === "calendario") { Estado.porHover = false; return }
                                   Estado.alternarPanel("calendario") }
                onExited: Estado.hoverBarra("calendario", false, Estado.pantallaFoco) }
}
