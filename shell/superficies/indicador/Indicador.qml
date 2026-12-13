// SPDX-License-Identifier: GPL-3.0-or-later
// Indicadores de volumen y brillo (05 §7, 04 §5.4): píldora vertical en el borde derecho de la
// pantalla con el foco: una cápsula de vidrio con el valor arriba y, dentro, una pista hundida donde el
// relleno crece como cápsula: acento → acento2 (volumen)
// o acento2 → brillo_fin (brillo); el ícono va dentro, abajo. Entra en 480 ms desde +40 px (escala 0.85, desenfoque 6 → 0) y se
// va a los 1.5 s en 500 ms. En cada pulsación: golpe del ícono, aura en la punta y, en 0 y 100 %,
// un estirón. El volumen se sigue solo (Pipewire); el brillo lo avisa el motor por IPC.
import QtQuick
import QtQuick.Effects
import Quickshell
import Quickshell.Wayland
import Quickshell.Widgets
import Quickshell.Services.Pipewire
import qs.comun

PanelWindow {
    id: w
    required property var modelData
    screen: modelData
    readonly property bool aqui: Estado.pantallaFoco === modelData.name
    readonly property var dato: Estado.indicador          // { tipo, valor, mudo, n }
    property bool mostrar: false
    visible: mostrar || caja.opacity > 0.01
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.namespace: "aunori-indicador"
    exclusionMode: ExclusionMode.Ignore
    anchors.right: true
    margins.right: 22
    implicitWidth: 110; implicitHeight: 330
    color: "transparent"
    mask: Region {}                                         // no estorba al puntero

    readonly property bool brillo: dato && dato.tipo === "brillo"
    readonly property real valor: dato ? Math.max(0, Math.min(100, dato.valor)) : 0

    Timer { id: espera; interval: 1500; onTriggered: w.mostrar = false }
    property real _antes: -1
    onDatoChanged: {
        if (!dato || !aqui) return
        // brillitos (como en HarmonyOS 7): salen de la punta hacia donde va el valor, más si el cambio es grande
        const sube = _antes < 0 || valor >= _antes, salto = _antes < 0 ? 5 : Math.abs(valor - _antes)
        _antes = valor
        const py = pista.y + pista.height * (1 - valor / 100)
        chispas.rafaga(caja.width / 2, py, Math.min(12, 4 + Math.round(salto / 2)), "gesto", 0, sube ? -1 : 1)
        brillo_corre.restart()
        mostrar = true; espera.restart()
        golpe.restart(); aura.restart()
        if (!brillo && !(dato.mudo)) Avisos.sonar("audio-volume-change")
        if (valor <= 0 || valor >= 100) estiron.restart()
    }

    Item {
        id: caja
        width: 64; height: 264
        anchors.centerIn: parent
        opacity: w.mostrar ? 1 : 0
        scale: w.mostrar ? 1 : 0.92
        transform: Translate { id: corre; x: w.mostrar ? 0 : 16 }
        // entrada y salida con sus propias curvas y tiempos (04 §5.4)
        states: State { name: "dentro"; when: w.mostrar }
        transitions: [
            Transition { to: "dentro"
                NumberAnimation { target: caja; properties: "opacity"; from: 0; to: 1; duration: 480; easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") }
                NumberAnimation { target: caja; property: "scale"; from: 0.85; to: 1; duration: 480; easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") }
                NumberAnimation { target: corre; property: "x"; from: 40; to: 0; duration: 480; easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") }
                NumberAnimation { target: caja; property: "desenfoque"; from: 6 / 32; to: 0; duration: 480; easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") } },
            Transition { from: "dentro"
                NumberAnimation { target: caja; properties: "opacity"; to: 0; duration: 500; easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("sale") }
                NumberAnimation { target: caja; property: "scale"; to: 0.92; duration: 500; easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("sale") }
                NumberAnimation { target: corre; property: "x"; to: 16; duration: 500; easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("sale") }
                NumberAnimation { target: caja; property: "desenfoque"; to: 8 / 32; duration: 500; easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("sale") } }
        ]
        layer.enabled: true
        property real desenfoque: 0
        layer.effect: MultiEffect { blurEnabled: true; blurMax: 32; blur: caja.desenfoque; autoPaddingEnabled: true }

        Vidrio {
            id: pildora
            anchors.fill: parent
            radio: width / 2; elevado: true; flotante: true
            transform: Scale { id: estira; origin.y: w.valor >= 100 ? pildora.height : 0; yScale: 1 }

            Texto {   // el valor, arriba
                anchors.horizontalCenter: parent.horizontalCenter; y: 12
                text: Math.round(w.valor); estilo: "control"; tabular: true; font.weight: 700; color: Tema.textoFuerte
            }
            // la pista: una cápsula hundida; el relleno es otra cápsula que crece desde abajo
            ClippingRectangle {
                id: pista
                x: 6; y: 40
                width: parent.width - 12; height: parent.height - 46; radius: width / 2
                color: Tema.alfa(Tema.tinte, 0.09)
                border.width: 1; border.color: Tema.alfa(Tema.tinte, 0.08)
                ClippingRectangle {
                    id: relleno
                    anchors.bottom: parent.bottom
                    width: parent.width; radius: width / 2
                    height: w.valor > 0 ? Math.max(width, parent.height * w.valor / 100) : 0
                    Behavior on height { NumberAnimation { duration: 180; easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") } }
                    color: "transparent"
                    opacity: w.dato && w.dato.mudo ? 0.35 : 1
                    Rectangle {
                        anchors.fill: parent
                        gradient: Gradient {
                            GradientStop { position: 0; color: w.brillo ? Tema.brilloFin : Tema.acento2 }
                            GradientStop { position: 1; color: w.brillo ? Tema.acento2 : Tema.acento }
                        }
                    }
                    // labio de luz en la punta: se enciende con cada cambio
                    Rectangle {
                        id: punta
                        width: parent.width; height: 26
                        opacity: 0.25
                        gradient: Gradient {
                            GradientStop { position: 0; color: Tema.alfa(Tema.blanco, 0.70) }
                            GradientStop { position: 1; color: Tema.alfa(Tema.blanco, 0) }
                        }
                    }
                    // polvo de luz que sube dentro del relleno mientras se ve
                    Repeater {
                        model: 6
                        Rectangle {
                            id: mota
                            required property int index
                            readonly property real semilla: (index * 0.6180339) % 1
                            width: 2 + (index % 3); height: width; radius: width / 2
                            x: 8 + semilla * (relleno.width - 18)
                            color: Tema.alfa(Tema.blanco, 0.7)
                            property real t: semilla
                            y: relleno.height * (1 - t)
                            opacity: Math.sin(t * Math.PI) * 0.8
                            NumberAnimation on t {
                                running: w.mostrar && !Tema.reducido && Tema.conEfectos
                                from: 0; to: 1; loops: Animation.Infinite
                                duration: 1600 + mota.semilla * 1600
                            }
                        }
                    }
                    // destello que recorre el relleno en cada cambio
                    Rectangle {
                        id: destello
                        width: parent.width; height: 48
                        property real t: 1
                        y: parent.height - (parent.height + height) * t
                        gradient: Gradient {
                            GradientStop { position: 0; color: Tema.alfa(Tema.blanco, 0) }
                            GradientStop { position: 0.5; color: Tema.alfa(Tema.blanco, 0.45) }
                            GradientStop { position: 1; color: Tema.alfa(Tema.blanco, 0) }
                        }
                    }
                }
                Icono {   // dentro de la cápsula, abajo: oscuro sobre el relleno, claro sin él
                    id: ico
                    anchors.horizontalCenter: parent.horizontalCenter
                    y: parent.height - parent.width / 2 - lado / 2
                    lado: 22
                    color: relleno.height > parent.width * 0.8 ? Tema.sobreAcento : "transparent"
                    nombre: w.brillo ? "brillo" : (w.dato && (w.dato.mudo || w.valor === 0) ? "silencio" : "volumen")
                }
            }
        }
    }

    Particulas { id: chispas; parent: caja; anchors.fill: parent; z: 10 }
    NumberAnimation { id: brillo_corre; target: destello; property: "t"; from: 0; to: 1; duration: 620; easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") }

    // ── Micromovimientos (excepción de 04 §5.4: tiempos propios) ──
    SequentialAnimation {
        id: golpe
        NumberAnimation { target: ico; property: "scale"; to: 1.28; duration: 158; easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") }
        NumberAnimation { target: ico; property: "scale"; to: 1; duration: 292; easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
    }
    SequentialAnimation {
        id: aura
        NumberAnimation { target: punta; property: "opacity"; to: 1; duration: 200; easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") }
        NumberAnimation { target: punta; property: "opacity"; to: 0.25; duration: 1100; easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
    }
    SequentialAnimation {
        id: estiron
        NumberAnimation { target: estira; property: "yScale"; to: 1.04; duration: 140; easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") }
        NumberAnimation { target: estira; property: "yScale"; to: 0.98; duration: 160; easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
        NumberAnimation { target: estira; property: "yScale"; to: 1; duration: 160; easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
    }
}
