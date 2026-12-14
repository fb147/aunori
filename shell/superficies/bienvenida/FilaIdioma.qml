// SPDX-License-Identifier: GPL-3.0-or-later
// Una fila del paso de idioma de la bienvenida (09 §6.1): el nombre propio del idioma y la marca si es
// el activo. Al tocarla, toda la bienvenida cambia al instante y el idioma se guarda.
import QtQuick
import qs.comun
import qs.controles

Rectangle {
    id: f
    required property var modelData   // { codigo, nombre } de Idioma.disponibles
    signal elegido()
    readonly property bool activo: Idioma.codigo === modelData.codigo
    height: Math.max(46, txIdi.implicitHeight + 20); radius: 16
    scale: zi.pressed ? 0.98 : 1
    Behavior on scale { Mov { clave: "pulsar" } }
    color: activo ? Tema.alfa(Tema.acento, 0.16) : (zi.containsMouse ? Tema.alfa(Tema.textoFuerte, 0.06) : Tema.alfa(Tema.tinte, 0.05))
    Behavior on color { MovColor { clave: "hover" } }
    border.width: 1; border.color: activo ? Tema.alfa(Tema.acento, 0.6) : Tema.alfa(Tema.bordeVidrio, 0.4)
    Behavior on border.color { MovColor { clave: "hover" } }
    Texto { id: txIdi; x: 16; anchors.verticalCenter: parent.verticalCenter; text: f.modelData.nombre; estilo: "control"; color: Tema.textoFuerte }
    Icono { visible: f.activo; nombre: "hecho"; lado: 18; anchors.right: parent.right; anchors.rightMargin: 16; anchors.verticalCenter: parent.verticalCenter }
    MouseArea {
        id: zi; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
        onClicked: { Idioma.elegir(f.modelData.codigo); Estado.orden(["ajustes", "idioma", f.modelData.codigo]); f.elegido() }
    }
}
