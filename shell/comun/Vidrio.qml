// SPDX-License-Identifier: GPL-3.0-or-later
// Superficie de vidrio con luz (03 §5.1): lo que la persona ve son sus capas (VidrioCapas.qml) o, en Modo lite, el mismo
// dibujo en una sola pasada (VidrioLite.qml, 03 §5.5). Aquí va lo que comparten: qué clase de vidrio es, cuánto tapa y el
// puntero. Este se mira con un HoverHandler (no exclusivo: sigue encendido sobre los botones de dentro) y la pulsación
// con un PointHandler pasivo (no roba clics).
import QtQuick

Item {
    id: raiz
    property real radio: Tema.radios.panel
    property bool elevado: false      // capas 4–6 y relleno más denso
    property bool flotante: false     // sombra (capa 8)
    property bool sombraCorta: false  // la barra y la lateral: su ventana deja poco sitio, la amplia se recoge
    property bool activo: false       // borde de acento
    property bool conHalo: true
    property real alfa: -1            // ≥ 0: relleno propio (paneles con mucho texto sobre ventanas)
    // esmerilado (03 §5.1), lo de todo lo que flota: poco relleno y Hyprland desenfoca lo de atrás; un velo
    // con los colores del tema lo tiñe y el contorno atrapa la luz
    property bool traslucido: elevado && flotante && alfa < 0
    // flota sobre ventanas: con «pantalla» puesta, al abrirse mira lo que tiene detrás (Detras.qml): todo
    // lo que ocupa, o solo «detrasDe» (la lateral, que crece). «soloAbierto»: al recogerse vuelve a su vidrio
    property var pantalla: null
    property bool abierto: visible
    property point ventana: Qt.point(0, 0)
    property rect detrasDe: Qt.rect(0, 0, width, height)
    property bool soloAbierto: false
    property real cuerpo: detras.item && (abierto || !soloAbierto) ? Tema.cuerpoSobre(detras.item.claro) : 0
    Behavior on cuerpo { Mov { clave: "contenido" } }
    Loader {
        id: detras
        x: raiz.detrasDe.x; y: raiz.detrasDe.y; width: raiz.detrasDe.width; height: raiz.detrasDe.height
        active: raiz.pantalla !== null && !Tema.vidrioLite && Tema.desenfoque && !Tema.contraste && Tema.alfaTraslucido < 0.88
        sourceComponent: Detras { mirar: raiz.abierto; pantalla: raiz.pantalla; ventana: raiz.ventana }
    }
    // cuánto tapa el relleno, de 0 a 1
    readonly property real alfaRelleno: alfa >= 0 ? (Tema.contraste ? 0.97 : alfa)
                                      : traslucido ? (Tema.contraste ? 0.97 : Math.max(Tema.alfaTraslucido, cuerpo))
                                      : elevado ? (Tema.contraste ? 0.97 : Tema.alfaElevado)
                                                : (Tema.contraste ? 0.95 : Math.max(Tema.alfaVidrio, cuerpo))
    readonly property bool encima: sobre.hovered
    readonly property bool pulsado: toque.active
    readonly property point puntero: sobre.point.position
    readonly property bool apagandose: apaga.running     // el halo, al irse el puntero
    default property alias contenido: interior.data

    readonly property var ef: Tema.efectos
    property real brillo: (encima || activo) ? Math.min(0.48, ef.brillo * 1.65) : ef.brillo
    Behavior on brillo { Mov { clave: "hover" } }

    HoverHandler { id: sobre; onHoveredChanged: if (!hovered) apaga.restart() }
    Timer { id: apaga; interval: Tema.tiempo("halo_aparecer") }   // lo que tarda el halo en apagarse
    PointHandler { id: toque; acceptedButtons: Qt.LeftButton | Qt.RightButton }

    Loader { anchors.fill: parent; sourceComponent: Tema.vidrioLite ? lite : capas }
    Component { id: capas; VidrioCapas { vidrio: raiz } }
    Component { id: lite; VidrioLite { vidrio: raiz } }
    Item { id: interior; anchors.fill: parent }
}
