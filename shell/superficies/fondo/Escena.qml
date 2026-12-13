// SPDX-License-Identifier: GPL-3.0-or-later
// La escena del fondo (05 §18): luz, color y forma pintados en un shader. No sigue
// al puntero; respira despacio mientras se ve. Sin reloj: la hora la da la isla.
import QtQuick
import qs.comun

Item {
    id: e
    property real sol: Tema.sol
    property string clima: Tema.clima
    property int semilla: 1
    property bool vivo: true
    // se pinta a media resolución y se amplía con suavizado: es luz difusa y no se nota, y el shader
    // corre sobre la cuarta parte de los píxeles (en vivo, 30 veces por segundo)
    property real resolucion: 0.5
    layer.enabled: resolucion < 1
    layer.smooth: true
    layer.textureSize: Qt.size(Math.ceil(width * resolucion), Math.ceil(height * resolucion))
    LuzViva { id: luz; anchors.fill: parent; sol: e.sol; clima: e.clima; semillaDia: e.semilla; vivo: e.vivo
              visible: status !== ShaderEffect.Error }
    // sin shaders (una máquina virtual sin aceleración, un controlador que falla): el cielo del
    // paisaje en un degradado quieto, para que nunca quede un fondo liso
    Rectangle {
        anchors.fill: parent
        visible: luz.status === ShaderEffect.Error
        gradient: Gradient {
            GradientStop { position: 0; color: Tema.mezcla(Tema.fondo, Tema.encabezado, 0.7) }
            GradientStop { position: 0.6; color: Tema.mezcla(Tema.fondo, Tema.acento2, 0.25) }
            GradientStop { position: 1; color: Tema.fondo }
        }
    }
}
