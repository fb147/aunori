// SPDX-License-Identifier: GPL-3.0-or-later
// Una orden que se pide muchas veces seguidas (un deslizador que se arrastra, una tecla sostenida): corre de una en una
// y, si llegan más rápido de lo que tarda, solo se manda la última. Así nada se amontona ni llega en desorden.
import QtQuick
import Quickshell.Io

Process {
    id: p
    property var _sigue: null
    function pedir(orden) { if (running) _sigue = orden; else { command = orden; running = true } }
    onExited: if (_sigue) { const o = _sigue; _sigue = null; command = o; running = true }
}
