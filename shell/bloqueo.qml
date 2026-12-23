// SPDX-License-Identifier: GPL-3.0-or-later
// La pantalla de bloqueo (04 §6.3, 08 §5.6). Es un proceso aparte de la interfaz: lo abre el servicio
// aunori-bloqueo, siempre por motor/bin/aunori-bloquear. Quien tapa las pantallas es Hyprland (ext-session-lock): si
// este proceso se cae, la sesión sigue tapada, el servicio lo levanta y retoma el bloqueo donde iba. Solo se abre con
// la contraseña: aquí no hay órdenes por fuera (ningún Canal ni IpcHandler).
import QtQuick
import Quickshell
import Quickshell.Hyprland
import Quickshell.Io
import Quickshell.Wayland
import qs.comun
import qs.superficies.bloqueo

ShellRoot {
    id: r
    settings.watchFiles: false                  // una actualización a medias no toca lo que está tapando la pantalla
    property bool abriendo: false
    property string proximo: ""

    // La interfaz pone un velo al bloquear y lo retira al abrir, para que nada aparezca de golpe (04 §6.5)
    function avisar(que) { Hyprland.dispatch('hl.dsp.event("aunori [\\"isla\\",\\"bloqueo\\",\\"' + que + '\\"]")') }

    WlSessionLock {
        id: candado
        locked: true
        // lo soltó otro (un segundo programa de bloqueo): no hay nada que tapar
        onLockStateChanged: if (!locked && !r.abriendo) Qt.quit()
        onSecureChanged: if (secure) r.avisar("puesto")
        WlSessionLockSurface {
            id: hoja
            color: Tema.fondo
            Bloqueo {
                anchors.fill: parent
                clave: llave
                pantalla: hoja.screen ? hoja.screen.name : ""
                proximo: r.proximo
                puesta: candado.secure
                abriendo: r.abriendo
            }
        }
    }

    Clave {
        id: llave
        pantalla: Hyprland.focusedMonitor ? Hyprland.focusedMonitor.name : ((Quickshell.screens[0] || {}).name || "")
        onAbierta: { r.abriendo = true; r.avisar("abriendo"); suelta.start() }
    }
    Connections {   // si se quita la pantalla donde estaba la tarjeta, pasa a otra
        target: Quickshell
        function onScreensChanged() {
            const n = Quickshell.screens.map(s => s.name)
            if (n.length && n.indexOf(llave.pantalla) < 0) llave.pantalla = Hyprland.focusedMonitor && n.indexOf(Hyprland.focusedMonitor.name) >= 0 ? Hyprland.focusedMonitor.name : n[0]
        }
    }
    Timer { id: suelta; interval: Math.max(1, Tema.tiempo("desbloquear")); onTriggered: { candado.locked = false; r.avisar("abierto"); fin.start() } }
    Timer { id: fin; interval: Tema.espera("bloqueo_fin"); onTriggered: Qt.quit() }     // que el último mensaje salga

    // Bloqueada y sin tocar nada, las pantallas se apagan solas
    function pantallas(si) { Hyprland.dispatch('hl.dsp.dpms({action = "' + (si ? "on" : "off") + '"})') }
    IdleMonitor {
        enabled: candado.secure && !r.abriendo
        timeout: Tema.espera("bloqueo_pantallas") / 1000
        respectInhibitors: false
        onIsIdleChanged: { r.pantallas(!isIdle); if (isIdle) { despierta.stop(); llave.dormir() } else despierta.restart() }
    }
    Timer { id: despierta; interval: Tema.espera("asentar"); onTriggered: llave.dormida = false }
    Process {   // si el proceso anterior se cayó con ellas apagadas, nadie más las encendería
        running: true
        command: ["sh", "-c", "hyprctl -j monitors | grep -q '\"dpmsStatus\": false' && hyprctl dispatch 'hl.dsp.dpms({action = \"on\"})'"]
    }

    Process {
        id: agenda
        running: true
        command: [Quickshell.shellDir + "/../motor/bin/aunori", "agenda", "proximo", "--json"]
        stdout: StdioCollector { onStreamFinished: { let d = null; try { d = JSON.parse(text).datos } catch (e) { }
            r.proximo = d && d.titulo ? Tema.horaDe(d.hora) + " · " + d.titulo : "" } }      // sin nada por delante no se dice nada
    }
    Timer { interval: Tema.espera("bloqueo_agenda"); repeat: true; running: !llave.dormida; onTriggered: agenda.running = true }
}
