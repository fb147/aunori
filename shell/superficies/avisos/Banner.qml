// SPDX-License-Identifier: GPL-3.0-or-later
// Un aviso: ícono de la app, título, texto (3 líneas como máximo) y hasta 3 botones. Entra desde la
// derecha, se acerca apenas y un reflejo de luz cruza su filo de arriba (como la luz de las cintas
// del fondo); arrastrado a la derecha se descarta y deja partículas; hacia arriba se guarda.
// «enCentro»: la misma tarjeta dentro del centro de avisos (sin reloj ni gestos; × lo borra).
// Un recordatorio lleva el color de su elemento: un velo sobre el vidrio, el filo y su ficha con la
// insignia de su entorno (CaraAviso), para saber de dónde es sin leerlo.
import QtQuick
import Quickshell
import Quickshell.Widgets
import qs.comun
import qs.controles

Item {
    id: b
    property var aviso
    property bool enCentro: false
    readonly property bool recordatorio: aviso.tipo === "recordatorio"
    readonly property var el: aviso.elemento ? (Estado.elementos.find(x => x.id === b.aviso.elemento) || null) : null
    readonly property var ent: el ? (Estado.entornos.find(x => x.id === b.el.entorno) || null) : null
    readonly property color tono: el ? Tema.elemento(el.color) : Tema.acento
    readonly property int ladoIcono: recordatorio ? 36 : 30
    signal estalla(real x, real y)
    implicitHeight: caja.height
    height: caja.height

    property real entra: enCentro ? 1 : 0
    property bool saliendo: false
    Component.onCompleted: if (!enCentro) { if (Avisos.entro(aviso)) entra = 1; else { animEntra.start(); if (Tema.conEfectos && !Tema.reducido) reflejoAnim.restart() } }
    NumberAnimation { id: animEntra; target: b; property: "entra"; from: 0; to: 1; duration: Tema.tiempo("avisos") * 1.6
                      easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("rebote") }   // llega y se asienta
    SequentialAnimation {
        id: animSale
        NumberAnimation { target: b; property: "entra"; to: 0; duration: Tema.tiempo("avisos")
                          easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("sale") }
        ScriptAction { script: Avisos.descartar(b.aviso) }
    }
    function salir() { if (b.enCentro) Avisos.borrar(b.aviso); else if (!b.saliendo) { b.saliendo = true; animEntra.stop(); animSale.start() } }

    // El reloj: 5 s, detenido con el puntero encima de cualquiera; los críticos se quedan
    Timer {
        running: !b.enCentro && !b.saliendo && b.aviso.urgencia < 2 && !Avisos.pausa
        interval: Tema.espera("aviso") || 5000
        onTriggered: b.salir()
    }

    Vidrio {
        id: caja
        width: parent.width
        height: col.implicitHeight + 28
        property real dragX: arrastre.active ? Math.max(0, arrastre.translation.x) : 0
        property real dragY: arrastre.active ? Math.min(0, arrastre.translation.y) : 0
        Behavior on dragX { enabled: !arrastre.active; Mov { clave: "avisos"; curvaNombre: "entra" } }
        Behavior on dragY { enabled: !arrastre.active; Mov { clave: "avisos"; curvaNombre: "entra" } }
        x: dragX + (1 - b.entra) * 32
        y: dragY
        opacity: Math.min(1, b.entra * 1.4) * (1 - Math.min(1, Math.max(0, x - (1 - b.entra) * 32) / 260))
        transform: Scale { origin.x: caja.width; origin.y: caja.height / 2; xScale: 0.97 + 0.03 * b.entra; yScale: xScale }
        elevado: true; flotante: true; traslucido: !b.enCentro
        radio: 20
        activo: b.aviso.urgencia === 2
        Rectangle {
            visible: b.aviso.urgencia === 2
            anchors.fill: parent; radius: 20; color: "transparent"
            border.width: 1; border.color: Tema.alfa(Tema.error, 0.55)
        }
        Rectangle {   // recordatorio: el color de su elemento entra por la izquierda y se desvanece; el vidrio sigue
            visible: b.recordatorio && !!b.el && b.aviso.urgencia < 2   // sin elemento: vidrio solo (no se confunde con uno)
            anchors.fill: parent; radius: 20
            gradient: Gradient { orientation: Gradient.Horizontal
                GradientStop { position: 0; color: Tema.alfa(b.tono, 0.62) }      // se nota aun sobre fondo oscuro y vidrio muy transparente
                GradientStop { position: 0.5; color: Tema.alfa(b.tono, 0.30) }
                GradientStop { position: 1; color: Tema.alfa(b.tono, 0.12) } }
            border.width: 1; border.color: Tema.alfa(b.tono, 0.85)
        }
        // Al llegar: un reflejo cruza el filo de arriba, de izquierda a derecha, y se apaga
        Item {
            id: reflejo
            property real t: 0
            visible: reflejoAnim.running
            x: 20; width: parent.width - 40; height: 3; clip: true
            Rectangle {
                width: parent.width * 0.5; height: 1
                x: -width + reflejo.t * (parent.width + width)
                opacity: Math.sin(reflejo.t * Math.PI)
                gradient: Gradient { orientation: Gradient.Horizontal
                    GradientStop { position: 0; color: "transparent" }
                    GradientStop { position: 0.5; color: Tema.alfa(Tema.brilloFin, 0.95 * Tema.luz) }
                    GradientStop { position: 1; color: "transparent" } }
            }
            Rectangle {   // su luz se derrama apenas bajo el filo
                y: 1; width: parent.width * 0.5; height: 2
                x: -width + reflejo.t * (parent.width + width)
                opacity: Math.sin(reflejo.t * Math.PI) * 0.5
                gradient: Gradient { orientation: Gradient.Horizontal
                    GradientStop { position: 0; color: "transparent" }
                    GradientStop { position: 0.5; color: Tema.alfa(b.tono, 0.55 * Tema.luz) }
                    GradientStop { position: 1; color: "transparent" } }
            }
        }
        NumberAnimation { id: reflejoAnim; target: reflejo; property: "t"; from: 0; to: 1; duration: Tema.tiempo("onda_larga")
                          easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
        // Línea sutil de tiempo restante (se pausa al pasar el puntero encima)
        Item {
            visible: !b.enCentro && !b.saliendo && b.aviso.urgencia < 2
            anchors { left: parent.left; right: parent.right; bottom: parent.bottom; leftMargin: 18; rightMargin: 18; bottomMargin: 1 }
            height: 2; clip: true
            Rectangle {
                id: barraTiempo
                property real frac: 1
                width: parent.width * frac; height: parent.height; radius: 1
                gradient: Gradient {
                    orientation: Gradient.Horizontal
                    GradientStop { position: 0; color: Tema.alfa(b.tono, 0.80) }
                    GradientStop { position: 1; color: Tema.alfa(Tema.brilloFin, 0.90) }
                }
                NumberAnimation on frac {
                    running: !b.enCentro && !b.saliendo && b.aviso.urgencia < 2
                    paused: Avisos.pausa
                    from: 1; to: 0
                    duration: Tema.espera("aviso") || 5000
                }
            }
        }

        HoverHandler { onHoveredChanged: if (!b.enCentro) Avisos.pausa = hovered }
        DragHandler {
            id: arrastre
            enabled: !b.enCentro && !b.saliendo
            target: null
            onActiveChanged: if (!active) {
                if (translation.x > 120) { b.estalla(b.width - 40, b.height / 2); Avisos.descartar(b.aviso) }
                else if (translation.y < -50) b.salir()
            }
        }

        Column {
            id: col
            x: 14; y: 14
            width: parent.width - 28
            spacing: 8
            Row {
                spacing: 10
                width: parent.width
                Item {
                    width: b.ladoIcono; height: b.ladoIcono
                    CaraAviso { visible: b.recordatorio; anchors.fill: parent; lado: b.ladoIcono; elemento: b.el; entorno: b.ent }
                    IconoImagen {
                        anchors.fill: parent
                        visible: b.aviso.app !== "Aunori" && !b.recordatorio
                        source: b.aviso.icono.indexOf("/") === 0 ? "file://" + b.aviso.icono
                                : Quickshell.iconPath(b.aviso.icono || (Estado.entrada(b.aviso.app.toLowerCase()) || { icon: "" }).icon, "dialog-information")
                    }
                    Icono { visible: b.aviso.app === "Aunori" && !b.recordatorio; anchors.centerIn: parent; nombre: "casa"; lado: 22 }
                }
                Column {
                    width: parent.width - b.ladoIcono - 10 - 34
                    anchors.verticalCenter: b.recordatorio ? parent.verticalCenter : undefined
                    spacing: 2
                    Row {   // repetido: «×N» junto al título
                        width: parent.width; spacing: 6
                        Texto { id: tit; width: parent.width - (veces.visible ? veces.width + 6 : 0); text: b.aviso.titulo || b.aviso.app; estilo: "control"; font.weight: 700
                                color: Tema.textoFuerte; elide: Text.ElideRight; textFormat: Text.PlainText }
                        Rectangle {
                            id: veces
                            visible: (b.aviso.veces || 1) > 1
                            anchors.verticalCenter: tit.verticalCenter
                            width: nVeces.implicitWidth + 12; height: nVeces.implicitHeight + 2; radius: height / 2
                            color: Tema.alfa(Tema.tinte, 0.16)
                            border.width: 1; border.color: Tema.alfa(Tema.bordeVidrio, 0.18)
                            Texto { id: nVeces; anchors.centerIn: parent; text: "×" + (b.aviso.veces || 1); estilo: "meta"; font.weight: 700
                                    color: Tema.textoFuerte; textFormat: Text.PlainText }
                        }
                    }
                    Texto { width: parent.width; visible: text !== ""; text: b.aviso.texto || ""; estilo: "meta"; color: Tema.texto
                            wrapMode: Text.WordWrap; maximumLineCount: 3; elide: Text.ElideRight; textFormat: Text.PlainText }
                }
                Item {
                    width: 24; height: 24
                    Toque { pulsado: zx.pressed; hundir: 0.90 }   // el toque de Aunori: se hunde y sube con un rebote medido (04 §1.8)
                    Rectangle { anchors.fill: parent; radius: 12; color: Tema.alfa(Tema.tinte, zx.containsMouse ? 0.16 : 0)
                                Behavior on color { MovColor { clave: "hover" } } }
                    Icono { anchors.centerIn: parent; nombre: "cerrar"; lado: 11; opacity: zx.containsMouse ? 1 : 0.5 }
                    MouseArea { id: zx; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                onClicked: b.salir() }
                }
            }
            Row {
                visible: b.aviso.acciones.length > 0
                x: b.ladoIcono + 10; spacing: 8
                Repeater {
                    model: b.aviso.acciones.slice(0, 3)
                    Boton { required property var modelData; required property int index
                            mini: true; tipo: index === 0 ? "principal" : "secundario"; texto: modelData.texto
                            onPulsado: Avisos.actuar(b.aviso, index) }
                }
            }
        }
    }
}
