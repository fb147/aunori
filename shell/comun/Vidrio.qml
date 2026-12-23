// SPDX-License-Identifier: GPL-3.0-or-later
// Superficie de vidrio con luz (03 §5.1). Capas estáticas, de abajo arriba:
// sombra · relleno · tinte · velo de luz · halo · borde (o contorno de luz y refracción) · filo especular ·
// filo de luz · reflejo inferior. Lo que flota es esmerilado: poco relleno y Hyprland desenfoca detrás.
// Nada se anima en bucle; solo cambian los alfas con el puntero. El puntero se mira con un
// HoverHandler (no exclusivo: sigue encendido sobre los botones de dentro) y la pulsación con un
// PointHandler pasivo (no roba clics). La sombra y el halo solo existen mientras se ven.
import QtQuick
import QtQuick.Effects
import QtQuick.Shapes

Item {
    id: vidrio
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
        x: vidrio.detrasDe.x; y: vidrio.detrasDe.y; width: vidrio.detrasDe.width; height: vidrio.detrasDe.height
        active: vidrio.pantalla !== null && Tema.desenfoque && !Tema.contraste && Tema.alfaTraslucido < 0.88
        sourceComponent: Detras { mirar: vidrio.abierto; pantalla: vidrio.pantalla; ventana: vidrio.ventana }
    }
    readonly property bool _contorno: traslucido && Tema.conEfectos && !Tema.contraste
    readonly property bool encima: sobre.hovered
    readonly property bool pulsado: toque.active
    default property alias contenido: interior.data

    readonly property var ef: Tema.efectos
    property real brillo: (encima || activo) ? Math.min(0.48, ef.brillo * 1.65) : ef.brillo
    Behavior on brillo { Mov { clave: "hover" } }

    HoverHandler { id: sobre; onHoveredChanged: if (!hovered) apagandose.restart() }
    Timer { id: apagandose; interval: Tema.tiempo("halo_aparecer") }   // lo que tarda el halo en apagarse
    PointHandler { id: toque; acceptedButtons: Qt.LeftButton | Qt.RightButton }

    // 8 · sombra flotante en dos capas (estática; solo si la superficie flota): la amplia la separa del
    // fondo y la de contacto, corta y más oscura, la asienta. Las dos se recortan con la forma del vidrio:
    // debajo se veían a través y lo volvían sólido (y la de MultiEffect pintaba el relleno otra vez)
    Loader {
        active: vidrio.flotante && Tema.conEfectos
        x: -48; y: -48; width: vidrio.width + 96; height: vidrio.height + 96
        sourceComponent: Item {
            layer.enabled: true
            layer.effect: MultiEffect { maskEnabled: true; maskInverted: true; maskSource: hueco
                                        maskThresholdMin: 0.3; maskSpreadAtMin: 0.4 }
            RectangularShadow {   // la amplia (en la barra y la lateral, recogida)
                x: 48; y: 48; width: vidrio.width; height: vidrio.height
                radius: vidrio.radio; blur: vidrio.sombraCorta ? 12 : 30; offset.y: vidrio.sombraCorta ? 3 : 10
                color: Tema.alfa(Tema.sombra, vidrio.sombraCorta ? 0.30 : 0.40)
            }
            RectangularShadow {   // la de contacto
                x: 48; y: 48; width: vidrio.width; height: vidrio.height
                radius: vidrio.radio; blur: 7; offset.y: 2
                color: Tema.alfa(Tema.sombra, 0.34)
            }
            Item {
                id: hueco
                visible: false; layer.enabled: true
                width: parent.width; height: parent.height
                Rectangle { x: 48; y: 48; width: vidrio.width; height: vidrio.height; radius: vidrio.radio }
            }
        }
    }
    // 1 · relleno
    Rectangle {
        id: relleno
        anchors.fill: parent
        radius: vidrio.radio
        color: vidrio.alfa >= 0 ? Tema.alfa(vidrio.elevado ? Tema.vidrioElevado : Tema.vidrio, Tema.contraste ? 0.97 : vidrio.alfa)
             : vidrio.traslucido ? Tema.alfa(Tema.vidrioElevado, Tema.contraste ? 0.97 : Math.max(Tema.alfaTraslucido, vidrio.cuerpo))
             : vidrio.elevado ? Tema.alfa(Tema.vidrioElevado, Tema.contraste ? 0.97 : Tema.alfaElevado)
                              : Tema.alfa(Tema.vidrio, Tema.contraste ? 0.95 : Math.max(Tema.alfaVidrio, vidrio.cuerpo))
    }
    // esmerilado: un velo lechoso parejo (lo que lo hace esmerilado y no vidrio claro) y los colores del
    // tema de un lado a otro, como si dejara pasar la luz del fondo
    Rectangle {
        visible: vidrio.traslucido && !Tema.contraste
        anchors.fill: parent
        radius: vidrio.radio
        color: Tema.alfa(Tema.especular, 0.05)
    }
    Rectangle {
        visible: vidrio.traslucido && !Tema.contraste
        anchors.fill: parent
        radius: vidrio.radio
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop { position: 0; color: Tema.alfa(Tema.acento, 0.10 * Math.max(0.4, vidrio.ef.luz)) }
            GradientStop { position: 0.55; color: Tema.alfa(Tema.acento2, 0.05 * Math.max(0.4, vidrio.ef.luz)) }
            GradientStop { position: 1; color: Tema.alfa(Tema.brilloFin, 0.07 * Math.max(0.4, vidrio.ef.luz)) }
        }
    }
    // 5 · velo de luz: la luz de la escena entra por arriba, con un toque del acento (03 §5.1)
    Rectangle {
        visible: vidrio.elevado
        anchors.fill: parent
        radius: vidrio.radio
        gradient: Gradient {
            GradientStop { position: 0; color: Tema.alfa(Tema.mezcla(Tema.tinte, Tema.acento, 0.35), 0.10 * vidrio.ef.luz) }
            GradientStop { position: 0.45; color: "transparent" }
        }
    }
    // 7 · luz del puntero: se crea al entrar el puntero y se destruye cuando termina de apagarse
    // (con un temporizador: mirar la opacidad del halo haría un ciclo con «active»)
    Loader {
        id: luz
        anchors.fill: parent
        active: vidrio.conHalo && Tema.conEfectos && (sobre.hovered || apagandose.running)
        sourceComponent: Halo {
            radio: vidrio.radio
            encendido: sobre.hovered
            pulsado: toque.active
            puntero: sobre.point.position
        }
    }
    // 2 · borde de 1 px (en el esmerilado, solo marcado o activo: lo reemplaza el contorno de luz)
    Rectangle {
        visible: !vidrio._contorno || vidrio.activo
        anchors.fill: parent
        radius: vidrio.radio
        color: "transparent"
        border.width: 1
        border.color: vidrio.activo ? Tema.alfa(Tema.acento, 0.55) : Tema.alfa(Tema.contraste ? Tema.textoFuerte : Tema.bordeVidrio, Tema.contraste ? 0.5 : vidrio.ef.bordeVidrio)
        Behavior on border.color { ColorAnimation { duration: Tema.tiempo("hover"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") } }
    }
    // 2b · esmerilado: el contorno atrapa la luz todo alrededor (fuerte arriba, tenue a los lados y de
    // nuevo abajo) y, por dentro, una banda suave imita la refracción en el borde del vidrio
    Shape {
        id: contorno
        visible: vidrio._contorno
        anchors.fill: parent
        preferredRendererType: Shape.CurveRenderer
        readonly property real k: Math.max(0.5, vidrio.ef.luz) * (vidrio.encima ? 1.25 : 1)
        ShapePath {   // la refracción: 4 px hacia dentro
            strokeWidth: 4; fillColor: "transparent"
            strokeGradient: LinearGradient {
                x1: 0; y1: 0; x2: vidrio.width * 0.2; y2: vidrio.height
                GradientStop { position: 0; color: Tema.alfa(Tema.especular, 0.10 * contorno.k) }
                GradientStop { position: 0.4; color: Tema.alfa(Tema.especular, 0.025 * contorno.k) }
                GradientStop { position: 1; color: Tema.alfa(Tema.especular, 0.06 * contorno.k) }
            }
            PathRectangle { x: 3; y: 3; width: Math.max(0, vidrio.width - 6); height: Math.max(0, vidrio.height - 6)
                            radius: Math.max(0, vidrio.radio - 3) }
        }
        ShapePath {   // el contorno de luz, 1 px
            strokeWidth: 1; fillColor: "transparent"
            strokeGradient: LinearGradient {
                x1: 0; y1: 0; x2: vidrio.width * 0.2; y2: vidrio.height
                GradientStop { position: 0; color: Tema.alfa(Tema.especular, 0.46 * contorno.k) }
                GradientStop { position: 0.3; color: Tema.alfa(Tema.especular, 0.14 * contorno.k) }
                GradientStop { position: 0.7; color: Tema.alfa(Tema.especular, 0.08 * contorno.k) }
                GradientStop { position: 1; color: Tema.alfa(Tema.especular, 0.26 * contorno.k) }
            }
            PathRectangle { x: 0.5; y: 0.5; width: Math.max(0, vidrio.width - 1); height: Math.max(0, vidrio.height - 1)
                            radius: Math.max(0, vidrio.radio - 0.5) }
        }
    }
    // 3 · filo especular superior, recortado radio × 0.55 a cada lado
    Rectangle {
        x: vidrio.radio; y: 0   // solo sobre el tramo recto: en una cápsula no asoma por encima de la curva
        width: Math.max(0, parent.width - 2 * x); height: 1
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop { position: 0; color: "transparent" }
            GradientStop { position: 0.5; color: Tema.alfa(Tema.especular, vidrio.brillo) }
            GradientStop { position: 1; color: "transparent" }
        }
    }
    // 6 · filo de luz (solo elevado): como el borde de las cintas del fondo, acento2 → brillo_fin →
    // acento en 1 px, y su luz que se derrama dos píxeles hacia dentro; multiplicado por luz
    Repeater {
        model: vidrio.elevado && Tema.conEfectos ? 3 : 0
        Rectangle {
            required property int index
            readonly property real k: [1, 0.32, 0.12][index]
            x: vidrio.radio + index * 2; y: index   // solo sobre el tramo recto: en una cápsula no asoma por la curva
            width: Math.max(0, vidrio.width - 2 * x); height: 1
            opacity: vidrio.ef.luz * k
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop { position: 0.04; color: Tema.alfa(Tema.acento2, 0) }
                GradientStop { position: 0.28; color: Tema.alfa(Tema.acento2, 0.50) }
                GradientStop { position: 0.50; color: Tema.alfa(Tema.brilloFin, 0.80) }
                GradientStop { position: 0.72; color: Tema.alfa(Tema.acento, 0.50) }
                GradientStop { position: 0.96; color: Tema.alfa(Tema.acento, 0) }
            }
        }
    }
    // 4 · reflejo inferior (solo elevado)
    Rectangle {
        visible: vidrio.elevado
        x: vidrio.radio; y: parent.height - 1
        width: Math.max(0, parent.width - 2 * x); height: 1
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop { position: 0; color: "transparent" }
            GradientStop { position: 0.5; color: Tema.alfa(Tema.acento2, vidrio.brillo * 0.45) }
            GradientStop { position: 1; color: "transparent" }
        }
    }
    Item { id: interior; anchors.fill: parent }
}
