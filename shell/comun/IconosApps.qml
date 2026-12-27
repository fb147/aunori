// SPDX-License-Identifier: GPL-3.0-or-later
// El ícono de una app. Qt lee los del sistema una vez, al entrar: los de una app instalada después salían genéricos
// hasta la siguiente sesión. Lo que falte se busca en el disco, una vez, y otra cuando llegan o se van apps.
pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io

Singleton {
    id: p
    property var _hallados: ({})             // nombre → ruta
    property var _pedidos: ({})              // los que ya se buscaron: se anotan en el mismo objeto, para no avisar a nadie
    property var _cola: []

    function de(nombre, respaldo) {
        const n = String(nombre || ""), otro = respaldo || "application-x-executable"
        if (!n || n[0] === "/") return Quickshell.iconPath(n, otro)
        const x = Quickshell.iconPath(n, true)
        if (x) return x
        if (_hallados[n]) return "file://" + _hallados[n]
        if (!_pedidos[n]) { _pedidos[n] = true; _cola.push(n); junta.restart() }
        return Quickshell.iconPath(otro)
    }

    Connections { target: DesktopEntries.applications; function onValuesChanged() { p._pedidos = ({}) } }
    Timer { id: junta; interval: 250; onTriggered: { if (busca.running) { restart(); return } const l = p._cola; p._cola = []; if (l.length) busca.exec(busca.orden.concat(l)) } }
    Process {
        id: busca
        readonly property var orden: ["sh", "-c", `for n do
            for b in "$HOME/.local/share" /usr/local/share /usr/share /var/lib/flatpak/exports/share "$HOME/.local/share/flatpak/exports/share"; do
                for t in scalable 256x256 128x128 512x512 96x96 64x64 48x48; do for e in svg png; do
                    f="$b/icons/hicolor/$t/apps/$n.$e"; [ -r "$f" ] && { printf '%s\\t%s\\n' "$n" "$f"; continue 4; }
                done; done
                for e in svg png; do f="$b/pixmaps/$n.$e"; [ -r "$f" ] && { printf '%s\\t%s\\n' "$n" "$f"; continue 3; }; done
            done
        done`, "sh"]
        stdout: StdioCollector { onStreamFinished: {
            const h = Object.assign({}, p._hallados); let hay = false
            for (const l of text.split("\n")) { const x = l.split("\t"); if (x[1]) { h[x[0]] = x[1]; hay = true } }
            if (hay) p._hallados = h
        } }
    }
}
