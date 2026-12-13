// SPDX-License-Identifier: GPL-3.0-or-later
// Animación numérica con un tiempo y una curva de tema.json (04 §2–3).
import QtQuick

NumberAnimation {
    property string clave: "hover"
    property string curvaNombre: "calma"
    duration: Tema.tiempo(clave)
    easing.type: Easing.BezierSpline
    easing.bezierCurve: Tema.curva(curvaNombre)
}
