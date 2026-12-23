// SPDX-License-Identifier: GPL-3.0-or-later
// Apertura de paneles (04 §5.1): nace de su origen. Al abrir, el recorrido (escala de escala_min a 1 y
// traslado de «desplazamiento» a 0) dura «paneles» × 1.3 y se asienta con aunori-rebote, un solo
// sobrepaso medido; la luz (opacidad) llega antes, en «contenido», y lo de dentro aparece un instante
// después del vidrio («contenido»: úsalo en el interior). Al cerrar, todo junto en «cerrar_ventana» × 1.2
// con aunori-sale. El desenfoque de Hyprland aparece con la forma todavía pequeña y crece con ella:
// así no se enciende de golpe sobre el panel ya hecho. En Modo lite, el mismo recorrido en pocos cuadros
// contados y sin rebote (Pasos.qml), pero solo en una ventana de su tamaño (Colgadas.qml): en una capa de
// pantalla entera cada cuadro cuesta la pantalla entera, y ahí aparece de golpe.
import QtQuick

Item {
    id: e
    property bool abierto: false
    property string familia: "barra"     // barra · banner · centrada · muelle · lateral · ficha · puntero
    property real origenX: width / 2     // punto desde el que crece, en coordenadas propias
    property real origenY: familia === "muelle" ? height : (familia === "centrada" ? height / 2 : 0)
    readonly property var _f: ((Tema.datos.familias || {})[familia]) || ({ escala_min: 0.92, desplazamiento: 0 })

    property bool enPasos: false
    Pasos { id: pasos; dentro: e.abierto && Tema.modoLite; contados: e.enPasos && Tema.conPasos }
    function reentrar() { pasos.otraVez() }      // en Modo lite: lo que lleva cambió, y llega como si se abriera
    property real progreso: pasos.valor  // el recorrido (pasa apenas de 1 al asentarse)
    property real luz: pasos.valor       // la opacidad
    // lo de dentro: entra cuando el vidrio ya va a medio camino y se va primero
    readonly property real contenido: Math.max(0, Math.min(1, luz * 1.7 - 0.7))

    states: State { name: "abierto"; when: e.abierto && !Tema.modoLite; PropertyChanges { e.progreso: 1; e.luz: 1 } }
    transitions: [
        Transition { to: "abierto"
            ParallelAnimation {
                NumberAnimation { target: e; property: "progreso"; duration: Tema.tiempo("paneles") * 1.3
                                  easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("rebote") }
                NumberAnimation { target: e; property: "luz"; duration: Tema.tiempo("contenido")
                                  easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") }
            } },
        Transition { from: "abierto"
            ParallelAnimation {
                NumberAnimation { target: e; property: "progreso"; duration: Tema.tiempo("cerrar_ventana") * 1.2
                                  easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("sale") }
                NumberAnimation { target: e; property: "luz"; duration: Tema.tiempo("cerrar_ventana") * 1.2
                                  easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("sale") }
            } }
    ]

    visible: progreso > 0.001 || luz > 0.001
    opacity: luz
    transform: [
        Scale {
            origin.x: e.origenX; origin.y: e.origenY
            xScale: e._f.escala_min + (1 - e._f.escala_min) * e.progreso
            yScale: xScale
        },
        Translate { y: e._f.desplazamiento * (1 - e.progreso) }
    ]
}
