// SPDX-License-Identifier: GPL-3.0-or-later
// La isla ofrece el recorrido al terminar la bienvenida y al entrar a cada sesión (09 §6.2):
// «¿Un recorrido de 10 pasos?» con «Ver el recorrido», «Más tarde» y la casilla «No volver a mostrar».
// Espera la respuesta: no se va sola.
import QtQuick
import Quickshell
import Quickshell.Wayland
import qs.comun
import qs.controles

PanelWindow {
    id: o
    required property var modelData
    screen: modelData
    property string pantallaFijada: ""
    Connections { target: Estado; function onOfrecerRecorridoChanged() {
        o.pantallaFijada = Estado.ofrecerRecorrido ? (Estado.pantallaFoco || (Quickshell.screens[0] ? Quickshell.screens[0].name : "")) : ""
    } }
    readonly property bool abierto: Estado.ofrecerRecorrido && !Llegada.activa && modelData.name === o.pantallaFijada
    visible: abierto || em.visible
    mask: abierto ? null : sinPuntero
    Region { id: sinPuntero }
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.namespace: "aunori-oferta"
    exclusionMode: ExclusionMode.Ignore
    anchors.top: true
    margins.top: 46
    implicitWidth: caja.width + 20; implicitHeight: caja.height + 28
    color: "transparent"
    function responder(ver) {
        if (nunca.marcada) Estado.orden(["ajustes", "recorrido", "no"])
        if (ver) Estado.recorrer(); else Estado.ofrecerRecorrido = false
    }
    onAbiertoChanged: if (abierto) nunca.marcada = false
    Emergente {
        id: em
        abierto: o.abierto
        familia: "barra"
        x: 10; y: 10
        width: caja.width; height: caja.height
        Vidrio {
            id: caja
            width: Math.max(arriba.implicitWidth, abajo.implicitWidth) + 36; height: col.implicitHeight + 28; radio: 24; elevado: true; flotante: true
            Column {
                id: col; anchors.centerIn: parent; spacing: 12
                Row {
                    id: arriba; spacing: 10
                    Icono { nombre: "estrella"; lado: 18; anchors.verticalCenter: parent.verticalCenter }
                    Texto { text: Idioma.t("¿Un recorrido de 10 pasos? Con animaciones y para probar"); estilo: "control"; color: Tema.textoFuerte; anchors.verticalCenter: parent.verticalCenter }
                }
                Item {
                    width: Math.max(arriba.implicitWidth, abajo.implicitWidth); height: abajo.implicitHeight
                    Casilla { id: nunca; texto: Idioma.t("No volver a mostrar"); anchors.verticalCenter: parent.verticalCenter }
                    Row {
                        id: abajo; anchors.right: parent.right; spacing: 8
                        leftPadding: nunca.implicitWidth + 24
                        Boton { mini: true; tipo: "secundario"; texto: Idioma.t("Más tarde"); onPulsado: o.responder(false) }
                        Boton { mini: true; texto: Idioma.t("Ver el recorrido"); onPulsado: o.responder(true) }
                    }
                }
            }
        }
    }
}
