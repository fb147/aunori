// SPDX-License-Identifier: GPL-3.0-or-later
// Muelle (05 §8): la ventana, una por pantalla. Lo que lleva y cómo se acomoda está en CuerpoMuelle.
// La ventana y su zona de toque solo cambian de tamaño cuando cambian las apps, nunca con la lupa.
import QtQuick
import Quickshell
import Quickshell.Wayland
import qs.comun
import qs.controles

PanelWindow {
    id: v
    required property var modelData
    screen: modelData
    WlrLayershell.layer: WlrLayer.Top
    WlrLayershell.namespace: "aunori-muelle"
    contentItem.opacity: Llegada.vela   // «¿Qué haremos hoy?» (05 §19): escondida mientras se elige
    anchors { bottom: true }
    implicitWidth: Math.min(modelData.width, cuerpo.anchoReposo + 160)       // de sobra para lo que crece la lupa (unos 45 px)
    implicitHeight: 64 + 8 + 48            // espacio arriba para la lupa y la etiqueta
    exclusiveZone: 78
    color: "transparent"
    mask: Region { item: zonaToque }
    WlrLayershell.keyboardFocus: cuerpo.foco ? WlrKeyboardFocus.Exclusive : WlrKeyboardFocus.None

    // zona de toque fija: la cápsula en reposo, holgura a los lados y arriba para los íconos crecidos
    Item {
        id: zonaToque
        anchors { bottom: parent.bottom; horizontalCenter: parent.horizontalCenter }
        width: Math.min(parent.width, cuerpo.anchoReposo + 56); height: 8 + 64 + 18
    }
    CuerpoMuelle {
        id: cuerpo
        anchors.fill: parent
        pantalla: v.modelData.name
        anchoPantalla: v.modelData.width
        mapa: Estado.pantalla(v.modelData.name)
        Marca { clave: "muelle"; objetivo: cuerpo.capsula; pantalla: v.modelData.name; ox: (v.screen.width - v.width) / 2; oy: v.screen.height - v.height }
    }
    Pista {
        clave: "muelle"; cerca: cuerpo.capsula; lado: "arriba"
        cuando: v.modelData.name === Estado.pantallaFoco
        titulo: Idioma.t("El muelle: tus apps de este entorno")
        texto: Idioma.t("Clic para abrirla (o ir a su ventana); un punto debajo es una ventana abierta. Clic derecho: quitarla o abrir otra ventana. El (+) fija una nueva.")
    }
}
