// SPDX-License-Identifier: GPL-3.0-or-later
// Ícono de app o imagen pequeña, nítido en cualquier escala: se decodifica a un múltiplo potencia de
// dos de su tamaño (al menos 128 px) con mipmap. Así QIcon siempre toma el recurso de mayor resolución
// (en vez de estirar uno de 16/32 px) y el mipmap aterriza exacto en 1x y 2x sin perder detalle en
// escalas fraccionarias. Mismo uso: source, implicitSize o width/height, status.
import QtQuick
import QtQuick.Window

Item {
    id: r
    property alias source: img.source
    property real implicitSize: 0
    readonly property alias status: img.status
    readonly property real _base: Math.min(width > 0 ? width : implicitSize, height > 0 ? height : implicitSize)
    readonly property int _lado: {
        const b = Math.ceil(_base)
        if (b <= 0) return 128
        const dpr = Screen.devicePixelRatio > 0 ? Screen.devicePixelRatio : 1
        const meta = Math.max(128, Math.ceil(b * dpr))
        let n = b
        while (n < meta && n < 256) n *= 2
        return n
    }
    implicitWidth: implicitSize
    implicitHeight: implicitSize
    Image {
        id: img
        anchors.fill: parent
        sourceSize: Qt.size(r._lado, r._lado)
        fillMode: Image.PreserveAspectFit
        asynchronous: true
        smooth: true
        mipmap: true
    }
}
