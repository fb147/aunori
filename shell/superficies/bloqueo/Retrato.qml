// SPDX-License-Identifier: GPL-3.0-or-later
// Quien usa el equipo: su foto (~/.face) o su inicial en un círculo del paisaje, con un halo suave detrás.
import QtQuick
import QtQuick.Effects
import QtQuick.Shapes
import qs.comun

Item {
    id: r
    implicitWidth: 76; implicitHeight: 76
    Shape {
        anchors.centerIn: parent; width: 128; height: 128
        visible: Tema.conEfectos
        preferredRendererType: Shape.CurveRenderer
        ShapePath {
            strokeWidth: -1
            fillGradient: RadialGradient {
                centerX: 64; centerY: 64; focalX: 64; focalY: 64; centerRadius: 64
                GradientStop { position: 0.5; color: Tema.alfa(Tema.acento, 0.44 * Tema.luz) }
                GradientStop { position: 1; color: Tema.alfa(Tema.acento2, 0) }
            }
            PathRectangle { width: 128; height: 128 }
        }
    }
    Relleno { anchors.fill: parent; desde: Tema.acento; hasta: Tema.acento2; borde: Tema.alfa(Tema.blanco, 0.30); grosor: 1 }
    Texto { anchors.centerIn: parent; visible: foto.status !== Image.Ready; text: Persona.inicial; estilo: "saludo"; font.pointSize: Tema.px("saludo") * 0.85; color: Tema.sobreAcento }
    Rectangle { id: circulo; anchors.fill: parent; radius: width / 2; visible: false; layer.enabled: true }
    Image { id: foto; anchors.fill: parent; source: Persona.foto ? "file://" + Persona.foto : ""; sourceSize: Qt.size(192, 192)
            fillMode: Image.PreserveAspectCrop; asynchronous: true; visible: false }
    MultiEffect { anchors.fill: parent; anchors.margins: 2; source: foto; visible: foto.status === Image.Ready
                  maskEnabled: true; maskSource: circulo; maskThresholdMin: 0.5; maskSpreadAtMin: 1 }
}
