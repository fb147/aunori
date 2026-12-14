// SPDX-License-Identifier: GPL-3.0-or-later
// Un mosaico del Centro de control (05 §4): el círculo del ícono enciende o apaga; el resto abre su
// detalle (si lo tiene). Encendido: relleno en degradado acento → acento2. «espera»: pedido y aún sin
// confirmar (el ícono cambia al confirmarse el sistema, no antes). Sin soporte: «No disponible».
import QtQuick
import qs.comun

Item {
    id: m
    property string icono
    property string titulo
    property string estado                    // línea de abajo: «Casa», «Apagado», «2 conectados»…
    property bool encendido: false
    property bool espera: false
    property bool disponible: true
    property string motivo: Idioma.t("No disponible")
    property bool conDetalle: false
    signal alternar()
    signal detalle()
    // con el teclado: Espacio enciende o apaga; Intro hace lo del clic (abre su detalle)
    activeFocusOnTab: m.disponible
    Keys.onSpacePressed: if (m.disponible) m.alternar()
    Keys.onReturnPressed: if (m.disponible) (m.conDetalle ? m.detalle() : m.alternar())
    AnilloFoco { radio: 22; mostrar: m.activeFocus; z: 10 }
    implicitHeight: 64

    Rectangle {
        anchors.fill: parent; radius: 22
        color: Tema.alfa(Tema.tinte, fondo.containsMouse && m.disponible ? 0.14 : 0.08)
        border.width: 1; border.color: Tema.bordeSutil
        Behavior on color { ColorAnimation { duration: Tema.tiempo("hover") } }
    }
    MouseArea {
        id: fondo
        anchors.fill: parent; hoverEnabled: true
        cursorShape: m.disponible ? Qt.PointingHandCursor : Qt.ArrowCursor
        onClicked: if (m.disponible) (m.conDetalle ? m.detalle() : m.alternar())
    }
    Row {
        x: 10; anchors.verticalCenter: parent.verticalCenter
        spacing: 10
        Item {
            width: 42; height: 42
            Rectangle {
                anchors.fill: parent; radius: 21
                opacity: m.encendido ? 1 : 0
                Behavior on opacity { NumberAnimation { duration: Tema.tiempo("hover") } }
                gradient: Gradient {
                    orientation: Gradient.Horizontal
                    GradientStop { position: 0; color: Tema.acento }
                    GradientStop { position: 1; color: Tema.acento2 }
                }
            }
            Rectangle {
                anchors.fill: parent; radius: 21
                visible: !m.encendido
                color: Tema.alfa(Tema.tinte, circulo.containsMouse && m.disponible ? 0.2 : 0.1)
            }
            Rectangle {   // pedido sin confirmar: un anillo que respira
                anchors.fill: parent; radius: 21; color: "transparent"
                border.width: 2; border.color: Tema.acento
                visible: m.espera
                SequentialAnimation on opacity { running: m.espera; loops: Animation.Infinite
                    NumberAnimation { to: 0.2; duration: Tema.tiempo("parpadeo") } NumberAnimation { to: 1; duration: Tema.tiempo("parpadeo") } }
            }
            Icono { anchors.centerIn: parent; nombre: m.icono; lado: 20; opacity: m.disponible ? 1 : 0.4
                    color: m.encendido ? Tema.sobreAcento : "transparent" }
            MouseArea { id: circulo; anchors.fill: parent; hoverEnabled: true; enabled: m.disponible
                        cursorShape: Qt.PointingHandCursor; onClicked: m.alternar() }
        }
        Column {
            anchors.verticalCenter: parent.verticalCenter
            width: m.width - 42 - 30 - (m.conDetalle ? 14 : 0)
            Texto { width: parent.width; text: m.titulo; estilo: "control"; font.weight: 600; color: Tema.textoFuerte; elide: Text.ElideRight
                     fontSizeMode: Text.HorizontalFit; minimumPointSize: font.pointSize * 0.8 }   // en otros idiomas, achicar antes que cortar
            Texto { width: parent.width; text: m.disponible ? m.estado : m.motivo; estilo: "meta"; color: Tema.textoSecundario; elide: Text.ElideRight
                     fontSizeMode: Text.HorizontalFit; minimumPointSize: font.pointSize * 0.8 }
        }
    }
    Icono { visible: m.conDetalle && m.disponible; nombre: "adelante"; lado: 12; opacity: 0.6
            anchors { right: parent.right; rightMargin: 10; verticalCenter: parent.verticalCenter } }
}
