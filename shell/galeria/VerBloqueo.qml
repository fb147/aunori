// SPDX-License-Identifier: GPL-3.0-or-later
// La pantalla de bloqueo a la vista en todas las pantallas, sin bloquear ni tomar el teclado, en el estado de
// AUNORI_BLOQUEO_VER (ClaveFalsa.poner). Se cierra cerrando el proceso.
import QtQuick
import Quickshell
import Quickshell.Wayland
import qs.superficies.bloqueo

Scope {
    ClaveFalsa { id: falsa; Component.onCompleted: poner(Quickshell.env("AUNORI_BLOQUEO_VER")) }
    Variants {
        model: Quickshell.screens
        PanelWindow {
            id: p
            required property var modelData
            screen: modelData
            WlrLayershell.layer: WlrLayer.Overlay
            WlrLayershell.namespace: "aunori-galeria"
            exclusionMode: ExclusionMode.Ignore
            anchors { top: true; bottom: true; left: true; right: true }
            Bloqueo { anchors.fill: parent; clave: falsa; pantalla: p.modelData === Quickshell.screens[0] ? "prueba" : p.modelData.name; proximo: "15:59 · Lenguajes" }
        }
    }
}
