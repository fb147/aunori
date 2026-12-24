// SPDX-License-Identifier: GPL-3.0-or-later
// Deslizador de volumen o brillo (03 §8.5): cápsula de 38 px, relleno en degradado (volumen
// acento → acento2; brillo acento2 → brillo_fin), luz radial en la punta (70 × 61 px; 0.35 en
// reposo, 0.70 con el puntero, 0.95 al arrastrar) y filo superior de 1 px. Arrastre en vivo
// (un envío cada 30 ms), clic en cualquier punto y rueda ±5 % del rango (con «conRueda: false» la
// rueda pasa a lo que está detrás, para no atrapar el desplazamiento de Ajustes). Rango, paso y
// texto propios con minimo/maximo/paso/formato (de fábrica 0–100 de 1 en 1, «N %»).
// Luz serena (como el indicador), nunca chispas: al cambiar, la punta se enciende y su halo se
// derrama apenas fuera de la cápsula; mientras se arrastra, ese halo respira despacio y un polvo de
// luz viaja hacia la punta; al soltar, una franja ancha y suave recorre el relleno una vez y la luz se
// asienta con un pulso medido (04 §1.8, §5.4). Todo por evento: en reposo no corre nada.
// Al abrir, el relleno aparece ya en su valor (el brillo llega leído un instante después).
// «titulo» e «imagen»: el de una app, con su nombre y su ícono. «conBoton»: el ícono silencia o enciende.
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
    property string etiqueta: formato ? formato(visto) : Idioma.pct(Math.round(visto))
    property string icono: tipo === "brillo" ? "brillo" : "volumen"
    property string imagen: ""            // el ícono de una app, en lugar del de Aunori
    property string titulo: ""            // de quién es, junto al ícono
    property bool conBoton: false         // el ícono es un botón (silenciar): avisa con «botonPulsado»
    signal botonPulsado()
    signal cambiado(real valor)           // como mucho uno cada 30 ms al arrastrar
    signal soltado(real valor, real antes)   // al soltar (o tras la rueda/teclas): el valor final, el que va al registro, y de dónde partió (para Deshacer)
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
    // al abrir, el estado aparece ya en su sitio; solo se anima lo que cambia después (04 §1.8)
    property bool _asentado: false
    Timer { running: !d._asentado; interval: Tema.espera("asentar"); onTriggered: d._asentado = true }
    readonly property real _rango: Math.max(1e-6, maximo - minimo)
    readonly property real frac: Math.max(0, Math.min(1, (visto - minimo) / _rango))
    readonly property real punta: Math.max(height, frac * width)
    property bool _pendiente: false
    property bool _empezado: false        // entre el primer cambio y «soltado»: varios toques seguidos son uno solo
    property real _antes: 0
    property double _ultimoSonido: 0
    property real luz: 0                  // 0–1: cuánto brilla la punta tras un cambio (se apaga sola)
    function ajustar(v) { const p = paso > 0 ? paso : 1; return Math.max(minimo, Math.min(maximo, minimo + Math.round((v - minimo) / p) * p)) }
    function desdeX(x) { return minimo + Math.max(0, Math.min(1, x / width)) * _rango }
    readonly property real _salto: Math.max(paso, _rango / 20)
    function fijar(v) {
        Estado.deslizando()
        if (!_empezado) { _empezado = true; _antes = valor }
        const antes = _local, nuevo = ajustar(v)
        _local = nuevo; retiene.restart()
        if (nuevo !== antes && Tema.conEfectos && !Tema.reducido) encender.restart()
        if (envio.running) _pendiente = true; else { cambiado(_local); envio.start() }
    }
    function brillar() {
        if (tipo === "volumen") {
            const ahora = Date.now()
            if (ahora - _ultimoSonido >= 140) { _ultimoSonido = ahora; Avisos.sonar("audio-volume-change") }
        }
        if (!Tema.conEfectos || Tema.reducido) return
        destelloAnim.restart()
        encender.restart()
        halo.latir()
    }
    SequentialAnimation {   // la punta se enciende enseguida y se apaga despacio
        id: encender
        NumberAnimation { target: d; property: "luz"; to: 1; duration: Tema.tiempo("hover"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") }
        NumberAnimation { target: d; property: "luz"; to: 0; duration: Tema.tiempo("onda_larga"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
    }
    Timer { id: envio; interval: Tema.tiempo("deslizador_envio"); onTriggered: if (d._pendiente) { d._pendiente = false; d.cambiado(d._local) } }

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
    // el halo de la punta: se derrama apenas fuera de la cápsula, respira al arrastrar
    Item {
        id: halo
        visible: Tema.conEfectos && opacity > 0.01
        x: d.punta - width / 2 - 6; y: (d.height - height) / 2
        width: 96; height: 72
        property real respira: 0
        opacity: Math.min(1, 0.55 * d.luz + (zona.pressed ? 0.30 + 0.25 * respira : 0))
        Behavior on opacity { enabled: !encender.running; Mov { clave: "hover" } }
        SequentialAnimation on respira {
            running: zona.pressed && !Tema.reducido; loops: Animation.Infinite
            NumberAnimation { to: 1; duration: Tema.tiempo("respirar") / 2; easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
            NumberAnimation { to: 0; duration: Tema.tiempo("respirar") / 2; easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
        }
        Toque { id: toqueHalo; pulsado: false }
        function latir() { toqueHalo.latir(3) }
        Shape {
            anchors.fill: parent
            preferredRendererType: Shape.CurveRenderer
            ShapePath {
                strokeWidth: -1; strokeColor: "transparent"
                fillGradient: RadialGradient {
                    centerX: 48; centerY: 36; focalX: 48; focalY: 36; centerRadius: 48; focalRadius: 0
                    GradientStop { position: 0; color: Tema.alfa(Tema.brilloFin, 0.55) }
                    GradientStop { position: 0.45; color: Tema.alfa(d.tipo === "brillo" ? Tema.brilloFin : Tema.acento2, 0.22) }
                    GradientStop { position: 1; color: Tema.alfa(Tema.acento2, 0) }
                }
                PathRectangle { x: 0; y: 0; width: 96; height: 72; radius: 36 }
            }
        }
    }
    // el relleno es una cápsula propia: crece con la punta redonda y recorta su luz
    ClippingRectangle {
        id: lleno
        width: d.punta; height: parent.height
        radius: height / 2
        color: "transparent"
        Behavior on width { enabled: !zona.pressed && d._asentado; Mov { clave: "hover" } }
        Relleno {
            width: d.width; height: d.height
            angulo: 90
            desde: d.tipo === "brillo" ? Tema.acento2 : Tema.acento
            hasta: d.tipo === "brillo" ? Tema.brilloFin : Tema.acento2
        }
        Rectangle {   // al soltar, una franja ancha y suave recorre el relleno una vez
            id: destello
            property real t: 0
            visible: destelloAnim.running
            width: 120; height: d.height
            x: -width + t * (d.punta + width)
            gradient: Gradient { orientation: Gradient.Horizontal
                GradientStop { position: 0; color: "transparent" }
                GradientStop { position: 0.5; color: Tema.alfa(Tema.blanco, 0.26) }
                GradientStop { position: 1; color: "transparent" } }
        }
        // polvo de luz viajando despacio hacia la punta mientras se arrastra
        Repeater {
            model: 4
            Rectangle {
                id: motaD
                required property int index
                readonly property real semilla: (index * 0.6180339) % 1
                width: 2 + (index % 2); height: width; radius: width / 2
                y: 8 + semilla * (d.height - 16)
                color: Tema.alfa(Tema.blanco, 0.55)
                property real t: semilla
                x: Math.max(0, d.punta - 10) * t
                visible: d.arrastrando && !Tema.reducido && Tema.conEfectos
                opacity: visible ? Math.sin(t * Math.PI) * 0.7 : 0
                NumberAnimation on t {
                    running: motaD.visible
                    from: 0; to: 1; loops: Animation.Infinite
                    duration: (Tema.tiempo("mota") + motaD.semilla * Tema.tiempo("mota_azar")) * 1.5
                }
            }
        }
        Shape {   // luz radial en la punta
            visible: Tema.conEfectos
            x: parent.width - 62; y: (d.height - 61) / 2
            width: 70; height: 61
            opacity: Math.min(1, (zona.pressed ? 0.90 : (d.encima ? 0.62 : 0.35)) + 0.35 * d.luz)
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
        visible: d.imagen === ""
        nombre: d.icono
        lado: 18
        color: Tema.sobreAcento   // el relleno mide al menos la altura: siempre queda debajo del ícono (al 1 % también)
    }
    IconoImagen { visible: d.imagen !== ""; x: 9; anchors.verticalCenter: parent.verticalCenter; implicitSize: 22; source: d.imagen }
    Texto {
        id: tituloT
        visible: d.titulo !== ""
        x: 42; anchors.verticalCenter: parent.verticalCenter; width: d.width - x - etiquetaT.width - 24; elide: Text.ElideRight
        text: d.titulo; estilo: "control"; color: Tema.texto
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
        Texto {
            objectName: "calco"
            visible: tituloT.visible; x: tituloT.x; y: tituloT.y; width: tituloT.width; elide: Text.ElideRight
            text: d.titulo; estilo: "control"; color: Tema.sobreAcento
        }
    }
    NumberAnimation { id: destelloAnim; target: destello; property: "t"; from: 0; to: 1
                      duration: Tema.tiempo("barrido"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
    AnilloFoco { mostrar: d.activeFocus }
    MouseArea {
        id: zona
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        property bool enBoton: false
        onPressed: m => { enBoton = d.conBoton && m.x < d.height; if (!enBoton) { final.stop(); d.fijar(d.desdeX(m.x)) } }
        onCanceled: if (d._empezado) final.restart()
        onPositionChanged: m => { if (pressed && !enBoton) d.fijar(d.desdeX(m.x)) }
        onReleased: m => { if (!enBoton) final.restart(); else if (m.x < d.height) d.botonPulsado() }
        onWheel: w => { if (!d.conRueda) { w.accepted = false; return } const n = muescas.contar(w.angleDelta.y); if (n) { d.fijar(d.visto + n * d._salto); final.restart() } }
        Muescas { id: muescas }
    }
    Timer { id: final; interval: Tema.tiempo("deslizador_envio") * 6; onTriggered: { d._empezado = false; d.soltado(d._local, d._antes); retiene.restart(); d.brillar() } }
    Keys.onLeftPressed: { fijar(visto - _salto); final.restart() }
    Keys.onSpacePressed: ev => { if (conBoton) botonPulsado(); else ev.accepted = false }
    Keys.onReturnPressed: ev => { if (conBoton) botonPulsado(); else ev.accepted = false }
    Keys.onRightPressed: { fijar(visto + _salto); final.restart() }
}
