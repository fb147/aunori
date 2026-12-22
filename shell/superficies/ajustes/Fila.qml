// SPDX-License-Identifier: GPL-3.0-or-later
// Una fila de Ajustes (05 §16): título, detalle y su control a la derecha. Su error se dice aquí
// mismo, en rojo, con lo que hay que hacer; si el equipo no la soporta, «No disponible» y el motivo. Si lo que
// falta es un módulo de Aunori («modulo») o un programa («preparar»), trae su botón «Instalar…»; si está, pero
// parado («detenido»), «Encender».
// «clave» o «titulo» coinciden con aj.resaltada: al llegar, trae a la vista, enfoca su control y brilla 1.6 s.
// Si el control no cabe al lado del título (más de la mitad del ancho), la fila se apila: título
// arriba y control debajo, sin salirse de la tarjeta.
import QtQuick
import qs.comun
import qs.controles

Item {
    id: f
    property var aj: null
    property string clave                     // id de la fila (errores y búsqueda)
    property string titulo
    property string detalle
    property bool disponible: true
    property string motivo
    property string modulo                    // el módulo que la hace funcionar (10 §6), si falta
    property string preparar                  // o lo que hay que instalar y encender (sis preparar), si falta
    property bool detenido: false             // lo que falta ya está instalado: solo hay que encenderlo
    readonly property bool _falta: !disponible && (modulo !== "" || preparar !== "")
    default property alias control: lugar.data
    readonly property string error: aj && clave ? (aj.errores[clave] || "") : ""
    readonly property bool ocupada: aj && clave ? !!aj.ocupadas[clave] : false
    width: parent ? parent.width : 600
    readonly property real anchoControl: Math.max(120, f.width - 28)   // lo más ancho que puede ser su control (Segmentado lo usa)
    readonly property bool apilada: f.disponible && lugar.width > (f.width - 28) * 0.5   // sin control visible no deja hueco
    height: apilada ? textos.implicitHeight + lugar.height + 32 : Math.max(52, textos.implicitHeight + 20, f.disponible ? lugar.height + 20 : 0)

    readonly property bool _coincide: f.visible && !!f.aj && f.aj.resaltada !== ""
        && (f.aj.resaltada === f.titulo || Idioma.t(f.aj.resaltada) === f.titulo || (f.clave !== "" && f.aj.resaltada === f.clave))

    function _primerFoco(it) {
        if (!it || !it.visible || !it.enabled) return null
        if (it.activeFocusOnTab) return it
        const cs = it.children || []
        for (let i = 0; i < cs.length; i++) {
            const r = _primerFoco(cs[i])
            if (r) return r
        }
        return null
    }
    function _reiniciarControles(it) {
        if (!it) return
        if (typeof it.reiniciar === "function") it.reiniciar()
        const cs = it.children || []
        for (let i = 0; i < cs.length; i++) _reiniciarControles(cs[i])
    }
    Connections {
        target: f.aj
        ignoreUnknownSignals: true
        function onHecha(clave, ok) {
            if (!ok && f.clave !== "" && clave === f.clave) f._reiniciarControles(lugar)
        }
    }

    Timer {
        id: traer; interval: 80
        onTriggered: {
            if (!f.aj) return
            if (f.aj.mostrar) f.aj.mostrar(f)
            const c = f._primerFoco(lugar)
            if (f.disponible && c) c.forceActiveFocus(Qt.TabFocusReason)
            else f.forceActiveFocus(Qt.TabFocusReason)
        }
    }
    Rectangle {
        id: brillo
        anchors.fill: parent; radius: 14
        color: Tema.alfa(Tema.acento, 0.22)
        opacity: 0
        SequentialAnimation {
            running: f._coincide
            onRunningChanged: if (running) traer.restart()
            onStopped: { brillo.opacity = 0; if (f.aj && f._coincide) f.aj.resaltada = "" }
            NumberAnimation { target: brillo; property: "opacity"; to: 1; duration: Tema.tiempo("fila_resalta"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") }
            PauseAnimation { duration: Tema.espera("fila_queda") }
            NumberAnimation { target: brillo; property: "opacity"; to: 0; duration: Tema.tiempo("fila_resalta"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("sale") }
        }
    }
    Column {
        id: textos
        x: 14
        y: f.apilada ? 12 : (f.height - implicitHeight) / 2
        // sin control visible, el texto usa todo el ancho (en una ventana angosta el ancho quedaba
        // negativo y el texto no se partía: se salía por la derecha)
        width: f._falta ? parent.width - instala.width - 40 : f.apilada || !f.disponible ? parent.width - 28 : Math.max(80, parent.width - lugar.width - 40)
        spacing: 2
        Texto { width: parent.width; wrapMode: Text.WordWrap; text: f.titulo; estilo: "control"; color: Tema.textoFuerte
                opacity: f.disponible ? 1 : 0.55 }
        Texto { visible: text !== ""; width: parent.width; wrapMode: Text.WordWrap; estilo: "meta"; color: Tema.textoSecundario
                text: !f.disponible && f.modulo !== "" && !f.detenido ? Idioma.t("Falta su módulo: {motivo}", { motivo: f.motivo })
                    : !f.disponible ? Idioma.t("No disponible: {motivo}", { motivo: f.motivo }) : f.detalle }
        Texto { visible: f.error !== ""; width: parent.width; wrapMode: Text.WordWrap; estilo: "meta"; color: Tema.error; text: f.error }
    }
    Boton {
        id: instala
        visible: f._falta; mini: true; tipo: "secundario"; enabled: !f.ocupada
        texto: !f.detenido ? Idioma.t("Instalar…") : f.modulo !== "" ? Idioma.t("Encender") : Idioma.t("Encender…")
        x: f.width - width - 14; anchors.verticalCenter: parent.verticalCenter
        onPulsado: if (f.aj) f.aj.hacer(f.modulo === "" ? ["sis", "preparar", f.preparar] : ["sis", f.detenido ? "encender" : "modulo", f.modulo], f.clave)
    }
    Item {
        id: lugar
        x: f.apilada ? 14 : f.width - width - 14
        y: f.apilada ? textos.y + textos.implicitHeight + 10 : (f.height - height) / 2
        width: childrenRect.width; height: childrenRect.height
        visible: f.disponible
        opacity: f.ocupada ? 0.5 : 1
        enabled: !f.ocupada
    }
}
