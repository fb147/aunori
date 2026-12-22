// SPDX-License-Identifier: GPL-3.0-or-later
// Lo que decidió el árbitro de energía (08 §3.2): perfil y su motivo, juego abierto, efectos bajos y Modo
// lite. Lo escribe aunori-sesion; aquí solo se lee. Aparte de Estado para que el tema sirva en otro proceso
// (la pantalla de bloqueo) sin traerse el escritorio entero.
pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io

Singleton {
    readonly property var datos: { try { return JSON.parse(archivo.text()) || ({}) } catch (x) { return ({}) } }
    FileView { id: archivo; path: (Quickshell.env("XDG_RUNTIME_DIR") || "/tmp") + "/aunori/energia.json"; watchChanges: true; onFileChanged: reload(); printErrors: false }
}
