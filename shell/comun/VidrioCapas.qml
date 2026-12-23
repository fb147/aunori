// SPDX-License-Identifier: GPL-3.0-or-later
// Las capas del vidrio (03 §5.1), de abajo arriba: sombra · relleno · tinte · velo de luz · halo · borde (o contorno de
// luz y refracción) · filo especular · filo de luz · reflejo inferior. Lo que flota es esmerilado: poco relleno, y
// Hyprland desenfoca detrás. Nada se anima en bucle; solo cambian los alfas con el puntero. La sombra y el halo solo
// existen mientras se ven. En Modo lite no se usan: ahí el vidrio es VidrioLite.
import QtQuick
import QtQuick.Effects
import QtQuick.Shapes

Item {
    id: c
    property var vidrio
    readonly property bool _contorno: vidrio.traslucido && Tema.conEfectos && !Tema.contraste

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
        color: Tema.alfa(vidrio.elevado ? Tema.vidrioElevado : Tema.vidrio, vidrio.alfaRelleno)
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
        active: vidrio.conHalo && Tema.conEfectos && (c.vidrio.encima || c.vidrio.apagandose)
        sourceComponent: Halo {
            radio: vidrio.radio
            encendido: c.vidrio.encima
            pulsado: c.vidrio.pulsado
            puntero: c.vidrio.puntero
        }
    }
    // 2 · borde de 1 px (en el esmerilado, solo marcado o activo: lo reemplaza el contorno de luz)
    Rectangle {
        visible: !c._contorno || vidrio.activo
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
        visible: c._contorno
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
}
