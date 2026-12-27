// SPDX-License-Identifier: GPL-3.0-or-later
// Quien usa el equipo: el nombre con que pidió que se le salude (en la bienvenida, y es opcional: sin él, «Buenos
// días»), su foto (~/.face, si la puso) y cómo se le saluda a cada hora, igual en Inicio, al entrar y en el bloqueo.
// Hasta la 0.1.0, dejarlo vacío usaba el de su cuenta: quien hizo así la bienvenida conserva su saludo («sin_nombre»
// solo lo escribe la bienvenida de ahora).
pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io

Singleton {
    id: p
    property string _cuenta: ""
    property string foto: ""                 // la ruta, o «» si no hay
    readonly property var _pu: Tema.ajustes.primer_uso || {}
    readonly property string nombre: (_pu.nombre || "").trim() || (_pu.hecho && !_pu.sin_nombre ? _cuenta : "")
    readonly property string inicial: (nombre || _cuenta || "A").charAt(0).toUpperCase()

    Process {
        running: true
        command: ["sh", "-c", 'getent passwd "$USER" | cut -d: -f5 | cut -d, -f1 | cut -d" " -f1; [ -r "$HOME/.face" ] && echo "$HOME/.face"']
        stdout: StdioCollector { onStreamFinished: {
            const l = text.split("\n"), n = (l[0] || "").trim() || Quickshell.env("USER") || ""
            p._cuenta = n === n.toUpperCase() || n === n.toLowerCase() ? n.charAt(0).toUpperCase() + n.slice(1).toLowerCase() : n
            p.foto = (l[1] || "").trim()
        } }
    }

    // una ruta de su carpeta personal, corta: «~/Escuela/Álgebra»
    function corta(ruta) { const h = Quickshell.env("HOME") + "/"; return ruta.indexOf(h) === 0 ? "~/" + ruta.slice(h.length) : ruta }

    function saludo(hora) {
        const n = nombre
        if (hora < 5 || hora >= 19) return n ? Idioma.t("Buenas noches, {nombre}", { nombre: n }) : Idioma.t("Buenas noches")
        if (hora < 12) return n ? Idioma.t("Buenos días, {nombre}", { nombre: n }) : Idioma.t("Buenos días")
        return n ? Idioma.t("Buenas tardes, {nombre}", { nombre: n }) : Idioma.t("Buenas tardes")
    }
}
