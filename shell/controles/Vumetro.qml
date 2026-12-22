// SPDX-License-Identifier: GPL-3.0-or-later
// Lo que oye el micrófono, en vivo (05 §4): barritas que se encienden con la voz, en decibeles. Solo mide
// mientras está a la vista. En un micrófono Bluetooth no: abrirlo bajaría la calidad de lo que suena.
import QtQuick
import Quickshell.Services.Pipewire
import qs.comun

Item {
    id: v
    property var nodo: null
    property bool activo: true
    property real simNivel: -1             // para la galería y las pruebas
    readonly property bool mide: !!nodo && !/^bluez/.test(nodo.name || "")
    readonly property int barras: Math.max(8, Math.floor((width + 3) / 9))
    // El silencio de un micrófono no mide cero: unos hacen ruido y otros traen una señal continua. Se cuenta
    // desde su piso, lo más bajo de los últimos segundos: callado no enciende nada y la voz sí se nota.
    property real _piso: -60
    property var _bajos: []
    property real _bajo: 0
    property int _van: 0
    property real _oido: 0
    function _medir(pico) {
        const db = Math.max(-60, 60 * Math.log(Math.max(1e-6, pico)) / Math.LN10)   // «peak» viene en la escala del volumen: raíz cúbica
        _bajo = _van === 0 ? db : Math.min(_bajo, db)
        if (++_van >= 8) { _van = 0; _bajos.push(_bajo); if (_bajos.length > 24) _bajos.shift(); _piso = Math.min.apply(null, _bajos) }
        _oido = _bajos.length ? Math.max(0, Math.min(1, (db - _piso - 3) / (-9 - _piso))) : 0
    }
    property real nivel: simNivel >= 0 ? simNivel : oido.enabled ? _oido : 0
    Behavior on nivel { NumberAnimation { duration: Tema.tiempo("hover"); easing.type: Easing.OutQuad } }
    PwNodePeakMonitor { id: oido; node: v.nodo; enabled: v.activo && v.mide && v.simNivel < 0; onPeakChanged: v._medir(peak); onEnabledChanged: { v._bajos = []; v._van = 0; v._oido = 0 } }
    implicitWidth: 260; implicitHeight: 14
    visible: mide || simNivel >= 0
    Row {
        spacing: 3
        Repeater {
            model: v.barras
            Rectangle {
                required property int index
                readonly property real lugar: v.barras > 1 ? index / (v.barras - 1) : 0
                width: (v.width - 3 * (v.barras - 1)) / v.barras; height: v.height; radius: width / 2
                // encendida del todo si el nivel la rebasa; la de la punta, a medias
                readonly property real luz: Math.max(0, Math.min(1, v.nivel * v.barras - index))
                color: Tema.mezcla(Tema.alfa(Tema.tinte, 0.12), lugar > 0.9 ? Tema.aviso : Tema.mezcla(Tema.acento, Tema.acento2, lugar), luz)
            }
        }
    }
}
