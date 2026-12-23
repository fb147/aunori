// SPDX-License-Identifier: GPL-3.0-or-later
// Indicadores de volumen y brillo (05 §7, 04 §5.4): píldora vertical en el borde derecho de la
// pantalla con el foco: una cápsula de vidrio con el valor arriba y, dentro, una pista hundida donde el
// relleno crece como cápsula: acento → acento2 (volumen)
// o acento2 → brillo_fin (brillo); el ícono va dentro, abajo. Entra en 480 ms desde +40 px (escala 0.94, desenfoque 6 → 0;
// se ve desde los primeros 220 ms) y se va a los 1.5 s en 500 ms. El relleno sigue el valor sin escalones
// (los pasos se empalman aunque la tecla se repita cada 40 ms). En cada pulsación, luz y nunca chispas:
// «energía» sube al instante y se apaga despacio; enciende la punta, su halo dentro y fuera de la
// cápsula y el número, y una franja recorre el relleno en el sentido del cambio. Mientras se ve, la luz
// de la punta respira. Al tope, la cápsula late. El volumen se sigue solo (Pipewire); el brillo lo avisa
// el motor por IPC. La ventana la pone Indicador o, en Modo lite, Colgadas (superficies/paneles).
import QtQuick
import QtQuick.Effects
import QtQuick.Shapes
import Quickshell.Widgets
import Quickshell.Services.Pipewire
import qs.comun

Item {
    id: w
    required property var pantalla           // la pantalla (ShellScreen)
    property bool turno: true                // ¿es esta ventana la que lo lleva ahora?
    property bool enPasos: false             // en pocos cuadros contados (Emergente)
    property point origen: Qt.point(0, 0)    // dónde empieza en la pantalla la ventana que lo lleva
    readonly property bool aqui: turno && Estado.pantallaFoco === pantalla.name
    readonly property var dato: Estado.indicador          // { tipo, valor, mudo, n }
    property bool mostrar: false
    // en Modo lite o encima del juego, todo es instantáneo y sin luz animada (03 §6.6): cada tiempo propio × 0
    readonly property real ritmo: Tema.sinMovimiento ? 0 : 1
    readonly property bool abierto: mostrar
    readonly property bool vivo: mostrar || caja.opacity > 0.01
    // hasta la orilla de la pantalla: entra desde +40 px y, sin ese sitio, se veía cortada; a los lados, el de su sombra
    width: 28 + 64 + 45; height: 344
    readonly property real px: pantalla.width - width
    readonly property real py: Math.round((pantalla.height - height) / 2)
    x: px - origen.x; y: py - origen.y

    readonly property bool brillo: dato && dato.tipo !== "volumen"      // el de la pantalla o la luz del teclado
    readonly property real valor: dato ? Math.max(0, Math.min(100, dato.valor)) : 0

    Timer { id: espera; interval: 1500; onTriggered: w.mostrar = false }
    property real _antes: -1
    property string _tipoAntes: ""
    property real energia: 0                                // la luz de cada pulsación: sube al instante, se apaga despacio
    property bool subiendo: true
    onDatoChanged: {
        if (!dato || !aqui) return
        const mismo = _tipoAntes === dato.tipo && mostrar
        if (mismo && valor !== _antes) subiendo = valor > _antes
        // la franja: en cada cambio, salvo que vaya empezando (con la tecla pulsada, una cada ~0.4 s)
        if (ritmo > 0 && (!corre_luz.running || destello.t > 0.38)) corre_luz.restart()
        if (mismo && valor === _antes && (valor >= 100 || valor <= 0)) toque.latir()   // al tope: late
        _antes = valor; _tipoAntes = dato.tipo
        mostrar = true; espera.restart()
        if (ritmo > 0) aura.restart()
        if (!brillo && !(dato.mudo)) Avisos.sonar("audio-volume-change")
    }

    Item {
        id: caja
        x: 28; width: 64; height: 264
        anchors.verticalCenter: parent.verticalCenter
        Pasos { id: pasos; dentro: w.mostrar && Tema.modoLite; contados: w.enPasos && Tema.conPasos }
        opacity: Tema.modoLite ? pasos.valor : w.mostrar ? 1 : 0
        scale: Tema.modoLite ? 0.96 + 0.04 * pasos.valor : w.mostrar ? 1 : 0.96
        transform: Translate { id: corre; x: Tema.modoLite ? 16 * (1 - pasos.valor) : w.mostrar ? 0 : 16 }
        // entrada y salida con sus propias curvas y tiempos (04 §5.4)
        states: State { name: "dentro"; when: w.mostrar && !Tema.modoLite }
        transitions: [
            Transition { to: "dentro"
                NumberAnimation { target: caja; properties: "opacity"; from: 0; to: 1; duration: 220 * w.ritmo; easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") }
                NumberAnimation { target: caja; property: "scale"; from: 0.94; to: 1; duration: 480 * w.ritmo; easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") }
                NumberAnimation { target: corre; property: "x"; from: 40; to: 0; duration: 480 * w.ritmo; easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("rebote") }
                NumberAnimation { target: caja; property: "desenfoque"; from: 6 / 32; to: 0; duration: 480 * w.ritmo; easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") } },
            Transition { from: "dentro"
                NumberAnimation { target: caja; properties: "opacity"; to: 0; duration: 500 * w.ritmo; easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("sale") }
                NumberAnimation { target: caja; property: "scale"; to: 0.96; duration: 500 * w.ritmo; easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("sale") }
                NumberAnimation { target: corre; property: "x"; to: 16; duration: 500 * w.ritmo; easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("sale") }
                NumberAnimation { target: caja; property: "desenfoque"; to: 8 / 32; duration: 500 * w.ritmo; easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("sale") } }
        ]
        layer.enabled: desenfoque > 0.002                   // solo mientras entra o sale: quieta, sin capa extra
        property real desenfoque: 0
        Toque { id: toque; objetivo: pildora; pulsado: false }
        layer.effect: MultiEffect { blurEnabled: true; blurMax: 32; blur: caja.desenfoque; autoPaddingEnabled: true }

        Vidrio {
            id: pildora
            anchors.fill: parent
            radio: width / 2; elevado: true; flotante: true

            Texto {   // el valor, arriba: crece apenas y se aclara con la luz de cada pulsación
                anchors.horizontalCenter: parent.horizontalCenter; y: 12
                text: Math.round(w.valor); estilo: "control"; tabular: true; font.weight: 700
                color: Tema.mezcla(Tema.textoFuerte, Tema.brilloFin, (Tema.textoFuerte.hslLightness > 0.5 ? 0.35 : 0) * w.energia)   // en temas claros, sin perder contraste
                scale: 1 + 0.06 * w.energia
            }
            // el halo de la punta: ilumina el vidrio alrededor del valor y respira mientras se ve
            Shape {
                id: haloP
                visible: Tema.conEfectos && opacity > 0.01
                width: 110; height: 90
                x: (parent.width - width) / 2
                y: pista.y + pista.height - relleno.height - height / 2   // sigue al relleno ya animado: sin animación propia (iba detrás)
                property real respira: 0
                opacity: Math.min(1, (0.30 + 0.20 * respira) * (w.dato && w.dato.mudo ? 0.3 : 1) + 0.60 * w.energia)
                scale: 1 + 0.18 * w.energia
                SequentialAnimation on respira {
                    running: w.mostrar && !Tema.reducido && Tema.conEfectos; loops: Animation.Infinite
                    NumberAnimation { to: 1; duration: 1600; easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
                    NumberAnimation { to: 0; duration: 1600; easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
                }
                preferredRendererType: Shape.CurveRenderer
                ShapePath {
                    strokeWidth: -1; strokeColor: "transparent"
                    fillGradient: RadialGradient {
                        centerX: 55; centerY: 45; focalX: 55; focalY: 45; centerRadius: 55; focalRadius: 0
                        GradientStop { position: 0; color: Tema.alfa(Tema.brilloFin, 0.50) }
                        GradientStop { position: 0.45; color: Tema.alfa(w.brillo ? Tema.brilloFin : Tema.acento2, 0.20) }
                        GradientStop { position: 1; color: Tema.alfa(Tema.acento2, 0) }
                    }
                    PathRectangle { x: 0; y: 0; width: 110; height: 90; radius: 45 }
                }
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
                    // empalma los pasos: con la tecla pulsada sube parejo, sin arrancar y frenar en cada uno
                    Behavior on height { enabled: w.ritmo > 0; SmoothedAnimation { velocity: 900; duration: 240; reversingMode: SmoothedAnimation.Eased } }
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
                        width: parent.width; height: 26 + 10 * w.energia
                        opacity: 0.25 + 0.75 * w.energia
                        gradient: Gradient {
                            GradientStop { position: 0; color: Tema.alfa(Tema.blanco, 0.70) }
                            GradientStop { position: 1; color: Tema.alfa(Tema.blanco, 0) }
                        }
                    }
                    // polvo de luz que sube muy despacio dentro del relleno mientras se ve
                    Repeater {
                        model: 4
                        Rectangle {
                            id: mota
                            required property int index
                            readonly property real semilla: (index * 0.6180339) % 1
                            width: 2 + (index % 3); height: width; radius: width / 2
                            x: 8 + semilla * (relleno.width - 18)
                            color: Tema.alfa(Tema.blanco, 0.5)
                            property real t: semilla
                            y: relleno.height * (1 - t)
                            opacity: Math.sin(t * Math.PI) * 0.7
                            NumberAnimation on t {
                                running: w.mostrar && !Tema.reducido && Tema.conEfectos
                                from: 0; to: 1; loops: Animation.Infinite
                                duration: 2800 + mota.semilla * 2200
                            }
                        }
                    }
                    // destello que recorre el relleno en cada cambio
                    Rectangle {
                        id: destello
                        width: parent.width; height: 90
                        property real t: 1
                        visible: t < 1
                        // al subir va hacia la punta; al bajar, desde la punta hacia abajo
                        y: w.subiendo ? parent.height - (parent.height + height) * t : -height + (parent.height + height) * t
                        gradient: Gradient {
                            GradientStop { position: 0; color: Tema.alfa(Tema.blanco, 0) }
                            GradientStop { position: 0.5; color: Tema.alfa(Tema.blanco, 0.26) }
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
                    nombre: w.brillo ? (w.dato.tipo === "teclado" ? "teclado" : "brillo") : (w.dato && (w.dato.mudo || w.valor === 0) ? "silencio" : "volumen")
                }
            }
        }
    }

    // ── Micromovimientos (excepción de 04 §5.4: tiempos propios) ──
    NumberAnimation { id: corre_luz; target: destello; property: "t"; from: 0; to: 1; duration: 900; easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
    SequentialAnimation {
        id: aura
        NumberAnimation { target: w; property: "energia"; to: 1; duration: 90 * w.ritmo; easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") }
        NumberAnimation { target: w; property: "energia"; to: 0; duration: 1200 * w.ritmo; easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
    }
}
