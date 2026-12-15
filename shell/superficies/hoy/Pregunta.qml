// SPDX-License-Identifier: GPL-3.0-or-later
// La pregunta de «¿Qué haremos hoy?» (05 §19): letra por letra, cada una sube 6 px y aparece
// 48 ms después de la anterior, con un resplandor leve del acento detrás (03 §4: tamaño «llegada»).
import QtQuick
import QtQuick.Effects
import qs.comun

Row {
    id: p
    property var hoy: null
    readonly property string frase: Idioma.t("¿Qué haremos hoy?")
    layer.enabled: Tema.conEfectos
    layer.effect: MultiEffect {
        shadowEnabled: true
        shadowColor: Tema.alfa(Tema.acento, 0.22)
        shadowBlur: 1
        shadowVerticalOffset: 2
        shadowHorizontalOffset: 0
    }
    Repeater {
        model: p.frase.split("")
        Texto {
            id: l
            required property string modelData
            required property int index
            estilo: "llegada"; color: Tema.textoVivo
            text: modelData === " " ? " " : modelData
            property real a: 0
            opacity: a
            transform: Translate { y: (1 - l.a) * 6 }
            SequentialAnimation {
                id: an
                PropertyAction { target: l; property: "a"; value: 0 }
                PauseAnimation { duration: Llegada.ms("letra_pausa") + l.index * Llegada.ms("letra_paso") }
                NumberAnimation { target: l; property: "a"; to: 1; duration: Llegada.ms("letra"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
            }
            Connections { target: p.hoy; function onArranco() { an.restart() } }
            Component.onCompleted: if (Llegada.fase === "llegada") an.restart(); else a = 1
        }
    }
}
