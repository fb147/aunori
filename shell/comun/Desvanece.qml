// SPDX-License-Identifier: GPL-3.0-or-later
// El efecto que aplica una máscara de bordes (MascaraBordes): «layer.effect: Desvanece { maskSource: mascara }».
// El umbral va en 0.5 con la extensión en 1, que es lo que copia tal cual el alfa de la máscara; con el umbral de
// fábrica (0) MultiEffect deja pasar todo y el borde se corta en seco sin avisar.
import QtQuick.Effects

MultiEffect { maskEnabled: true; maskThresholdMin: 0.5; maskSpreadAtMin: 1 }
