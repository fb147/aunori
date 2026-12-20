// SPDX-License-Identifier: GPL-3.0-or-later
// Deslizador de volumen o brillo (03 §8.5): cápsula de 38 px, relleno en degradado (volumen
// acento → acento2; brillo acento2 → brillo_fin), luz radial en la punta (70 × 61 px; 0.35 en
// reposo, 0.70 con el puntero, 0.95 al arrastrar) y filo superior de 1 px. Arrastre en vivo
// (un envío cada 70 ms), clic en cualquier punto y rueda ±5 % del rango (con «conRueda: false» la
// rueda pasa a lo que está detrás, para no atrapar el desplazamiento de Ajustes). Rango, paso y
// texto propios con minimo/maximo/paso/formato (de fábrica 0–100 de 1 en 1, «N %»).
// Luz (como el indicador): al soltar, un destello recorre el relleno y saltan chispas
// en la punta; el ícono da un golpe al empezar a arrastrar; en los extremos la cápsula se estira
// apenas y vuelve. Todo por evento: en reposo no corre nada.
import QtQuick
import qs.comun
import QtQuick.Shapes
import Quickshell.Widgets

Item {
    id: d
    property string tipo: "volumen"       // volumen · brillo
    property real valor: 50               // entre minimo y maximo
    property real minimo: 0
    property real maximo: 100
    property real paso: 1
    property bool conRueda: true
    property var formato: null            // v => texto; sin él, «N %»
    property bool simEncima: false
    property string etiqueta: formato ? formato(visto) : Math.round(visto) + " %"
    property string icono: tipo === "brillo" ? "brillo" : "volumen"
    signal cambiado(real valor)           // como mucho uno cada 70 ms al arrastrar
    signal soltado(real valor)            // al soltar (o tras la rueda/teclas): el valor final, el que va al registro
    readonly property bool arrastrando: zona.pressed
    implicitWidth: 260; implicitHeight: 38
    activeFocusOnTab: true

    readonly property bool encima: zona.containsMouse || simEncima
    // mientras se mueve se ve lo propio; después vuelve a seguir a «valor», el estado real, sin
    // romper su enlace
    property real _local: 0
    readonly property bool _propio: zona.pressed || final.running || envio.running || retiene.running
    readonly property real visto: _propio ? _local : valor
    Timer { id: retiene; interval: 1500 }
    readonly property real _rango: Math.max(1e-6, maximo - minimo)
    readonly property real frac: Math.max(0, Math.min(1, (visto - minimo) / _rango))
    readonly property real punta: Math.max(height, frac * width)
    property bool _pendiente: false
    property real _chispaValor: -1
    property double _ultimaChispa: 0
    property double _ultimoSonido: 0
    function ajustar(v) { const p = paso > 0 ? paso : 1; return Math.max(minimo, Math.min(maximo, minimo + Math.round((v - minimo) / p) * p)) }
    function desdeX(x) { return minimo + Math.max(0, Math.min(1, x / width)) * _rango }
    readonly property real _salto: Math.max(paso, _rango / 20)
    function fijar(v) {
        Estado.deslizando()
        const antes = _local, nuevo = ajustar(v)
        _local = nuevo; retiene.restart()
        if (nuevo !== antes && (nuevo <= minimo || nuevo >= maximo) && v !== antes) estiron.restart()
        if (nuevo !== antes && Tema.conEfectos && !Tema.reducido) {
            const ahora = Date.now()
            if (_chispaValor < 0 || Math.abs(nuevo - _chispaValor) >= _rango * 0.03 || ahora - _ultimaChispa >= 110) {
                _chispaValor = nuevo; _ultimaChispa = ahora
                chispas.rafaga(punta - height / 2, height / 2, 4, "gesto", nuevo >= antes ? 1 : -1, 0)
                if (!destelloAnim.running) destelloAnim.restart()
            }
        }
        if (envio.running) _pendiente = true; else { cambiado(_local); envio.start() }
    }
    function brillar() {
        if (tipo === "volumen") {
            const ahora = Date.now()
            if (ahora - _ultimoSonido >= 140) { _ultimoSonido = ahora; Avisos.sonar("audio-volume-change") }
        }
        if (!Tema.conEfectos || Tema.reducido) return
        destelloAnim.restart()
        chispas.rafaga(punta - height / 2, height / 2, 6, "punta")
    }
    Timer { id: envio; interval: Tema.tiempo("deslizador_envio"); onTriggered: if (d._pendiente) { d._pendiente = false; d.cambiado(d._local) } }

    // estirón en los extremos: 3 % hacia el lado al que se empuja, y vuelve
    property real _estira: 0
    transform: Scale { origin.x: d.frac >= 0.5 ? 0 : d.width; xScale: 1 + d._estira * 0.03 }
    SequentialAnimation {
        id: estiron
        Mov { target: d; property: "_estira"; to: 1; clave: "pulsar"; curvaNombre: "sale" }
        Mov { target: d; property: "_estira"; to: 0; clave: "paneles"; curvaNombre: "entra" }
    }
    Rectangle {   // pista hundida: borde que se enciende con el puntero y sombra interior arriba
        anchors.fill: parent; radius: height / 2
        color: Tema.alfa(Tema.tinte, 0.08)
        border.width: 1; border.color: Tema.alfa(Tema.bordeVidrio, d.encima ? 0.22 : 0.10)
        Behavior on border.color { MovColor { clave: "hover" } }
        Rectangle {
            x: parent.radius; y: 1; width: Math.max(0, parent.width - 2 * parent.radius); height: 2
            gradient: Gradient {
                GradientStop { position: 0; color: Tema.alfa(Tema.sombra, 0.22) }
                GradientStop { position: 1; color: "transparent" }
            }
        }
    }
    // el relleno es una cápsula propia: crece con la punta redonda y recorta su luz
    ClippingRectangle {
        id: lleno
        width: d.punta; height: parent.height
        radius: height / 2
        color: "transparent"
        Behavior on width { enabled: !zona.pressed; Mov { clave: "hover" } }
        Relleno {
            width: d.width; height: d.height
            angulo: 90
            desde: d.tipo === "brillo" ? Tema.acento2 : Tema.acento
            hasta: d.tipo === "brillo" ? Tema.brilloFin : Tema.acento2
        }
        Rectangle {   // destello que recorre el relleno al arrastrar o soltar
            id: destello
            property real t: 0
            visible: destelloAnim.running
            width: 46; height: d.height
            x: -width + t * (d.punta + width)
            gradient: Gradient { orientation: Gradient.Horizontal
                GradientStop { position: 0; color: "transparent" }
                GradientStop { position: 0.5; color: Tema.alfa(Tema.blanco, 0.45) }
                GradientStop { position: 1; color: "transparent" } }
        }
        // polvo de luz viajando hacia la punta mientras se usa (igual que el indicador lateral)
        Repeater {
            model: 5
            Rectangle {
                id: motaD
                required property int index
                readonly property real semilla: (index * 0.6180339) % 1
                width: 2 + (index % 2); height: width; radius: width / 2
                y: 8 + semilla * (d.height - 16)
                color: Tema.alfa(Tema.blanco, 0.72)
                property real t: semilla
                x: Math.max(0, d.punta - 10) * t
                visible: (d.encima || d.arrastrando) && !Tema.reducido && Tema.conEfectos
                opacity: visible ? Math.sin(t * Math.PI) * 0.78 : 0
                NumberAnimation on t {
                    running: motaD.visible
                    from: 0; to: 1; loops: Animation.Infinite
                    duration: Tema.tiempo("mota") + motaD.semilla * Tema.tiempo("mota_azar")
                }
            }
        }
        Shape {   // luz radial en la punta
            visible: Tema.conEfectos
            x: parent.width - 62; y: (d.height - 61) / 2
            width: 70; height: 61
            opacity: zona.pressed ? 0.95 : (d.encima ? 0.70 : 0.35)
            Behavior on opacity { Mov { clave: "hover" } }
            preferredRendererType: Shape.CurveRenderer
            ShapePath {
                strokeWidth: -1
                fillGradient: RadialGradient {
                    centerX: 35; centerY: 30.5; focalX: 35; focalY: 30.5; centerRadius: 35; focalRadius: 0
                    GradientStop { position: 0; color: Tema.alfa(Tema.blanco, 0.85) }
                    GradientStop { position: 0.35; color: Tema.alfa(Tema.brilloFin, 0.45) }
                    GradientStop { position: 1; color: Tema.alfa(Tema.brilloFin, 0) }
                }
                PathRectangle { x: 0; y: 0; width: 70; height: 61; radius: 30 }
            }
        }
    }
    Rectangle {   // filo superior de 1 px
        x: d.height / 2; y: 1; width: d.width - d.height; height: 1
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop { position: 0; color: "transparent" }
            GradientStop { position: 0.5; color: Tema.alfa(Tema.especular, d.encima || zona.pressed ? 0.55 : 0.35) }
            GradientStop { position: 1; color: "transparent" }
        }
    }
    Icono {
        id: icono
        x: 12; anchors.verticalCenter: parent.verticalCenter
        nombre: d.icono
        lado: 18
        SequentialAnimation on scale {   // golpe al empezar a arrastrar
            id: golpe; running: false
            Mov { to: 1.18; clave: "pulsar"; curvaNombre: "sale" }
            Mov { to: 1; clave: "paneles"; curvaNombre: "entra" }
        }
        color: Tema.sobreAcento   // el relleno mide al menos la altura: siempre queda debajo del ícono (al 1 % también)
    }
    Texto {
        id: etiquetaT
        anchors.right: parent.right; anchors.rightMargin: 14; anchors.verticalCenter: parent.verticalCenter
        text: d.etiqueta
        estilo: "control"; font.weight: 600; tabular: true
        color: Tema.texto
    }
    Item {   // la parte de la etiqueta que el relleno cubre va oscura: se lee aunque la cruce a la mitad
        width: lleno.width; height: d.height
        clip: true
        Texto {
            objectName: "calco"   // el revisor de diseño revisa solo la original
            x: etiquetaT.x; y: etiquetaT.y
            text: d.etiqueta
            estilo: "control"; font.weight: 600; tabular: true
            color: Tema.sobreAcento
        }
    }
    Particulas { id: chispas; anchors.fill: parent; z: 10 }
    NumberAnimation { id: destelloAnim; target: destello; property: "t"; from: 0; to: 1
                      duration: Tema.tiempo("destello"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
    AnilloFoco { mostrar: d.activeFocus }
    MouseArea {
        id: zona
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onPressed: m => { if (!Tema.reducido) golpe.restart(); d.fijar(d.desdeX(m.x)) }
        onPositionChanged: m => { if (pressed) d.fijar(d.desdeX(m.x)) }
        onReleased: final.restart()
        onWheel: w => { if (!d.conRueda) { w.accepted = false; return } d.fijar(d.visto + (w.angleDelta.y > 0 ? d._salto : -d._salto)); final.restart() }
    }
    Timer { id: final; interval: Tema.tiempo("deslizador_envio") * 2; onTriggered: { d.soltado(d._local); retiene.restart(); d.brillar() } }
    Keys.onLeftPressed: { fijar(visto - _salto); final.restart() }
    Keys.onRightPressed: { fijar(visto + _salto); final.restart() }
}
