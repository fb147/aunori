// SPDX-License-Identifier: GPL-3.0-or-later
// Las barras de voz del asistente (05 §20, 13 §10.10). Escuchando siguen tu voz, en «acento»; contestando,
// la suya, en «acento2»; confirmando, quietas en «aviso». En una pausa se apagan de los lados al centro: ahí
// termina la escucha. Transcribiendo laten las del centro; pensando, una ola corre por ellas. Solo se mueven
// cuando llega un nivel nuevo (unas 8 veces por segundo). Con movimiento reducido no laten ni corren.
import QtQuick

Item {
    id: o
    property string estado: Asistente.estado
    property real nivel: Asistente.nivel
    property int barras: 32
    property real cierre: Asistente.cierre
    property bool oyendo: Asistente.oyendo
    property bool mira: Asistente.mirando !== ""       // mirando la pantalla: el mismo color que la luz
    readonly property bool transcribe: estado === "transcribiendo"
    readonly property bool piensa: estado === "pensando"
    readonly property real prende: estado !== "escuchando" ? 1 : oyendo ? 1 - 0.85 * cierre : 0   // qué parte sigue encendida
    readonly property color tono: estado === "confirmando" ? Tema.aviso : estado === "hablando" || mira ? Tema.acento2 : Tema.acento
    implicitHeight: 28

    property int vuelta: 0                  // cambia el dibujo con cada nivel: así no sube y baja en bloque
    onNivelChanged: vuelta = (vuelta + 1) % 997
    property real fase: 0
    NumberAnimation on fase { running: o.piensa && !Tema.reducido && o.visible; from: -0.2; to: 1.2; duration: Tema.tiempo("barrido"); loops: Animation.Infinite }

    property real late: 1
    SequentialAnimation on late {
        running: o.transcribe && !Tema.reducido && o.visible; loops: Animation.Infinite
        onRunningChanged: if (!running) o.late = 1
        NumberAnimation { to: 0.3; duration: Tema.tiempo("latido") / 2; easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
        NumberAnimation { to: 1; duration: Tema.tiempo("latido") / 2; easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
    }

    Repeater {
        model: o.barras
        Rectangle {
            required property int index
            readonly property real lugar: (index + 0.5) / o.barras
            readonly property real cerca: 1 - Math.abs(lugar - 0.5) * 1.5                          // más alta al centro
            readonly property real azar: 0.45 + 0.55 * Math.abs(Math.sin(index * 12.9898 + o.vuelta * 7.233))
            readonly property bool viva: Math.abs(lugar - 0.5) * 2 <= o.prende
            readonly property real cuanto: o.transcribe ? Math.exp(-Math.pow((lugar - 0.5) * 9, 2)) * 0.7 * o.late
                                         : o.piensa ? (Tema.reducido ? 0.25 : Math.exp(-Math.pow((lugar - o.fase) * 7, 2)) * 0.8)
                                                    : viva ? Math.min(1, o.nivel * 1.5) * cerca * azar : 0
            width: Math.max(2, o.width / o.barras * 0.52); radius: width / 2
            x: lugar * o.width - width / 2
            height: Math.max(width, o.height * cuanto)
            anchors.verticalCenter: parent.verticalCenter
            color: Tema.alfa(o.tono, viva ? 0.35 + 0.65 * Math.min(1, cuanto * 1.6) : 0.12)
            Behavior on height { enabled: !o.piensa && !o.transcribe && !Tema.reducido; NumberAnimation { duration: Tema.tiempo("crecer"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") } }
        }
    }
}
