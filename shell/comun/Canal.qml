// SPDX-License-Identifier: GPL-3.0-or-later
// Un destino de órdenes de la interfaz (Ordenes.qml): sus funciones se piden igual desde Hyprland y el motor (directo)
// que con «qs -c aunori ipc call <destino> <función> …».
import QtQuick
import Quickshell.Io

IpcHandler {
    id: c
    Component.onCompleted: Ordenes.anotar(c)
    Component.onDestruction: Ordenes.borrar(c)
}
