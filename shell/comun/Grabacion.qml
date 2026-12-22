// SPDX-License-Identifier: GPL-3.0-or-later
// La grabación de la pantalla (05 §12). La verdad es el proceso que graba, no un aviso: el motor deja quién es en
// /run/user/…/aunori/grabacion.json y aquí se le sigue hasta que termina. Así la isla no se queda diciendo «Grabando»
// si el grabador se cae, y la recupera si la interfaz se reinicia a media grabación.
pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io

Singleton {
    id: g
    readonly property string _run: (Quickshell.env("XDG_RUNTIME_DIR") || "/tmp") + "/aunori"
    property var dato: null                               // { pid, archivo, desde }
    readonly property bool activa: dato !== null
    property int segundos: 0
    readonly property string tiempo: Medios.tiempo(segundos)
    // la última que terminó, para su vista previa: { archivo, foto, segundos, megas, cortada }
    property var hecha: null

    function revisar() { archivo.reload() }
    FileView {
        id: archivo
        path: g._run + "/grabacion.json"; printErrors: false
        onLoaded: {
            let d = null
            try { d = JSON.parse(text()) } catch (e) { }
            if (!d || !d.pid || g.activa) return
            g.dato = d
            g._contar()
            sigue.running = true
        }
    }
    function _contar() { segundos = dato ? Math.max(0, Math.round(Date.now() / 1000 - dato.desde)) : 0 }
    Timer { interval: 1000; repeat: true; running: g.activa; onTriggered: g._contar() }
    // Espera a que el grabador termine, por lo que sea, y mira qué dejó: «bytes duración pedido» (0 si nadie lo detuvo: se
    // cortó) y un cuadro para la vista previa. Un archivo que no se puede abrir no es un video: va a la papelera
    Process {
        id: sigue
        command: ["sh", "-c", 'tail --pid="$1" -f /dev/null; j="$3/grabacion.json"; grep -q "\\"detenida\\"" "$j" 2>/dev/null && p=1 || p=0; rm -f "$j" "$3"/grabacion-*.jpg\n'
                  + '[ -e "$2" ] || exit 1\n'
                  + 't=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$2" 2>/dev/null) || { gio trash -- "$2" 2>/dev/null; exit 1; }\n'
                  + 'ffmpeg -v error -y -i "$2" -frames:v 1 -vf scale=640:-2 "$4" </dev/null 2>/dev/null; echo "$(stat -c %s "$2") $t $p"', "_",
                  String(g.dato ? g.dato.pid : 0), g.dato ? g.dato.archivo : "", g._run, g._foto]
        stdout: StdioCollector { id: dejo }
        onExited: codigo => {
            const d = g.dato, foto = g._foto, x = dejo.text.trim().split(" ")
            g.dato = null
            if (codigo !== 0 || !d) { Estado.aviso(Idioma.t("La grabación se cortó y no quedó ningún video")); return }
            g.hecha = { archivo: d.archivo, foto: foto, megas: Number(x[0]) / 1e6, segundos: Math.round(Number(x[1]) || g.segundos), cortada: x[2] === "0" }
            Estado.capturaHecha = ""
            Estado.capturaHecha = d.archivo
        }
    }
    readonly property string _foto: _run + "/grabacion-" + (dato ? dato.desde : 0) + ".jpg"
}
