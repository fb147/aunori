// SPDX-License-Identifier: GPL-3.0-or-later
// Suspender y apagar sin entrar. Suspender, al primer toque: no se pierde nada. Apagar pregunta, y cierra las apps
// con cuidado: si una quiere guardar algo, no se apaga y aquí se dice.
import QtQuick
import Quickshell.Io
import qs.comun
import qs.controles

Item {
    id: q
    required property Item paisaje
    property real escala: 1
    property bool preguntando: false
    property string dicho: ""
    readonly property bool ocupado: preguntando || orden.running || dicho !== ""
    implicitWidth: 200; implicitHeight: 40

    function pedir(que) { preguntando = false; dicho = ""; orden.command = ["aunori", "sesion", que, "--json"]; orden.running = true }
    Process {
        id: orden
        stdout: StdioCollector { onStreamFinished: { let r = null; try { r = JSON.parse(text) } catch (e) { }
            if (r && r.ok === false) { const m = r.mensaje || Idioma.t("No se pudo."); q.dicho = m.charAt(0).toUpperCase() + m.slice(1); calla.restart() } } }
    }
    Timer { id: calla; interval: Tema.espera("oferta") * 2; onTriggered: q.dicho = "" }
    Timer { interval: Tema.espera("oferta"); running: q.preguntando; onTriggered: q.preguntando = false }

    Row {
        anchors { right: parent.right; verticalCenter: parent.verticalCenter }
        spacing: 10
        opacity: q.preguntando ? 0 : 1; visible: opacity > 0.01
        Behavior on opacity { Mov { clave: "hover" } }
        Texto { text: orden.running && orden.command[2] === "apagar" ? Idioma.t("Cerrando tus apps…") : q.dicho; estilo: "control"
                color: orden.running ? Tema.textoFuerte : Tema.mezcla(Tema.aviso, Tema.textoVivo, 0.3); anchors.verticalCenter: parent.verticalCenter
                width: Math.min(implicitWidth, 420); wrapMode: Text.WordWrap; horizontalAlignment: Text.AlignRight; visible: text !== "" }
        Boton { mini: true; tipo: "secundario"; icono: "luna"; texto: Idioma.t("Suspender"); onPulsado: q.pedir("suspender") }
        Boton { mini: true; tipo: "secundario"; icono: "apagado"; texto: Idioma.t("Apagar"); onPulsado: q.preguntando = true }
    }
    Esmerilado {
        anchors { right: parent.right; verticalCenter: parent.verticalCenter }
        width: fila.width + 32; height: 52; radio: 26; paisaje: q.paisaje; escala: q.escala
        opacity: q.preguntando ? 1 : 0; visible: opacity > 0.01
        Behavior on opacity { Mov { clave: "hover" } }
        Row {
            id: fila
            anchors.centerIn: parent; spacing: 10
            Texto { text: Idioma.t("¿Apagar? Tus apps se cierran con cuidado."); estilo: "control"; color: Tema.textoFuerte; anchors.verticalCenter: parent.verticalCenter }
            Boton { mini: true; tipo: "secundario"; texto: Idioma.t("Cancelar"); onPulsado: q.preguntando = false }
            Boton { mini: true; tipo: "secundario"; icono: "apagado"; texto: Idioma.t("Apagar"); onPulsado: q.pedir("apagar") }
        }
    }
}
