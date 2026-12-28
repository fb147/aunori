// SPDX-License-Identifier: GPL-3.0-or-later
// La luz del borde de arriba (05 §20): qué hace el asistente, de reojo y sin leer. En la pantalla donde
// empezó. No recibe el puntero ni el teclado, y no sale al dictar, en pantalla completa ni con un juego.
import QtQuick
import Quickshell
import Quickshell.Wayland
import qs.comun

PanelWindow {
    id: w
    required property var modelData
    screen: modelData
    property bool _lista: false                             // recién creada: se abre, no aparece de golpe
    Component.onCompleted: Qt.callLater(() => w._lista = true)
    readonly property bool ver: Asistente.conLuz && Asistente.pantalla === modelData.name && _lista
    visible: ver || luz.abierta > 0.01
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.namespace: "aunori-asistente-luz"
    WlrLayershell.keyboardFocus: WlrKeyboardFocus.None
    exclusionMode: ExclusionMode.Ignore
    anchors { top: true; left: true; right: true }
    implicitHeight: luz.implicitHeight
    color: "transparent"
    mask: Region {}                                         // el puntero pasa

    // al cerrarse conserva el último color: no salta a otro mientras se va
    property string ultimo: "escuchando"
    readonly property string ahora: Asistente.estado
    onAhoraChanged: if (Asistente.conLuz) ultimo = ahora
    DibujoLuz { id: luz; anchors.fill: parent; estado: w.ver ? w.ahora : w.ultimo; nivel: w.ver ? Asistente.nivel : 0
                cierre: w.ver ? Asistente.cierre : 0; oyendo: Asistente.oyendo; oigo: w.ver && Asistente.oigo; resta: w.ver ? Asistente.resta : 1; mira: Asistente.mirando !== ""; encendida: w.ver }
}
