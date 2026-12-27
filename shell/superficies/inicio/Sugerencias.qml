// SPDX-License-Identifier: GPL-3.0-or-later
// El widget «Sugerencias» (06 §2.1): cada una es una tarjeta con un botón y una ×; la × la descarta
// para siempre en ese entorno. Las de agregar se dan por hechas cuando ya hay elementos. Cuando se
// agotan, dice «Todo listo» y ofrece quitarse.
import QtQuick
import qs.comun
import qs.controles

Column {
    id: s
    property int entorno: 1
    property string pantalla
    readonly property var ent: Estado.entorno(entorno)
    readonly property bool conElementos: Estado.elementosDe(entorno).length > 0
    // fuera lo ya hecho: descartadas, «agrega» con elementos, y las apps que ya están instaladas
    readonly property var lista: (Estado.sugerencias[ent.plantilla] || []).filter(x =>
        (ent.descartadas || []).indexOf(x.id) < 0 && !(x.abrir === "elemento-nuevo" && conElementos)
        && !(x.app && Estado.entrada(x.app)) && !(x.si === "sin-google" && Estado.googleConectada) && !(x.si === "con-google" && !Estado.googleConectada))
    spacing: 8

    function hacer(x) {
        if (x.abrir === "elemento-nuevo") Estado.formulario = { tipo: "elemento", entorno: s.entorno, pantalla: s.pantalla }
        else if (x.abrir && Estado.paneles.indexOf(x.abrir) >= 0 && x.abrir !== "ajustes") Estado.abrirPanel(x.abrir)   // «misiones»
        else if (x.abrir) Estado.abrirAjustes(x.abrir, "")
        else if (x.app) Estado.ordenes([["apps", "instalar", x.app]], true)   // en una terminal; al acabar avisa y ofrece abrirla (13 §5.11)
        else if (x.orden) Estado.ordenes([x.orden.replace("{entorno}", s.ent.id).split(" ")], true)
        if (x.hecho || x.orden) descartar(x)
    }
    function descartar(x) { Estado.orden(["entorno", "editar", s.ent.id, "descartar", x.id]) }

    Repeater {
        model: s.lista
        Rectangle {
            id: t
            required property var modelData
            width: s.width; height: 50; radius: 14
            color: Tema.alfa(Tema.tinte, 0.07)
            Behavior on color { MovColor { clave: "hover" } }
            Texto {
                anchors { left: parent.left; leftMargin: 12; right: boton.left; rightMargin: 8; verticalCenter: parent.verticalCenter }
                text: Idioma.t(t.modelData.texto); estilo: "meta"; color: Tema.texto; wrapMode: Text.WordWrap; maximumLineCount: 2; elide: Text.ElideRight
            }
            Boton { id: boton; mini: true; texto: Idioma.t(t.modelData.boton); onPulsado: s.hacer(t.modelData)
                    anchors { right: equis.left; rightMargin: 4; verticalCenter: parent.verticalCenter } }
            Item {
                id: equis
                width: 26; height: 26
                anchors { right: parent.right; rightMargin: 8; verticalCenter: parent.verticalCenter }
                Toque { pulsado: ze.pressed; hundir: 0.90 }   // el toque de Aunori (04 §1.8)
                Icono { anchors.centerIn: parent; nombre: "cerrar"; lado: 12; opacity: ze.containsMouse ? 1 : 0.6
                        Behavior on opacity { Mov { clave: "hover" } } }
                MouseArea { id: ze; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                            onClicked: s.descartar(t.modelData) }
            }
        }
    }
    Row {
        visible: s.lista.length === 0
        spacing: 10
        Texto { text: Idioma.t("Todo listo."); estilo: "base"; color: Tema.textoSecundario; anchors.verticalCenter: parent.verticalCenter }
        Boton { mini: true; tipo: "secundario"; texto: Idioma.t("Quitar este widget")
                onPulsado: Estado.ordenes([["entorno", "widget", s.ent.id, "quitar", "sugerencias"]], true) }
    }
}
