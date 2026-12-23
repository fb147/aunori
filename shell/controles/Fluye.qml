// SPDX-License-Identifier: GPL-3.0-or-later
// Varios controles en una fila de Ajustes: miden lo que ocupan (así quedan pegados a la derecha, como los demás) y, si
// pasan de «maximo», siguen en otra línea.
import QtQuick

Flow {
    id: f
    property real maximo: 440
    spacing: 6
    width: {
        let w = 0
        for (let i = 0; i < children.length; i++) if (children[i].visible && children[i].width > 0) w += (w > 0 ? spacing : 0) + children[i].width
        return Math.min(maximo, Math.ceil(w))
    }
}
