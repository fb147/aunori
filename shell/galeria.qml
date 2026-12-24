// SPDX-License-Identifier: GPL-3.0-or-later
// Galería de controles (13): cada control de 03 §8 en cada estado, con selector de paisaje,
// variante y hora. Sirve para aprobar el diseño y para las pruebas visuales.
//   qs -p shell/galeria.qml
// Captura automática: AUNORI_GALERIA="paisaje,variante,minuto,archivo.png" (1600 × 1000).
import QtQuick
import QtQuick.Layouts
import Quickshell
import qs.comun
import qs.controles
import qs.galeria
import qs.superficies.fondo

ShellRoot {
    FloatingWindow {
        id: w
        title: "Aunori · galería"
        implicitWidth: 1600
        implicitHeight: 1000
        color: Tema.fondo

        readonly property var captura: (Quickshell.env("AUNORI_GALERIA") || "").split(",")
        readonly property bool capturando: captura.length === 4

        Item {
            id: lienzo
            width: w.capturando ? 1600 : w.width
            height: w.capturando ? 1000 : w.height
            Escena { anchors.fill: parent; vivo: false }
            Panel { id: panel; x: 24; y: 24; width: 360; height: parent.height - 48 }
            Flickable {
                id: lista
                x: panel.x + panel.width + 24; y: 24
                width: parent.width - x - 24; height: parent.height - 48
                contentHeight: col.implicitHeight
                clip: true
                boundsBehavior: Flickable.StopAtBounds
                Rueda {}
                GridLayout {
                    id: col
                    width: lista.width
                    columns: lista.width > 1000 ? 2 : 1
                    columnSpacing: 20; rowSpacing: 20
                    SecBotones { Layout.fillWidth: true; Layout.alignment: Qt.AlignTop }
                    SecDatos { Layout.fillWidth: true; Layout.alignment: Qt.AlignTop; Layout.rowSpan: 2 }
                    SecEleccion { Layout.fillWidth: true; Layout.alignment: Qt.AlignTop }
                    SecVidrio { Layout.fillWidth: true; Layout.columnSpan: col.columns; }
                    SecPaleta { Layout.fillWidth: true; Layout.columnSpan: col.columns }
                }
            }
        }
        Timer {
            running: w.capturando && Tema.listo
            interval: Tema.tiempo("tema") * 2.5   // deja terminar los fundidos
            onTriggered: lienzo.grabToImage(r => { r.saveToFile(w.captura[3]); Qt.quit() })
        }
        Component.onCompleted: if (capturando) {
            Tema.paisaje = captura[0]; Tema.variante = parseInt(captura[1]); Tema.minutoFijo = parseInt(captura[2])
        }
    }
}
