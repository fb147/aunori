// SPDX-License-Identifier: GPL-3.0-or-later
// Apertura de paneles (04 §5.1): crece de escala_min a 1 y se traslada desde su origen, en
// «paneles» al abrir y «cerrar_ventana» al cerrar. La opacidad va por delante al abrir
// (min(1, progreso × 1.8)) y acompaña al recorrido al cerrar.
import QtQuick

Item {
    id: e
    property bool abierto: false
    property string familia: "barra"     // barra · banner · centrada · muelle · lateral · ficha · puntero
    property real origenX: width / 2     // punto desde el que crece, en coordenadas propias
    property real origenY: familia === "muelle" ? height : (familia === "centrada" ? height / 2 : 0)
    readonly property var _f: ((Tema.datos.familias || {})[familia]) || ({ escala_min: 0.94, desplazamiento: 0 })

    property real progreso: 0
    states: State { name: "abierto"; when: e.abierto; PropertyChanges { e.progreso: 1 } }
    transitions: [
        Transition { to: "abierto"; Mov { property: "progreso"; clave: "paneles"; curvaNombre: "entra" } },
        Transition { from: "abierto"; Mov { property: "progreso"; clave: "cerrar_ventana"; curvaNombre: "sale" } }
    ]

    visible: progreso > 0.001
    opacity: abierto ? Math.min(1, progreso * 1.8) : progreso
    transform: [
        Scale {
            origin.x: e.origenX; origin.y: e.origenY
            xScale: e._f.escala_min + (1 - e._f.escala_min) * e.progreso
            yScale: xScale
        },
        Translate { y: e._f.desplazamiento * (1 - e.progreso) }
    ]
}
