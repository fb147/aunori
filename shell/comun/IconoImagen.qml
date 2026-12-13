// SPDX-License-Identifier: GPL-3.0-or-later
// Ícono de app o imagen pequeña, nítido en cualquier escala: se decodifica a su tamaño × la densidad de
// la pantalla, sin mipmap. (IconImage de Quickshell lo decodifica a su tamaño lógico y la gráfica lo
// estira: en escala 2.0 se veía borroso.) Mismo uso: source, implicitSize o width/height, status.
import QtQuick
import QtQuick.Window

Item {
    id: r
    property alias source: img.source
    property real implicitSize: 0
    readonly property alias status: img.status
    readonly property real _lado: Math.max(1, Math.min(width, height)) * (Screen.devicePixelRatio > 0 ? Screen.devicePixelRatio : 1)
    implicitWidth: implicitSize
    implicitHeight: implicitSize
    Image {
        id: img
        anchors.fill: parent
        sourceSize: Qt.size(Math.ceil(r._lado), Math.ceil(r._lado))
        fillMode: Image.PreserveAspectFit
        asynchronous: true
        smooth: true
    }
}
