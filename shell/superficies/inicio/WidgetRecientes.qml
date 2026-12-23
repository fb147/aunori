// SPDX-License-Identifier: GPL-3.0-or-later
// Widget Archivos recientes (09 §2.4): lo último que se tocó en la carpeta del entorno y en las de sus elementos, para
// seguir donde se dejó. Se vuelve a leer al llegar a Inicio y cada minuto a la vista.
import QtQuick
import Quickshell.Io
import qs.comun
import qs.controles

Column {
    id: w
    property string donde               // el id del entorno, o una carpeta
    property int cuantos: 5
    property int llegada: 0             // cambia cada vez que se llega a Inicio
    onLlegadaChanged: leer.pedir()
    property bool callado               // sin nada, no dice nada (dentro de Carpetas)
    property var lista: null            // null: aún no se sabe
    spacing: 6
    onDondeChanged: { lista = null; leer.pedir() }
    onVisibleChanged: if (visible) leer.pedir()
    Component.onCompleted: leer.pedir()
    Timer { interval: 60000; repeat: true; running: w.visible && !Latido.bloqueada; onTriggered: leer.pedir() }
    Process {
        id: leer
        property bool otra: false       // cambió de carpeta a media lectura: lo que llegue ya no sirve
        function pedir() {
            if (!w.donde || !w.visible) return
            if (running) { otra = true; return }
            command = ["aunori", "archivos", "recientes", w.donde, String(w.cuantos), "--json"]
            running = true
        }
        onExited: if (otra) { otra = false; Qt.callLater(pedir) }
        stdout: StdioCollector { onStreamFinished: { if (leer.otra) return; try { w.lista = JSON.parse(text).datos.archivos || [] } catch (x) { w.lista = w.lista || [] } } }
    }
    Repeater {
        model: w.lista || []
        FilaArchivo { required property var modelData; width: w.width; archivo: modelData }
    }
    Texto {
        visible: !w.callado && !!w.lista && w.lista.length === 0
        width: w.width; wrapMode: Text.WordWrap; estilo: "base"; color: Tema.textoSecundario
        text: Idioma.t("Lo último que guardes en las carpetas de este entorno aparece aquí.")
    }
}
