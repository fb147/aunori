// SPDX-License-Identifier: GPL-3.0-or-later
import QtQuick

ColorAnimation {
    property string clave: "hover"
    property string curvaNombre: "calma"
    duration: Tema.tiempo(clave)
    easing.type: Easing.BezierSpline
    easing.bezierCurve: Tema.curva(curvaNombre)
}
