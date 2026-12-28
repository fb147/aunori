// SPDX-License-Identifier: GPL-3.0-or-later
// Lo que se dibuja en la luz de arriba (05 §20, 13 §10.10), aparte de su ventana para poder probarla.
// Abriendo el micrófono, un tramo corto y tenue: aún no oye. Escuchando se abre a todo el ancho y el
// resplandor sube con tu voz; en una pausa se va cerrando, porque ahí termina. Transcribiendo, un tramo
// corto que late; pensando, corre de lado a lado; mirando tu pantalla, completa y de otro color; contestando cambia de color y sube con su voz;
// confirmando se queda quieta en «aviso». Cuando oye tu voz, un destello y la línea gruesa mientras hablas; si
// la interrumpiste, además se cierra y se abre de golpe: así se ve en qué momento te oyó.
import QtQuick
import qs.comun

Item {
    id: l
    property string estado: "escuchando"
    property real nivel: 0
    property real cierre: 0                 // 0 a 1: cuánto lleva la pausa que termina la escucha
    property bool oyendo: true              // el micrófono ya entrega audio
    property bool oigo: false               // ya oyó tu voz
    property bool mira: false               // está mirando la pantalla (13 §5.5)
    property real resta: 1                  // esperando otra frase: qué parte del rato le queda
    property bool encendida: true
    readonly property bool escucha: estado === "escuchando"
    readonly property bool abriendo: escucha && !oyendo
    readonly property bool transcribe: estado === "transcribiendo"
    readonly property bool piensa: estado === "pensando" && !mira
    readonly property color tono: estado === "confirmando" ? Tema.aviso : estado === "hablando" || mira ? Tema.acento2 : Tema.acento
    property real abierta: encendida ? 1 : 0
    Behavior on abierta { enabled: !Tema.reducido; NumberAnimation { duration: Tema.tiempo(l.encendida ? "pildora_entra" : "pildora_sale"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") } }
    // qué tanto del borde ocupa: es lo que dice si ya oye, si está por terminar o si ya terminó
    property real ancho: abriendo ? 0.1 : transcribe ? 0.14 : escucha ? Math.min(0.15 + 0.85 * resta, 1 - 0.8 * cierre) : 1
    Behavior on ancho { enabled: !Tema.reducido; NumberAnimation { duration: Tema.tiempo("pildora_entra"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") } }
    property real destello: 0               // 1 al oírte, y baja
    property real abre: 1                   // al interrumpirla, de 0 a 1
    property string antes: ""               // qué hacía antes de escucharte
    onEstadoChanged: if (!escucha) antes = estado
    onOigoChanged: {
        if (!oigo || Tema.reducido) return
        brilla.restart()
        if (antes === "hablando" || antes === "pensando") golpe.restart()
        antes = ""
    }
    NumberAnimation { id: brilla; target: l; property: "destello"; from: 1; to: 0; duration: Tema.tiempo("brillo_ficha"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
    NumberAnimation { id: golpe; target: l; property: "abre"; from: 0; to: 1; duration: Tema.tiempo("pildora_entra"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
    property real late: 1
    SequentialAnimation on late {
        running: l.transcribe && !Tema.reducido && l.visible; loops: Animation.Infinite
        onRunningChanged: if (!running) l.late = 1
        NumberAnimation { to: 0.35; duration: Tema.tiempo("latido") / 2; easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
        NumberAnimation { to: 1; duration: Tema.tiempo("latido") / 2; easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
    }
    implicitHeight: 72

    Rectangle {   // el resplandor
        width: parent.width; height: parent.height
        opacity: l.abierta * (l.abriendo ? 0.08 : l.piensa || l.transcribe ? 0.18 : l.mira ? 0.7 : l.estado === "confirmando" ? 0.5 : Math.min(1, 0.3 + 0.7 * l.nivel + 0.7 * l.destello) * (1 - 0.7 * l.cierre))
        Behavior on opacity { enabled: !Tema.reducido; NumberAnimation { duration: Tema.tiempo("voz") } }
        gradient: Gradient {
            GradientStop { position: 0; color: Tema.alfa(l.tono, 0.42); Behavior on color { MovColor { clave: "hover" } } }
            GradientStop { position: 0.35; color: Tema.alfa(l.tono, 0.14) }
            GradientStop { position: 1; color: Tema.alfa(l.tono, 0) }
        }
    }
    Rectangle {   // la línea, que se abre y se cierra desde el centro
        anchors.horizontalCenter: parent.horizontalCenter
        width: parent.width * l.abierta * l.ancho * l.abre
        height: l.oigo ? (Tema.reducido ? 6 : 4 + 5 * l.nivel) : 3
        Behavior on height { enabled: !Tema.reducido; NumberAnimation { duration: Tema.tiempo("voz") } }
        opacity: l.piensa ? 0.3 : l.abriendo ? 0.45 : l.late
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop { position: 0; color: Tema.alfa(l.tono, 0) }
            GradientStop { position: 0.3; color: l.tono }
            GradientStop { position: 0.7; color: l.tono }
            GradientStop { position: 1; color: Tema.alfa(l.tono, 0) }
        }
    }
    Rectangle {   // pensando: un tramo que va y viene
        id: tramo
        visible: l.piensa && l.abierta > 0.5
        width: parent.width * 0.28; height: 3
        property real donde: 0.5
        x: (parent.width - width) * donde
        SequentialAnimation on donde {
            running: tramo.visible && !Tema.reducido; loops: Animation.Infinite
            NumberAnimation { to: 1; duration: Tema.tiempo("barrido"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
            NumberAnimation { to: 0; duration: Tema.tiempo("barrido"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
        }
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop { position: 0; color: Tema.alfa(Tema.acento2, 0) }
            GradientStop { position: 0.5; color: Tema.acento2 }
            GradientStop { position: 1; color: Tema.alfa(Tema.acento2, 0) }
        }
    }
}
