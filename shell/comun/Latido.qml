// SPDX-License-Identifier: GPL-3.0-or-later
// Latido sensorial de Aunori: sonidos cálidos y avisos breves ante eventos cotidianos del equipo
// (llegada a la sesión, cargador, dispositivos USB, micrófono y Bloq Mayús). Todo por eventos
// (UPower, PipeWire, udevadm monitor), nunca por consulta repetida, respetando No molestar y Sonidos.
pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Services.UPower

Singleton {
    id: s
    readonly property bool activo: true
    // Contadores de pulso para que la barra anime suavemente cuando cambia el estado
    property int pulsoCarga: 0
    property int pulsoUsb: 0
    property bool penumbra: false           // sin usar el equipo: está por bloquearse (lo dice hypridle, módulo «reposo»)
    property bool velo: false                // tapa el escritorio al bloquear y lo descubre al volver (04 §6.5)
    property bool bloqueada: false           // la sesión está bloqueada: nada de lo de aquí se ve

    property bool _listo: false
    Timer { id: gracia; interval: 3200; running: true; onTriggered: { s._listo = true; Memorias.revisar() } }      // las que ya estaban no se anuncian
    // Reposo: al volver, los USB se vuelven a conectar todos juntos y el cargador o el micrófono pueden
    // haber cambiado: nada de sonidos ni píldoras hasta que se asiente. «dormir» lo llama el gancho antes
    // de dormir; «despertar», el de después. Si el de después no llegara, el respaldo de 60 s lo devuelve
    // (el reloj de los Timer no avanza durante el reposo: cuenta desde que se vuelve).
    function dormir() { _listo = false; gracia.stop(); trasReposo.interval = 60000; trasReposo.restart() }
    function despertar() { _listo = false; gracia.stop(); trasReposo.interval = 8000; trasReposo.restart(); penumbra = false }
    Timer { id: trasReposo; onTriggered: s._listo = true }

    // ── 1. Sonido de bienvenida una sola vez por sesión real de Hyprland ──
    readonly property string _run: (Quickshell.env("XDG_RUNTIME_DIR") || "/tmp") + "/aunori"
    readonly property string _marcaInicio: _run + "/sonido-inicio-" + (Quickshell.env("HYPRLAND_INSTANCE_SIGNATURE") || "sin-hyprland")
    FileView { id: fInicio; path: s._marcaInicio; blockLoading: true; printErrors: false }
    Timer {
        id: bienvenidaSonido
        interval: 650
        running: true
        onTriggered: {
            if ((fInicio.text() || "").trim() !== "") return
            Quickshell.execDetached(["sh", "-c", 'mkdir -p "$1" && echo 1 > "$2"', "_", s._run, s._marcaInicio])
            Avisos.sonar("desktop-login")
        }
    }

    // ── 2. Cargador conectado / desconectado (UPower) ──
    readonly property var bateria: UPower.displayDevice
    readonly property bool hayBateria: !!(bateria && bateria.isLaptopBattery)
    readonly property int carga: hayBateria ? Math.round(bateria.percentage * (bateria.percentage <= 1 ? 100 : 1)) : 0
    readonly property bool enBateria: UPower.onBattery
    property bool _enBateriaAntes: true
    Component.onCompleted: _enBateriaAntes = UPower.onBattery
    onEnBateriaChanged: {
        const antes = _enBateriaAntes
        _enBateriaAntes = enBateria
        if (!_listo || !hayBateria || antes === enBateria) return
        if (!enBateria) {
            pulsoCarga++
            Avisos.sonar("power-plug")
            if (Jugando.id === "") Estado.pildora(Idioma.t("Cargando · {p} %", { p: carga }))
        } else {
            Avisos.sonar("power-unplug")
            if (Jugando.id === "") Estado.pildora(Idioma.t("En batería · {p} %", { p: carga }))
        }
    }

    // ── 3. Micrófono silenciado / activo (PipeWire) ──
    readonly property var entrada: Microfono.entrada
    readonly property bool micMudo: Microfono.mudo
    property bool _micAntes: false
    onEntradaChanged: _micAntes = micMudo
    onMicMudoChanged: {
        const antes = _micAntes
        _micAntes = micMudo
        if (!_listo || !entrada || antes === micMudo) return
        Avisos.sonar("toggle-click")
        if (Jugando.id === "") Estado.pildora(micMudo ? Idioma.t("Micrófono silenciado") : Idioma.t("Micrófono encendido"))
    }

    // ── 4. Dispositivos USB conectados / desconectados (udevadm monitor) ──
    property double _ultimoUsb: 0
    property int _fallosUsb: 0
    Timer { id: reabrirUsb; onTriggered: vigiaUsb.running = true }
    Timer { id: raton; interval: Tema.espera("asentar"); onTriggered: Estado.hypr("AUNORI.entrada.raton()") }   // ¿se apaga el touchpad? (09 §5.6)
    Process {
        id: vigiaUsb
        running: true
        command: ["udevadm", "monitor", "--udev", "--subsystem-match=usb/usb_device", "--subsystem-match=input", "--subsystem-match=block"]
        // si udevadm se cierra, se vuelve a abrir (cada vez más espaciado; tras 6 fallos seguidos, se deja)
        onExited: if (s._fallosUsb < 6) { s._fallosUsb++; reabrirUsb.interval = 10000 * s._fallosUsb; reabrirUsb.restart() }
        stdout: SplitParser {
            onRead: linea => {
                s._fallosUsb = 0
                if (linea.endsWith("(block)")) { if (!/\/block\/(zram|loop)/.test(linea)) Memorias.revisar(); return }      // ¿una memoria? la isla ofrece abrirla
                if (linea.endsWith("(input)")) { if (/\/mouse\d+ /.test(linea)) raton.restart(); return }
                if (!s._listo) return
                const esAdd = /\badd\b/.test(linea)
                const esRem = /\bremove\b/.test(linea)
                if (!esAdd && !esRem) return
                const ahora = Date.now()
                if (ahora - s._ultimoUsb < 1200) return
                s._ultimoUsb = ahora
                s.pulsoUsb++
                Avisos.sonar(esAdd ? "device-added" : "device-removed")
                if (Jugando.id === "") Estado.pildora(esAdd ? Idioma.t("Dispositivo conectado") : Idioma.t("Dispositivo desconectado"))
            }
        }
    }

    // ── 5. Bloq Mayús (llamado por Hyprland al soltar Caps_Lock sin consumir la tecla) ──
    Process {
        id: leeMayus
        command: ["sh", "-c", 'for f in /sys/class/leds/*::capslock/brightness; do [ -r "$f" ] && cat "$f" && exit 0; done']
        stdout: StdioCollector {
            onStreamFinished: {
                const v = text.trim()
                if (v !== "0" && v !== "1") return
                Avisos.sonar("toggle-click")
                if (Jugando.id === "") Estado.pildora(v === "1" ? Idioma.t("Bloq Mayús activado") : Idioma.t("Bloq Mayús desactivado"))
            }
        }
    }
    function revisarMayus() {
        if (!_listo || leeMayus.running) return
        leeMayus.running = true
    }

    // ── 6. Bloqueo (04 §6.5): lo cuentan su puerta (aunori-bloquear: «poniendo») y su pantalla, bloqueo.qml
    // («puesto», «abriendo», «abierto»). Es otro proceso: si se cae a medias o un mensaje se pierde, se le pregunta a
    // Hyprland, para que el velo nunca se quede puesto.
    function bloqueo(que) {
        velo = que !== "abierto"
        bloqueada = que === "puesto" || que === "abriendo"
        duda.interval = Tema.espera("bloqueo_duda") * (que === "puesto" ? 15 : 1)
        if (velo) duda.restart(); else { duda.stop(); penumbra = false }
    }
    Timer { id: duda; onTriggered: preguntaBloqueo.running = true }
    Process {   // también al arrancar: la interfaz puede reiniciarse con la sesión bloqueada (al volver de dormir)
        id: preguntaBloqueo
        running: true
        command: ["hyprctl", "-j", "locked"]
        stdout: StdioCollector { onStreamFinished: { const si = /true/.test(text); if (si || s.velo) s.bloqueo(si ? "puesto" : "abierto") } }
    }
}
