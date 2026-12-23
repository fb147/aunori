// SPDX-License-Identifier: GPL-3.0-or-later
// El menú pequeño de «¿Qué haremos hoy?» (05 §19): bajo la tarjeta elegida (o encima, si abajo no
// cabe), con una flecha hacia ella. «Inicio» y cada elemento, con lo que va a abrir: la tienda en
// Juegos; en lo demás, su arranque, sus apps, o su carpeta y el navegador (los íconos son los de
// sus apps). La lupa leve (1.05) la pone Hoy en «lupas».
import QtQuick
import qs.comun

Item {
    id: m
    property var opciones: []                // { t1, t2, sigla, icono, chips: [ruta de ícono], tipo, elemento }
    property color color: Tema.acento
    property int fo: 0
    property bool abierto: false
    property bool arriba: false
    property real flechaX: width / 2
    property real maxAncho: 1200
    property var lupas: []
    signal elegir(int j)
    signal enfocar(int j)
    readonly property alias fila: fila
    readonly property alias rep: rep

    readonly property real _anchoNatural: {
        let s = 0
        for (let i = 0; i < rep.count; i++) {
            const it = rep.itemAt(i)
            if (it) s += it.natural + (i > 0 ? fila.spacing : 0)
        }
        return s
    }
    // si no caben en una fila, todas del ancho de la mayor: las columnas quedan derechas
    readonly property real _parejo: {
        if (_anchoNatural <= maxAncho) return 0
        let s = 0
        for (let i = 0; i < rep.count; i++) s = Math.max(s, rep.itemAt(i) ? rep.itemAt(i).natural : 0)
        return Math.min(s, maxAncho)
    }
    readonly property real _ancho: {
        if (!_parejo) return Math.max(150, _anchoNatural)
        const paso = _parejo + fila.spacing, n = Math.min(rep.count, Math.floor((maxAncho + fila.spacing) / paso))
        return n * paso - fila.spacing
    }
    implicitWidth: _ancho + 18
    implicitHeight: fila.implicitHeight + 18
    opacity: abierto ? 1 : 0
    visible: opacity > 0.01
    enabled: abierto
    Behavior on opacity { NumberAnimation { duration: Llegada.ms("opcion"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") } }
    transform: Scale {
        origin.x: m.flechaX; origin.y: m.arriba ? m.height : 0
        xScale: m.abierto ? 1 : 0.97; yScale: xScale
        Behavior on xScale { NumberAnimation { duration: Llegada.ms("submenu"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") } }
    }

    // la flecha, del mismo vidrio
    Rectangle {
        x: m.flechaX - 7; y: m.arriba ? m.height - 7 : -7
        width: 14; height: 14; rotation: 45; radius: 3
        color: Tema.alfa(Tema.vidrioElevado, 0.9)
        border.width: 1; border.color: Tema.alfa(Tema.bordeVidrio, 0.5)
    }
    Vidrio { anchors.fill: parent; radio: Tema.radios.panel; elevado: true; flotante: true }
    MouseArea { anchors.fill: parent }

    Flow {
        id: fila
        x: 9; y: 9
        width: m._ancho + 1               // el redondeo no baja la última a otra fila
        spacing: 8
        Repeater {
            id: rep
            model: m.opciones
            Item {
                id: op
                required property var modelData
                required property int index
                readonly property bool foco: m.fo === index
                readonly property real natural: Math.max(150, cont.implicitWidth + 22)
                width: m._parejo || natural; height: cont.implicitHeight + 18
                property real aparecer: 0
                opacity: aparecer
                transform: [
                    Scale { origin.x: op.width / 2; origin.y: op.height / 2; xScale: m.lupas[op.index] || 1; yScale: xScale },
                    Translate { y: (1 - op.aparecer) * -4 }
                ]
                SequentialAnimation {
                    running: m.abierto
                    onStarted: op.aparecer = 0
                    PauseAnimation { duration: Llegada.ms("opcion_pausa") + op.index * Llegada.ms("opcion_paso") }
                    NumberAnimation { target: op; property: "aparecer"; to: 1; duration: Llegada.ms("opcion"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
                }
                Rectangle {
                    anchors.fill: parent; radius: 15
                    color: Tema.alfa(Tema.tinte, op.foco ? 0.09 : 0)
                    border.width: 1; border.color: Tema.alfa(m.color, op.foco ? 0.5 : 0)
                    Behavior on color { ColorAnimation { duration: Tema.tiempo("hover") } }
                }
                Row {
                    id: cont
                    x: 9; anchors.verticalCenter: parent.verticalCenter
                    spacing: 11
                    Rectangle {
                        width: 36; height: 36; radius: 11
                        gradient: Gradient {
                            GradientStop { position: 0; color: Tema.mezcla(m.color, Tema.blanco, 0.38) }
                            GradientStop { position: 1; color: m.color }
                        }
                        Icono { visible: !!op.modelData.icono; anchors.centerIn: parent; nombre: op.modelData.icono || ""; lado: 20; color: Tema.blanco }
                        Texto { visible: !op.modelData.icono; anchors.centerIn: parent; estilo: "meta"; font.weight: Font.ExtraBold
                                color: Tema.blanco; text: op.modelData.sigla || "" }
                    }
                    Column {
                        anchors.verticalCenter: parent.verticalCenter
                        spacing: 2
                        Texto { estilo: "control"; font.weight: Font.Bold; color: Tema.textoVivo; text: op.modelData.t1 }
                        Row {
                            spacing: 5
                            Repeater {
                                model: op.modelData.chips || []
                                IconoImagen { required property var modelData; width: 17; height: 17; source: modelData
                                              anchors.verticalCenter: parent.verticalCenter }
                            }
                            Texto { estilo: "meta"; color: Tema.textoSecundario; text: op.modelData.t2 }
                        }
                    }
                }
                MouseArea {
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onEntered: m.enfocar(op.index)
                    onClicked: { m.enfocar(op.index); m.elegir(op.index) }
                }
            }
        }
    }
}
