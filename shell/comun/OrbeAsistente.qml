// SPDX-License-Identifier: GPL-3.0-or-later
// El orbe del asistente (05 §20): escuchando crece y late con la voz; transcribiendo y pensando, su
// degradado gira despacio; confirmando se queda quieto en «aviso»; hablando echa ondas hacia fuera. Con
// movimiento reducido (o lite, o un juego encima) no late, no gira ni echa ondas: solo cambia de color.
import QtQuick

Item {
    id: o
    property real lado: 18
    property string estado: Asistente.estado      // otro, para dibujarlo en pruebas
    property real nivel: Asistente.nivel
    readonly property bool quieto: Tema.reducido
    property bool oyendo: Asistente.oyendo        // el micrófono aún no entrega: el orbe espera, apagado
    readonly property bool oye: estado === "escuchando" || estado === "aprendiendo"
    readonly property bool gira: !quieto && (estado === "transcribiendo" || estado === "pensando")
    implicitWidth: lado; implicitHeight: lado
    opacity: estado === "escuchando" && !oyendo ? 0.45 : 1
    Behavior on opacity { enabled: !o.quieto; NumberAnimation { duration: Tema.tiempo("crecer") } }

    Rectangle {   // el resplandor: la voz se ve llenar el orbe
        anchors.centerIn: parent
        visible: o.oye || o.estado === "hablando"
        width: o.lado * (1.0 + 0.95 * o.nivel); height: width; radius: width / 2
        color: Tema.alfa(o.estado === "hablando" ? Tema.acento2 : Tema.acento, 0.28 * o.nivel)
        Behavior on width { enabled: !o.quieto; NumberAnimation { duration: Tema.tiempo("voz") } }
    }
    // el halo: crece con el nivel de la voz mientras escucha
    Rectangle {
        anchors.centerIn: parent
        width: o.lado * (1.0 + 0.7 * (o.oye ? o.nivel : 0)); height: width; radius: width / 2
        color: "transparent"
        border.width: 1.5
        border.color: Tema.alfa(Tema.acento2, o.oye ? 0.25 + 0.6 * o.nivel : 0)
        Behavior on width { enabled: !o.quieto; NumberAnimation { duration: Tema.tiempo("voz") } }
    }
    Rectangle {   // hablando: ondas que salen
        id: ola
        readonly property bool va: o.estado === "hablando" && !o.quieto && o.visible
        property real paso: 0
        visible: va
        anchors.centerIn: parent
        width: o.lado * (0.78 + 0.9 * paso); height: width; radius: width / 2
        color: "transparent"; border.width: 1.5; border.color: Tema.alfa(Tema.acento2, 0.75 * (1 - paso))
        NumberAnimation on paso { running: ola.va; from: 0; to: 1; duration: Tema.tiempo("onda"); loops: Animation.Infinite }
    }
    Rectangle {
        id: bola
        anchors.centerIn: parent
        width: o.lado * 0.78; height: width; radius: width / 2
        rotation: 0
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop { position: 0; color: o.estado === "confirmando" ? Tema.aviso : o.estado === "hablando" ? Tema.acento2 : Tema.acento }
            GradientStop { position: 1; color: o.estado === "confirmando" ? Tema.aviso : Tema.acento2 }
        }
        scale: o.oye && !o.quieto ? 0.86 + 0.28 * o.nivel : 1
        Behavior on scale { enabled: !o.quieto; NumberAnimation { duration: Tema.tiempo("voz") } }
        RotationAnimation on rotation { running: o.gira; loops: Animation.Infinite; from: 0; to: 360; duration: Tema.tiempo("anillo") * 2
                                        onRunningChanged: if (!running) bola.rotation = 0 }
        // un brillo arriba, para que el giro se note sobre un degradado de dos colores
        Rectangle { x: parent.width * 0.22; y: parent.height * 0.14; width: parent.width * 0.32; height: width; radius: width / 2
                    color: Tema.alfa(Tema.blanco, 0.45 * Math.max(0.4, Tema.luz)) }
    }
}
