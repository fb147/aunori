// SPDX-License-Identifier: GPL-3.0-or-later
// Segmentado (03 §8.4): fondo tinte 0.07, radio 12, botones de 28. El elegido lleva el
// degradado principal a 0.85 y un indicador se desliza entre opciones. El indicador es un degradado
// horizontal (va entero en la gráfica mientras cambia de ancho) con su filo de luz.
// Si no cabe en «anchoMax» (la escala de pantalla, el texto grande o una ventana angosta), las opciones
// pasan a varias filas: nunca se salen ni se cortan. Dentro de una Fila de Ajustes, anchoMax lo da la fila.
import QtQuick
import qs.comun

Item {
    id: g
    property var opciones: []
    property int actual: 0
    signal elegido(int i)
    // lo elegido se ve al instante sin romper el enlace de «actual» con el estado real
    property int _pedido: -1
    readonly property int visto: _pedido < 0 ? actual : _pedido
    onActualChanged: _pedido = -1
    Timer { id: olvido; interval: 8000; onTriggered: g._pedido = -1 }
    // al abrir, el estado aparece ya en su sitio; solo se anima lo que cambia después (04 §1.8)
    property bool _asentado: false
    Timer { running: !g._asentado; interval: Tema.espera("asentar"); onTriggered: g._asentado = true }
    function elegir(i) {
        if (i !== visto) Avisos.sonar("toggle-click")
        _pedido = i; olvido.restart(); elegido(i)
    }
    property real anchoMax: parent && parent.parent && parent.parent.anchoControl !== undefined ? parent.parent.anchoControl : 0
    readonly property real natural: { let s = 0; for (let i = 0; i < rep.count; i++) { const it = rep.itemAt(i); if (it) s += it.nat } return s }
    readonly property bool partido: anchoMax > 0 && natural + 6 > anchoMax
    // con un ancho dado mayor que el natural (Centro de control), las opciones se reparten la fila
    readonly property bool _lleno: !partido && rep.count > 0 && width > natural + 7
    readonly property real _celda: _lleno ? (width - 6) / rep.count : 0
    implicitHeight: fila.height + 6
    implicitWidth: (partido ? fila.width : natural) + 6
    activeFocusOnTab: true

    readonly property real _radExt: Tema.modoSereno ? 17 : 12
    readonly property real _radInt: Tema.modoSereno ? 14 : 10
    Rectangle { anchors.fill: parent; radius: g._radExt; color: Tema.alfa(Tema.tinte, 0.07)
                border.width: 1; border.color: Tema.alfa(Tema.bordeVidrio, 0.14) }
    Relleno {
        id: pildora
        // por el Repeater y no por fila.children: al nacer, children[i] aún puede ser el Repeater
        readonly property Item el: rep.count > g.visto && g.visto >= 0 ? rep.itemAt(g.visto) : null
        visible: el !== null
        x: 3 + (el ? el.x : 0); y: 3 + (el ? el.y : 0)
        width: el ? el.width : 0; height: 28
        radio: g._radInt
        angulo: 90
        desde: Tema.acento; hasta: Tema.acento2
        opacity: 0.85
        Behavior on x { enabled: g._asentado; Mov { clave: "interruptor"; curvaNombre: "entra" } }
        Behavior on y { enabled: g._asentado; Mov { clave: "interruptor"; curvaNombre: "entra" } }
        Behavior on width { enabled: g._asentado; Mov { clave: "interruptor"; curvaNombre: "entra" } }
        Rectangle {   // filo de luz
            x: 8; y: 0; width: Math.max(0, parent.width - 16); height: 1
            gradient: Gradient { orientation: Gradient.Horizontal
                GradientStop { position: 0; color: "transparent" }
                GradientStop { position: 0.5; color: Tema.alfa(Tema.blanco, 0.30) }
                GradientStop { position: 1; color: "transparent" } }
        }
    }
    Flow {
        id: fila
        x: 3; y: 3
        width: g.partido ? Math.max(0, g.anchoMax - 6) : (g._lleno ? g.width - 6 : g.natural)
        Repeater {
            id: rep
            model: g.opciones
            Item {
                required property var modelData
                required property int index
                readonly property real nat: t.implicitWidth + 28
                width: g._lleno ? g._celda : nat; height: 28
                Toque { pulsado: z.pressed }   // el toque de Aunori: se hunde y sube con un rebote medido (04 §1.8)
                Rectangle {   // lavado al pasar por las no elegidas
                    anchors.fill: parent; radius: g._radInt
                    color: Tema.alfa(Tema.tinte, z.containsMouse && parent.index !== g.visto ? 0.07 : 0)
                    Behavior on color { MovColor { clave: "hover" } }
                }
                Texto {
                    id: t
                    anchors.centerIn: parent
                    text: parent.modelData
                    estilo: "control"
                    font.weight: 600
                    color: parent.index === g.visto ? Tema.sobreAcento : (z.containsMouse ? Tema.textoFuerte : Tema.textoSecundario)
                    Behavior on color { MovColor { clave: "hover" } }
                }
                Onda { id: ondaS; radio: g._radInt; color: Tema.brilloFin; fuerza: 0.22 }
                MouseArea { id: z; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                            onClicked: ev => { ondaS.lanzar(ev.x, ev.y); g.elegir(parent.index) } }
            }
        }
    }
    AnilloFoco { radio: g._radExt; mostrar: g.activeFocus }
    Keys.onLeftPressed: if (visto > 0) elegir(visto - 1)
    Keys.onRightPressed: if (visto < opciones.length - 1) elegir(visto + 1)
}
