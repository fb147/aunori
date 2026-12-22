// SPDX-License-Identifier: GPL-3.0-or-later
// Banco de fotos de los paneles y las páginas de Ajustes: dibuja uno, sin ventana a la vista, y lo guarda.
//   AUNORI_PIEZA   ruta de la pieza dentro de shell/ (superficies/paneles/DetalleSonido.qml)
//   AUNORI_PROPS   sus propiedades, en JSON · AUNORI_ANCHO  de fábrica 340 · AUNORI_ESPERA  ms antes de la foto
//   AUNORI_FOTO    dónde se guarda · AUNORI_BT  aparatos Bluetooth a vincular o conectar al empezar, por su nombre
import QtQuick
import Quickshell
import qs.comun
import qs.controles
import qs.superficies.paneles
import qs.superficies.ajustes
import qs.superficies.apagado

ShellRoot {
    FloatingWindow {
        id: w
        readonly property int ancho: Number(Quickshell.env("AUNORI_ANCHO") || 340)
        implicitWidth: ancho + 60; implicitHeight: 1600
        color: "transparent"
        Rectangle {
            id: lienzo
            width: w.ancho + 60; height: Math.max(80, carga.height + 60)
            gradient: Gradient { GradientStop { position: 0; color: Tema.mezcla(Tema.fondo, Tema.acento, 0.18) } GradientStop { position: 1; color: Tema.fondo } }
            Rectangle { anchors { fill: parent; margins: 10 } radius: 26; color: Tema.vidrioElevado; border.width: 1; border.color: Tema.alfa(Tema.bordeVidrio, 0.2) }
            Loader { id: carga; x: 30; y: 30; width: w.ancho }
        }
        Component.onCompleted: {
            const props = JSON.parse(Quickshell.env("AUNORI_PROPS") || "{}")
            carga.setSource(Quickshell.shellDir + "/" + Quickshell.env("AUNORI_PIEZA"), Object.assign({ width: ancho }, props))
        }
        Timer {
            interval: Number(Quickshell.env("AUNORI_ESPERA") || 1500); running: true
            onTriggered: lienzo.grabToImage(r => { console.log("PANEL " + lienzo.width + "×" + Math.round(lienzo.height)); r.saveToFile(Quickshell.env("AUNORI_FOTO")); Qt.quit() }, Qt.size(lienzo.width * 2, lienzo.height * 2))
        }
        Timer {
            property bool agente: running && Vinculos.encendido     // que su agente despierte ya
            interval: 1500; running: !!Quickshell.env("AUNORI_BT")
            onTriggered: Quickshell.env("AUNORI_BT").split(",").forEach(n => { const x = Vinculos.aparatos.find(a => a.name === n)
                                                                              if (x) { if (x.paired) Vinculos.conectar(x); else Vinculos.vincular(x) } else console.log("PANEL no está: " + n) })
        }
        Timer { interval: 20000; running: true; onTriggered: Qt.quit() }
    }
}
