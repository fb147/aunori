// SPDX-License-Identifier: GPL-3.0-or-later
// El campo de la contraseña del bloqueo (04 §6.3). Cada letra es un punto que llega con el rebote medido;
// mientras se comprueba, una onda los recorre. A la izquierda el ojo y a la derecha enviar, solo con algo escrito.
// No se puede pegar: con el ojo abierto, cualquiera vería lo último que copiaste.
import QtQuick
import qs.comun

Item {
    id: c
    required property var clave
    property bool visto: false                   // el ojo
    signal tecla()                               // se escribe desde esta pantalla
    readonly property bool hay: clave.texto !== ""
    readonly property bool ocupada: clave.estado === "comprobando" || clave.estado === "bien"
    readonly property bool mal: clave.estado === "mal" || clave.estado === "averia"
    readonly property int caben: Math.max(4, Math.floor((width - 108) / 14))
    implicitWidth: 336; implicitHeight: 52

    function enfocar() { entrada.forceActiveFocus() }
    function escribir(t) { enfocar(); if (!ocupada) entrada.insert(entrada.length, t) }

    Rectangle {
        anchors.fill: parent; radius: height / 2
        color: Tema.alfa(Tema.mezcla(Tema.boton, Tema.fondo, 0.45), 0.78)
        border.width: 1.5
        border.color: c.mal ? Tema.error : c.clave.estado === "espera" ? Tema.aviso
                    : Tema.alfa(c.hay || c.ocupada ? Tema.acento : Tema.bordeVidrio, c.hay || c.ocupada ? 0.80 : 0.26)
        Behavior on border.color { MovColor { clave: "hover" } }
        Rectangle { x: 26; y: 1.5; width: parent.width - 52; height: 1; color: Tema.alfa(Tema.sombra, 0.20) }   // hundido
    }

    // Lo que recibe las teclas: no se ve, lo dibujan los puntos
    TextInput {
        id: entrada
        anchors.fill: parent; opacity: 0
        focus: true
        echoMode: TextInput.NoEcho
        inputMethodHints: Qt.ImhSensitiveData | Qt.ImhHiddenText | Qt.ImhNoPredictiveText | Qt.ImhNoAutoUppercase
        selectByMouse: false
        maximumLength: 256
        readOnly: c.ocupada
        onTextChanged: if (c.clave.texto !== text) c.clave.texto = text
        onAccepted: c.clave.enviar()
        Keys.priority: Keys.BeforeItem
        Keys.onPressed: ev => {
            c.clave.despertar()
            if (ev.isAutoRepeat && c.clave.recien) { ev.accepted = true; return }     // sostenida para despertar
            c.tecla()
            if (ev.key === Qt.Key_CapsLock) { Teclado.releer(); return }
            if (ev.matches(StandardKey.Paste)) { ev.accepted = true; return }
            const borra = (ev.modifiers & Qt.ControlModifier) && (ev.key === Qt.Key_U || ev.key === Qt.Key_Backspace)
            if (ev.key === Qt.Key_Escape || borra) { c.clave.texto = ""; ev.accepted = true }
        }
        Keys.onReleased: ev => { if (ev.key === Qt.Key_CapsLock) Teclado.releer() }   // al quitarla, xkb la suelta al levantar
    }
    Connections {
        target: c.clave
        function onTextoChanged() {
            if (entrada.text !== c.clave.texto) entrada.text = c.clave.texto
            if (!c.hay) c.visto = false
            const n = Math.min(c.clave.texto.length, c.caben)
            while (puntos.count > n) puntos.remove(puntos.count - 1)
            while (puntos.count < n) puntos.append({})
        }
    }
    MouseArea { anchors.fill: parent; cursorShape: Qt.IBeamCursor; onPressed: c.enfocar() }

    Texto {
        anchors.centerIn: parent
        width: parent.width - 40; horizontalAlignment: Text.AlignHCenter; elide: Text.ElideRight
        text: Idioma.t("Escribe tu contraseña"); estilo: "control"; color: Tema.textoSecundario
        opacity: c.hay || c.ocupada ? 0 : 1
        Behavior on opacity { Mov { clave: "hover" } }
    }
    property real onda: 0
    NumberAnimation on onda {
        running: c.clave.estado === "comprobando" && !Tema.reducido
        from: 0; to: 1; loops: Animation.Infinite; duration: Tema.tiempo("onda_larga")
        onStopped: c.onda = 0
    }
    Row {
        anchors.centerIn: parent; spacing: 6
        opacity: c.visto ? 0 : 1
        Behavior on opacity { Mov { clave: "hover" } }
        Repeater {
            model: ListModel { id: puntos }
            Rectangle {
                id: punto
                required property int index
                // la cresta de la onda pasa por cada punto a su hora
                readonly property real d: Math.abs(((c.onda * 1.5 - 0.25) - index / Math.max(1, puntos.count - 1)))
                width: 8; height: 8; radius: 4
                color: Tema.textoFuerte
                opacity: c.clave.estado === "comprobando" && !Tema.reducido ? 0.35 + 0.65 * Math.max(0, 1 - d * 4) : 1
                scale: 0
                Component.onCompleted: llega.start()
                NumberAnimation { id: llega; target: punto; property: "scale"; to: 1; duration: Tema.tiempo("golpe"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("rebote") }
            }
        }
    }
    Texto {   // con el ojo abierto
        anchors.centerIn: parent
        width: parent.width - 108; horizontalAlignment: Text.AlignHCenter; elide: Text.ElideLeft
        text: c.visto ? c.clave.texto : ""; estilo: "control"; color: Tema.textoFuerte
        opacity: c.visto ? 1 : 0
        Behavior on opacity { Mov { clave: "hover" } }
    }

    component Redondo: Item {
        id: r
        property string icono
        property bool lleno: false
        signal pulsado()
        width: 38; height: 38; y: 7
        opacity: c.hay && !c.ocupada ? 1 : 0
        visible: opacity > 0.01
        Behavior on opacity { Mov { clave: "hover" } }
        Item {
            anchors.fill: parent
            Toque { pulsado: zona.pressed; hundir: 0.90 }
            Relleno { anchors.fill: parent; visible: r.lleno; desde: Tema.acento; hasta: Tema.acento2; borde: Tema.alfa(Tema.tinte, 0.30); grosor: 1 }
            Rectangle { anchors.fill: parent; radius: width / 2
                        color: Tema.alfa(Tema.tinte, zona.containsMouse ? 0.14 : 0); Behavior on color { MovColor { clave: "hover" } } }
            Icono { anchors.centerIn: parent; nombre: r.icono; lado: 18; color: r.lleno ? Tema.sobreAcento : zona.containsMouse ? Tema.textoFuerte : Tema.textoSecundario }
        }
        MouseArea { id: zona; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: { r.pulsado(); c.enfocar() } }
    }
    Redondo { x: 7; icono: c.visto ? "ojo-cerrado" : "ojo"; onPulsado: c.visto = !c.visto }
    Redondo { x: parent.width - 45; icono: "adelante"; lleno: true; onPulsado: c.clave.enviar() }
}
