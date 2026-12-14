// SPDX-License-Identifier: GPL-3.0-or-later
// Micrófono y cámara en uso: mientras una app graba, un punto de acento con su ícono
// a la izquierda de la bandeja. Clic: quién lo está usando. Sin grabación no ocupa nada.
import QtQuick
import Quickshell.Services.Pipewire
import qs.comun

Item {
    id: p
    // los flujos que graban (Stream/Input/…), sin los «monitor» (vúmetros) ni el propio shell
    function grabando(clase) {
        return Pipewire.nodes.values.filter(n => {
            if (!n || !n.isStream) return false
            const pr = n.properties || {}
            const bin = (pr["application.process.binary"] || "").toLowerCase()
            return pr["media.class"] === clase && !pr["stream.monitor"] && bin !== "qs" && bin !== "quickshell"
        })
    }
    function nombres(l) {
        const v = []
        l.forEach(n => { const pr = n.properties || {}; const a = pr["application.name"] || pr["node.description"] || pr["node.name"] || Idioma.t("Una app"); if (v.indexOf(a) < 0) v.push(a) })
        return v.join(", ")
    }
    // sin enlazar, un nodo no trae sus propiedades: se siguen solo los flujos (pocos)
    PwObjectTracker { objects: Pipewire.nodes.values.filter(n => n && n.isStream) }
    readonly property var mic: grabando("Stream/Input/Audio")
    readonly property var cam: grabando("Stream/Input/Video")
    readonly property bool activo: mic.length + cam.length > 0
    opacity: activo ? 1 : 0
    visible: opacity > 0.01
    scale: pz.pressed ? 0.94 : (pz.containsMouse ? 1.04 : (activo ? 1 : 0.85))
    width: activo ? fila.implicitWidth + 16 : 0
    height: 26
    clip: true
    Behavior on opacity { Mov { clave: "hover" } }
    Behavior on scale { Mov { clave: pz.pressed ? "pulsar" : "paneles"; curvaNombre: "entra" } }
    Behavior on width { Mov { clave: "crecer"; curvaNombre: "entra" } }

    Rectangle {
        anchors.fill: parent; radius: height / 2
        gradient: Gradient { orientation: Gradient.Horizontal
            GradientStop { position: 0; color: Tema.alfa(Tema.acento, 0.85) } GradientStop { position: 1; color: Tema.alfa(Tema.acento2, 0.85) } }
    }
    Row {
        id: fila; anchors.centerIn: parent; spacing: 4
        Rectangle {
            width: 5; height: 5; radius: 2.5; anchors.verticalCenter: parent.verticalCenter
            color: Tema.sobreAcento
            SequentialAnimation on opacity {
                // late tres veces al encenderse y se queda fijo: en una llamada larga, la barra no se redibuja sin parar
                running: p.activo && p.visible && !Tema.reducido && Tema.conEfectos
                loops: 3
                onRunningChanged: if (!running) opacity = 1
                NumberAnimation { to: 0.35; duration: Tema.tiempo("latido"); easing.type: Easing.InOutQuad }
                NumberAnimation { to: 1; duration: Tema.tiempo("latido"); easing.type: Easing.InOutQuad }
            }
        }
        Icono { visible: p.cam.length > 0; nombre: "video"; lado: 14; color: Tema.sobreAcento; anchors.verticalCenter: parent.verticalCenter }
        Icono { visible: p.mic.length > 0; nombre: "microfono"; lado: 14; color: Tema.sobreAcento; anchors.verticalCenter: parent.verticalCenter }
    }
    MouseArea {
        id: pz; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
        onClicked: Estado.pildora([p.mic.length ? Idioma.t("Micrófono: {apps}", { apps: p.nombres(p.mic) }) : "",
                                   p.cam.length ? Idioma.t("Cámara: {apps}", { apps: p.nombres(p.cam) }) : ""].filter(x => x).join(" · "))
    }
}
