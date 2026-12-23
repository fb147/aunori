// SPDX-License-Identifier: GPL-3.0-or-later
// El vidrio del Modo lite (03 §5.5): el mismo dibujo en una sola pasada. Esmerila con el fondo de su pantalla ya chico y
// borroso (Lite.borrosos), así que nada se desenfoca al dibujar; la sombra, el tinte, el velo y el contorno salen de la
// misma cuenta en lugar de siete rectángulos encimados. No mira el puntero: pasar por encima no lo vuelve a dibujar.
import QtQuick
import Quickshell

Item {
    id: l
    property var vidrio
    readonly property var ventana: l.QsWindow.window
    readonly property int aire: vidrio.flotante ? (vidrio.sombraCorta ? 14 : 24) : 0
    readonly property real k: Math.max(0.4, Tema.efVidrio.luz)
    readonly property bool contorno: vidrio.traslucido && !vidrio.activo
    // sin el fondo borroso todavía (los primeros segundos), con cuerpo
    readonly property real alfa: borroso.status === Image.Ready ? vidrio.alfaRelleno : Math.max(0.96, vidrio.alfaRelleno)
    function _v(c, a) { return Qt.vector4d(c.r, c.g, c.b, a) }

    Image { id: borroso; visible: false; source: l.ventana && l.ventana.screen ? Lite.borrosos[l.ventana.screen.name] || "" : "" }
    ShaderEffect {
        id: s
        x: -l.aire; y: -l.aire; width: l.width + 2 * l.aire; height: l.height + 2 * l.aire
        property var fondo: borroso
        property real radio: Math.min(l.vidrio.radio, l.width / 2, l.height / 2)
        property real densidad: Screen.devicePixelRatio
        property real arriba: GraphicsInfo.api === GraphicsInfo.Vulkan ? -1 : 1
        property size caja: Qt.size(width, height)
        property size tam: Qt.size(l.width, l.height)
        property vector4d zona: Lite.zona(l.ventana)
        property color relleno: Tema.alfa(l.vidrio.elevado ? Tema.vidrioElevado : Tema.vidrio, l.alfa)
        property color velo: Tema.alfa(Tema.especular, l.vidrio.traslucido ? 0.05 : 0)
        property color tinteA: Tema.alfa(Tema.acento, l.vidrio.traslucido ? 0.10 * l.k : 0)
        property color tinteB: Tema.alfa(Tema.acento2, l.vidrio.traslucido ? 0.05 * l.k : 0)
        property color tinteC: Tema.alfa(Tema.brilloFin, l.vidrio.traslucido ? 0.07 * l.k : 0)
        property color luz: Tema.alfa(Tema.mezcla(Tema.tinte, Tema.acento, 0.35), l.vidrio.elevado ? 0.10 * l.k : 0)
        property color borde: l.vidrio.activo ? Tema.acento : l.contorno ? Tema.especular : Tema.bordeVidrio
        property vector4d fuerza: l.vidrio.activo ? Qt.vector4d(0.55, 0.55, 0.55, 0.55)
                                : l.contorno ? Qt.vector4d(0.46, 0.14, 0.08, 0.26) : Qt.vector4d(0.16, 0.16, 0.16, 0.16)
        property real refraccion: l.contorno ? 0.22 : 0
        property color filo: Tema.alfa(Tema.brilloFin, l.vidrio.elevado ? 0.6 * l.k : 0)
        property vector4d sombra: l._v(Tema.sombra, l.vidrio.sombraCorta ? 0.30 : 0.40)
        property real alcance: Math.max(1, l.aire)
        property real caida: l.vidrio.sombraCorta ? 3 : 8
        vertexShader: Qt.resolvedUrl("shaders/vidrio.vert.qsb")
        fragmentShader: Qt.resolvedUrl("shaders/vidrio.frag.qsb")
    }
    // sin shaders (un controlador que falla), al menos su relleno
    Rectangle { anchors.fill: parent; visible: s.status === ShaderEffect.Error; radius: l.vidrio.radio
                color: Tema.alfa(l.vidrio.elevado ? Tema.vidrioElevado : Tema.vidrio, 0.97) }
}
