// SPDX-License-Identifier: GPL-3.0-or-later
// Un mosaico del Centro de control (05 §4): el círculo del ícono enciende o apaga; el resto abre su
// detalle (si lo tiene). Encendido: disco en degradado acento → acento2 que irradia una luz quieta y
// un reflejo del acento sobre la tarjeta. «espera»: pedido y aún sin
// confirmar (el ícono cambia al confirmarse el sistema, no antes). Sin soporte: «No disponible».
import QtQuick
import QtQuick.Shapes
import qs.comun

Item {
    id: m
    property string icono
    property string titulo
    property string estado                    // línea de abajo: «Casa», «Apagado», «2 conectados»…
    property bool encendido: false
    property bool espera: false
    readonly property bool luce: encendido && disponible   // sin tarjeta o adaptador no se ve encendido
    property bool disponible: true
    property string motivo: Idioma.t("No disponible")
    property bool conDetalle: false
    signal alternar()
    signal detalle()
    // Solo suena y se anima lo que la persona pulsa. El estado llega leído un instante después de
    // abrir el panel (luz nocturna, perfil…): ese cambio aparece ya en su sitio, sin sonido ni luz.
    function tocar(px, py) {
        if (!m.disponible) return
        Avisos.sonar("toggle-click")
        luzToque.lanzar(px, py)
        toqueDisco.latir()   // el disco late una vez, medido
        m.alternar()
    }
    function abrir(px, py) {
        if (!m.disponible) return
        if (!m.conDetalle) { m.tocar(px, py); return }
        luzToque.lanzar(px, py)
        m.detalle()
    }
    // con el teclado: Espacio enciende o apaga; Intro hace lo del clic (abre su detalle)
    activeFocusOnTab: m.disponible
    Keys.onSpacePressed: { toque.tocar(); m.tocar(31, m.height / 2) }
    Keys.onReturnPressed: { toque.tocar(); m.abrir(31, m.height / 2) }
    AnilloFoco { radio: 26; mostrar: m.activeFocus; z: 10 }
    implicitHeight: 64
    Toque { id: toque; pulsado: (fondo.pressed || circulo.pressed) && m.disponible; hundir: 0.97 }   // el toque de Aunori: se hunde y sube con un rebote medido (04 §1.8)

    property bool _asentado: false
    Timer { running: !m._asentado; interval: Tema.espera("asentar"); onTriggered: m._asentado = true }

    Rectangle {
        anchors.fill: parent; radius: 26
        color: Tema.alfa(Tema.tinte, fondo.containsMouse && m.disponible ? 0.12 : 0.065)
        border.width: 1; border.color: Tema.alfa(Tema.bordeVidrio, fondo.containsMouse && m.disponible ? 0.22 : 0.10)
        Behavior on color { MovColor { clave: "hover" } }
        Behavior on border.color { MovColor { clave: "hover" } }
    }
    Rectangle {   // encendido: el color del tema entra por el lado del disco y se desvanece, como un reflejo
        anchors.fill: parent; radius: 26
        opacity: m.luce ? 1 : 0
        visible: opacity > 0.01
        Behavior on opacity { enabled: m._asentado; Mov { clave: "interruptor"; curvaNombre: "entra" } }
        gradient: Gradient { orientation: Gradient.Horizontal
            GradientStop { position: 0; color: Tema.alfa(Tema.acento, 0.22 * Math.max(0.6, Tema.luz)) }
            GradientStop { position: 0.55; color: Tema.alfa(Tema.acento2, 0.08 * Math.max(0.6, Tema.luz)) }
            GradientStop { position: 1; color: Tema.alfa(Tema.acento2, 0.02) } }
        border.width: 1; border.color: Tema.alfa(Tema.acento, 0.30)
    }
    Onda { id: luzToque; radio: 26; color: Tema.brilloFin; fuerza: 0.20 }
    MouseArea {
        id: fondo
        anchors.fill: parent; hoverEnabled: true
        cursorShape: m.disponible ? Qt.PointingHandCursor : Qt.ArrowCursor
        onClicked: ev => m.abrir(ev.x, ev.y)
    }
    Row {
        x: 10; anchors.verticalCenter: parent.verticalCenter
        spacing: 10
        Item {
            id: disco
            width: 42; height: 42
            Toque { id: toqueDisco }
            Shape {   // encendido: el disco irradia una luz quieta (no un pulso)
                visible: Tema.conEfectos && opacity > 0.01
                x: -14; y: -14; width: 70; height: 70
                opacity: m.luce ? 0.55 * Tema.luz : 0
                Behavior on opacity { enabled: m._asentado; Mov { clave: "interruptor"; curvaNombre: "entra" } }
                preferredRendererType: Shape.CurveRenderer
                ShapePath {
                    strokeWidth: -1; strokeColor: "transparent"
                    fillGradient: RadialGradient {
                        centerX: 35; centerY: 35; focalX: 35; focalY: 35; centerRadius: 35; focalRadius: 0
                        GradientStop { position: 0.45; color: Tema.alfa(Tema.acento, 0.55) }
                        GradientStop { position: 1; color: Tema.alfa(Tema.acento, 0) }
                    }
                    PathRectangle { x: 0; y: 0; width: 70; height: 70; radius: 35 }
                }
            }
            Rectangle {
                anchors.fill: parent; radius: 21
                opacity: m.luce ? 1 : 0
                Behavior on opacity { enabled: m._asentado; Mov { clave: "interruptor"; curvaNombre: "entra" } }
                gradient: Gradient {
                    orientation: Gradient.Horizontal
                    GradientStop { position: 0; color: Tema.acento }
                    GradientStop { position: 1; color: Tema.acento2 }
                }
            }
            Rectangle {
                anchors.fill: parent; radius: 21
                visible: !m.luce
                color: Tema.alfa(Tema.tinte, circulo.containsMouse && m.disponible ? 0.18 : 0.09)
                Behavior on color { MovColor { clave: "hover" } }
            }
            Rectangle {   // pedido sin confirmar: un anillo que respira
                anchors.fill: parent; radius: 21; color: "transparent"
                border.width: 2; border.color: Tema.acento
                visible: m.espera
                SequentialAnimation on opacity { running: m.espera && !Tema.reducido; loops: Animation.Infinite
                    NumberAnimation { to: 0.2; duration: Tema.tiempo("parpadeo") } NumberAnimation { to: 1; duration: Tema.tiempo("parpadeo") } }
            }
            Icono { anchors.centerIn: parent; nombre: m.icono; lado: 20; opacity: m.disponible ? 1 : 0.4
                    color: m.luce ? Tema.sobreAcento : "transparent" }
            MouseArea { id: circulo; anchors.fill: parent; hoverEnabled: true; enabled: m.disponible
                        cursorShape: Qt.PointingHandCursor; onClicked: m.tocar(31, m.height / 2) }
        }
        Column {
            anchors.verticalCenter: parent.verticalCenter
            width: m.width - 42 - 30 - (m.conDetalle ? 14 : 0)
            Texto { width: parent.width; text: m.titulo; estilo: "control"; font.weight: 600; color: Tema.textoFuerte; elide: Text.ElideRight
                     fontSizeMode: Text.HorizontalFit; minimumPointSize: font.pointSize * 0.8 }   // en otros idiomas, achicar antes que cortar
            Texto { width: parent.width; text: m.disponible ? m.estado : m.motivo; estilo: "meta"; color: Tema.textoSecundario; elide: Text.ElideRight
                     fontSizeMode: Text.HorizontalFit; minimumPointSize: font.pointSize * 0.8 }
        }
    }
    Icono { visible: m.conDetalle && m.disponible; nombre: "adelante"; lado: 12; opacity: 0.6
            anchors { right: parent.right; rightMargin: 10; verticalCenter: parent.verticalCenter } }
}
