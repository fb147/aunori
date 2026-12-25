// SPDX-License-Identifier: GPL-3.0-or-later
// Lo que lleva la barra (05 §2): izquierda, dónde estoy; centro, la isla; derecha, cómo está el equipo.
// La isla va siempre en el centro exacto. Si a un lado no le cabe todo, aquí se reparte (05 §2.5): se
// prueba la isla en cada uno de sus tamaños, se ve con qué detalle cabe cada lado y se queda la
// combinación que pierde menos. Nada se encima: lo que no cabe ni así va en un menú, no desaparece.
import QtQuick
import Quickshell
import qs.comun
import qs.controles

Vidrio {
    id: capsula
    property var ventana
    property string pantalla
    property var mapa: ({ lugar: { tipo: "inicio" }, grupos: [] })
    property alias izquierda: izquierda
    property alias isla: isla
    property alias derecha: derecha
    function primero() { izquierda.primero() }
    radio: 20
    flotante: true; sombraCorta: true
    // un poco más transparente que el vidrio de fábrica: los colores de los grupos resaltan
    alfa: Tema.alfaBarra

    // entrada a la sesión (04 §6.4): 12 px desde su borde, en 480 ms, a partir de los 200 ms
    transform: Translate { id: entrada; y: -12 }
    SequentialAnimation {
        running: true
        PauseAnimation { duration: Tema.tiempo("entrada_pausa") }
        NumberAnimation { target: entrada; property: "y"; to: 0; duration: Tema.tiempo("entrada_piezas"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") }
    }

    readonly property var reparto: {
        let mejor = { costo: Infinity, isla: 0, izquierda: 0, derecha: 0, lado: 0 }
        isla.anchos.forEach((w, i) => {
            const lado = (capsula.width - w) / 2 - Medidas.aire
            const iz = Medidas.nivel(izquierda.anchos, lado - izquierda.anchors.leftMargin)
            // en Modo simple, la derecha va siempre en lo mínimo: lo demás, en «Más»
            const de = Tema.simple ? derecha.anchos.length - 1 : Medidas.nivel(derecha.anchos, lado - derecha.anchors.rightMargin)
            // si ni en su último nivel cabe la derecha, que ceda la isla
            const sobra = Math.max(0, derecha.anchos[de] - lado + derecha.anchors.rightMargin)
            const costo = Medidas.isla[i].costo + Medidas.izquierda[iz].costo + Medidas.derecha[de].costo + sobra
            if (costo < mejor.costo) mejor = { costo: costo, isla: i, izquierda: iz, derecha: de, lado: lado }
        })
        return mejor
    }

    // Deslizar con dos dedos sobre la barra, como en el teléfono: hacia abajo abre lo de esa zona
    // (entornos a la izquierda, calendario en la isla, Centro de control a la derecha); hacia arriba cierra
    WheelHandler {
        target: null
        acceptedDevices: PointerDevice.TouchPad | PointerDevice.Mouse
        property real suma: 0
        property double ultimo: 0
        onWheel: ev => {
            // hacia dónde se movieron los dedos, con desplazamiento natural o no
            const dedos = ev.inverted ? ev.angleDelta.y : -ev.angleDelta.y
            suma += dedos
            if (Math.abs(suma) < 90 || Date.now() - ultimo < 450) return
            ultimo = Date.now()
            const abajo = suma > 0
            suma = 0
            const x = ev.x / capsula.width
            if (!abajo) { Estado.selector = ""; Estado.panel = null; return }
            const abierto = n => Estado.panel && Estado.panel.nombre === n && Estado.panel.pantalla === capsula.pantalla
            if (x < 0.35) { Estado._cerrarOtros("selector"); Estado.selector = capsula.pantalla }
            else if (x > 0.65) { if (!abierto("centro")) Estado.abrirPanel("centro") }
            else if (!abierto("calendario")) Estado.abrirPanel("calendario")
        }
    }
    Izquierda {
        id: izquierda
        anchors { left: parent.left; leftMargin: 6; verticalCenter: parent.verticalCenter }
        mapa: capsula.mapa
        pantalla: capsula.pantalla
        nivel: capsula.reparto.izquierda
        lugarLibre: capsula.reparto.lado - 6
    }
    Marca { clave: "entornos"; objetivo: izquierda; pantalla: capsula.pantalla }
    Pista {   // la primera vez en Libre
        clave: "libre"; cerca: izquierda; lado: "derecha"
        cuando: (capsula.mapa.lugar || {}).tipo === "libre" && capsula.pantalla === Estado.pantallaFoco
        titulo: Idioma.t("Libre: lo que no es de ningún elemento")
        texto: Idioma.t("Siempre al final de la barra («Li»). Ventanas sueltas, sin grupo: vienes con Super + Ctrl + → desde el último escritorio o con un clic. Super + 0 te devuelve a Inicio.")
    }
    Isla {
        id: isla
        anchors.centerIn: parent
        pantalla: capsula.pantalla
        nivel: capsula.reparto.isla
        Marca { clave: "isla"; pantalla: capsula.pantalla }
    }
    Derecha {
        id: derecha
        anchors { right: parent.right; rightMargin: 8; verticalCenter: parent.verticalCenter }
        ventana: capsula.ventana
        nivel: capsula.reparto.derecha
    }
}
