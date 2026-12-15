// SPDX-License-Identifier: GPL-3.0-or-later
// La isla recuerda que Aunori se puede apoyar en Ko-fi (09 §6.4): una vez por encendido, a los
// 30 min (Estado decide cuándo). «Apoyar en Ko-fi» abre la página y ya no vuelve a preguntar;
// «Más tarde» lo deja para el próximo encendido; la casilla «No volver a mostrar» lo apaga
// (Ajustes › Sistema › «Recordar el apoyo» lo vuelve a encender). Espera la respuesta.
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
    Connections { target: Estado; function onOfrecerApoyoChanged() {
        o.pantallaFijada = Estado.ofrecerApoyo ? (Estado.pantallaFoco || (Quickshell.screens[0] ? Quickshell.screens[0].name : "")) : ""
    } }
    readonly property bool abierto: Estado.ofrecerApoyo && !Llegada.activa && modelData.name === o.pantallaFijada
    visible: abierto || em.visible
    mask: abierto ? null : sinPuntero
    Region { id: sinPuntero }
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.namespace: "aunori-apoyo"
    exclusionMode: ExclusionMode.Ignore
    anchors.top: true
    margins.top: 46
    implicitWidth: caja.width + 20; implicitHeight: caja.height + 28
    color: "transparent"
    function responder(apoyar) {
        if (apoyar) Quickshell.execDetached(["xdg-open", Estado.urlKofi])
        if (apoyar || nunca.marcada) Estado.orden(["ajustes", "apoyo", "no"])
        Estado.ofrecerApoyo = false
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
                    Icono { nombre: "cara"; lado: 18; anchors.verticalCenter: parent.verticalCenter }
                    Texto { text: Idioma.t("¿Te gusta Aunori? Si te sirve, puedes apoyarlo en Ko-fi"); estilo: "control"; color: Tema.textoFuerte; anchors.verticalCenter: parent.verticalCenter }
                }
                Item {
                    width: Math.max(arriba.implicitWidth, abajo.implicitWidth); height: abajo.implicitHeight
                    Casilla { id: nunca; texto: Idioma.t("No volver a mostrar"); anchors.verticalCenter: parent.verticalCenter }
                    Row {
                        id: abajo; anchors.right: parent.right; spacing: 8
                        leftPadding: nunca.implicitWidth + 24
                        Boton { mini: true; tipo: "secundario"; texto: Idioma.t("Más tarde"); onPulsado: o.responder(false) }
                        Boton { mini: true; texto: Idioma.t("Apoyar en Ko-fi"); onPulsado: o.responder(true) }
                    }
                }
            }
        }
    }
}
