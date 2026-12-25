// SPDX-License-Identifier: GPL-3.0-or-later
// La escena del fondo (05 §18): luz, color y forma pintados en un shader. No sigue
// al puntero; respira despacio mientras se ve. Sin reloj: la hora la da la isla.
import QtQuick
import Quickshell.Services.UPower
import qs.comun

Item {
    id: e
    property real sol: Tema.sol
    property string clima: Tema.clima
    property int semilla: 1
    property bool vivo: true
    property string estiloNombre: Tema.estiloFondo
    property string imagenFondo: Tema.fondoImagen
    property color tinteEntorno: Tema.acento
    property real fuerzaTinte: 0
    property bool simple: Tema.simple
    property bool forzarAlta: false
    property bool rachas: true            // el viento del fondo (03 §6.5); sin él, siempre lleno
    readonly property bool esImagen: estiloNombre === "imagen" && imagenFondo !== ""
    // Con el cargador, resolución nativa: sin dientes de sierra en cintas y brillos. Con batería, al 75 %
    // y ampliada con suavizado: es luz difusa, casi no se nota, y el shader pinta poco más de la mitad
    // de los píxeles. La foto para el bloqueo y SDDM (forzarAlta) va siempre a resolución completa.
    property real resolucion: forzarAlta || !UPower.onBattery ? 1.0 : 0.75
    layer.enabled: resolucion < 1
    layer.smooth: true
    layer.textureSize: Qt.size(Math.max(1, Math.ceil(width * resolucion)), Math.max(1, Math.ceil(height * resolucion)))

    // Imagen propia con velo oscuro suave y atmósfera del entorno para mantener contraste
    Item {
        id: capaImg
        anchors.fill: parent
        opacity: e.esImagen ? 1 : 0
        visible: opacity > 0.01
        Behavior on opacity { Mov { clave: "tema" } }
        Image {
            id: imgFondo
            anchors.fill: parent
            source: e.imagenFondo !== "" ? "file://" + e.imagenFondo : ""
            fillMode: Image.PreserveAspectCrop
            smooth: true; mipmap: true; asynchronous: true
        }
        Rectangle {
            anchors.fill: parent
            gradient: Gradient {
                GradientStop { position: 0.0; color: Tema.alfa(Tema.fondo, 0.34) }
                GradientStop { position: 0.5; color: Tema.alfa(Tema.fondo, 0.16) }
                GradientStop { position: 1.0; color: Tema.alfa(Tema.fondo, 0.40) }
            }
        }
        Rectangle {
            anchors.fill: parent
            visible: e.fuerzaTinte > 0.01
            color: Tema.alfa(e.tinteEntorno, 0.14 * e.fuerzaTinte)
        }
    }

    LuzViva {
        id: luz
        anchors.fill: parent
        sol: e.sol; clima: e.clima; semillaDia: e.semilla; vivo: e.vivo && !e.esImagen
        estiloNombre: e.estiloNombre; tinteEntorno: e.tinteEntorno; fuerzaTinte: e.fuerzaTinte; simple: e.simple
        rachas: e.rachas && !e.forzarAlta   // la foto del bloqueo y de la entrada, siempre llena
        opacity: e.esImagen ? 0 : 1
        visible: opacity > 0.01 && status !== ShaderEffect.Error
        Behavior on opacity { Mov { clave: "tema" } }
    }
    // sin shaders (una máquina virtual sin aceleración, un controlador que falla): el cielo del
    // paisaje en un degradado quieto, para que nunca quede un fondo liso
    Rectangle {
        anchors.fill: parent
        visible: !e.esImagen && luz.status === ShaderEffect.Error
        gradient: Gradient {
            GradientStop { position: 0; color: Tema.mezcla(Tema.fondo, Tema.encabezado, 0.7) }
            GradientStop { position: 0.6; color: Tema.mezcla(Tema.fondo, Tema.acento2, 0.25) }
            GradientStop { position: 1; color: Tema.fondo }
        }
    }
}
