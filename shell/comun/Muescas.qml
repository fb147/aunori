// SPDX-License-Identifier: GPL-3.0-or-later
// Cuenta muescas enteras de la rueda del ratón, para lo que va de paso en paso (el volumen, los entornos). Una rueda de alta
// precisión manda cada muesca en ocho partes: contar cada parte subía el volumen ocho veces.
import QtQuick

QtObject {
    property real _suma: 0
    property double _ultimo: 0
    function contar(giro) {                            // cuántas se completaron: positivo, hacia arriba
        const ya = Date.now()
        if (ya - _ultimo > 600 || giro > 0 !== _suma > 0) _suma = 0       // otra vuelta, o cambió de sentido
        _ultimo = ya; _suma += giro
        const n = Math.trunc(_suma / 120)
        _suma -= n * 120
        return n
    }
}
