// SPDX-License-Identifier: GPL-3.0-or-later
// Notas rápidas (09 §2.4): la libreta del entorno en ~/.config/aunori/notas/<entorno>.md, guardada
// 500 ms después de dejar de escribir.
import QtQuick
import Quickshell
import Quickshell.Io
import qs.comun

Rectangle {
    id: n
    property string entorno
    implicitHeight: Math.max(120, area.implicitHeight + 20)
    radius: 14
    color: Tema.alfa(Tema.tinte, area.activeFocus ? 0.11 : 0.06)
    Behavior on color { MovColor { clave: "hover" } }
    border.width: area.activeFocus ? 1 : 0; border.color: Tema.alfa(Tema.acento, 0.6)
    Behavior on border.color { MovColor { clave: "hover" } }

    property bool _sucio: false
    property string _rutaPendiente: ""
    function _escribir(ruta, contenido) {
        if (!ruta) return
        Quickshell.execDetached(["sh", "-c", 'mkdir -p "$(dirname "$1")" && t="$1.tmp.$$" && printf "%s" "$2" > "$t" && mv -f "$t" "$1"', "_", ruta, contenido])
    }
    function _volcar(ruta) {
        guardar.stop()
        if (!_sucio || !ruta) return
        _sucio = false
        _escribir(ruta, area.text)
    }
    onEntornoChanged: {
        _volcar(_rutaPendiente)
        _rutaPendiente = archivo.path
        area.focus = false
        area.text = ""
    }
    Component.onDestruction: _volcar(_rutaPendiente || archivo.path)

    FileView {
        id: archivo
        path: (Quickshell.env("XDG_CONFIG_HOME") || Quickshell.env("HOME") + "/.config") + "/aunori/notas/" + n.entorno + ".md"
        printErrors: false
        atomicWrites: true
        watchChanges: true
        onFileChanged: reload()
        onLoaded: if (!n._sucio && !area.activeFocus && area.text !== text()) area.text = text()
        onLoadFailed: if (!n._sucio) area.text = ""
    }
    Timer { id: guardar; interval: 500; onTriggered: n._volcar(n._rutaPendiente || archivo.path) }

    TextEdit {
        id: area
        anchors { fill: parent; margins: 10 }
        wrapMode: TextEdit.Wrap
        selectByMouse: true
        color: Tema.textoFuerte
        selectionColor: Tema.alfa(Tema.acento, 0.45)
        font.family: Tema.letra.familia || "Nunito"; font.pointSize: Tema.puntos("base")
        onTextChanged: if (activeFocus) { n._sucio = true; n._rutaPendiente = archivo.path; guardar.restart() }
        Text {
            visible: area.text === "" && !area.activeFocus
            text: Idioma.t("Escribe aquí lo que no quieres olvidar.")
            color: Tema.textoSecundario
            font: area.font
        }
    }
}
