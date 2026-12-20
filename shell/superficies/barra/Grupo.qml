// SPDX-License-Identifier: GPL-3.0-or-later
// Un grupo de la barra (05 §2.1). Inactivo: sigla (o casa) sobre vidrio. Activo: cápsula de
// acento → acento2 con sus escritorios 1 2 3… y un «+»; una gota marca el actual y se desliza
// en el sentido del mapa con el tiempo «escritorio» y la curva «entra» (04 §4.2).
import QtQuick
import Quickshell
import Quickshell.Widgets
import qs.comun

Item {
    id: g
    property bool inicio: false
    property string sigla
    property var escritorios: []
    property var apps: []              // por escritorio, las clases de sus ventanas (hasta 3)
    function appsDe(i) { const l = (g.apps || [])[i]; return (l && l.length) ? Array.from(l) : [] }   // vacío llega como {}
    function iconoDe(clase) { const e = Estado.entrada(clase); return Quickshell.iconPath(e ? e.icon : clase.toLowerCase(), "application-x-executable") }
    property bool activo: false
    property int actual: 0
    property int compacto: 0           // 0 sigla · 1 sigla corta · 2 punto (solo inactivos)
    // Inmersión (06 §6.2): dentro de un elemento, la cápsula toma su color mezclado con el acento
    property color c1: Tema.acento
    property color c2: Tema.acento2
    // Inicio y Libre: un gris claro del paisaje en vez de color
    property bool neutro: false
    // Libre (neutro): gris medio con un toque del tema; antes casi blanco y deslumbraba
    readonly property color k1: neutro ? Tema.mezcla(Tema.textoSecundario, Tema.acento, 0.12) : c1
    readonly property color k2: neutro ? Tema.mezcla(Tema.textoSecundario, Tema.tinte, 0.30) : c2
    Behavior on c1 { MovColor { clave: "entorno" } }
    Behavior on c2 { MovColor { clave: "entorno" } }
    property real _pulsoEscala: 1
    scale: (zona.pressed ? 0.95 : (zona.containsMouse && !g.activo ? 1.03 : 1)) * _pulsoEscala
    Behavior on scale { Mov { clave: zona.pressed ? "pulsar" : "hover" } }
    SequentialAnimation {
        id: latidoGrupo
        NumberAnimation { target: g; property: "_pulsoEscala"; to: 1.038; duration: Tema.tiempo("golpe"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
        NumberAnimation { target: g; property: "_pulsoEscala"; to: 1.0; duration: Tema.tiempo("golpe_vuelve"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
    }
    signal ir()
    signal escritorio(int n)
    signal nuevo()
    signal menuPedido()
    activeFocusOnTab: true
    Keys.onReturnPressed: g.ir()
    Keys.onSpacePressed: g.ir()
    AnilloFoco { mostrar: g.activeFocus }

    readonly property bool conNumeros: activo && !inicio
    readonly property real anchoBase: inicio ? 34 : (compacto === 2 && !activo ? 20 : etiqueta.implicitWidth + 22)
    implicitHeight: 30
    implicitWidth: conNumeros ? anchoBase - 6 + numeros.implicitWidth + 8 : anchoBase
    Behavior on implicitWidth { NumberAnimation { duration: Tema.tiempo("escritorio"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") } }

    // cápsula: degradado de acento si está activo; vidrio tenue si no
    onActivoChanged: if (activo && Tema.conEfectos && !Tema.reducido) { ondaGrupoAnim.restart(); latidoGrupo.restart() }
    Rectangle {
        anchors.fill: parent
        radius: height / 2
        clip: true
        opacity: g.activo ? 1 : 0
        visible: opacity > 0.01
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop { position: 0; color: g.k1 }
            GradientStop { position: 1; color: g.k2 }
        }
        Behavior on opacity { Mov { clave: "escritorio"; curvaNombre: "entra" } }
        // filo de luz arriba (03 §5.1)
        Rectangle {
            anchors { left: parent.left; right: parent.right; top: parent.top; margins: 1 }
            height: parent.height / 2; radius: height
            gradient: Gradient {
                GradientStop { position: 0; color: Tema.alfa(Tema.blanco, 0.28 * Tema.luz) }
                GradientStop { position: 1; color: Tema.alfa(Tema.blanco, 0) }
            }
        }
        // una sola onda radial tranquila que nace desde el centro al activar el grupo
        Rectangle {
            id: ondaGrupo
            anchors.centerIn: parent
            width: Math.max(parent.width, 60); height: width; radius: width / 2
            color: Tema.alfa(Tema.blanco, 0.22 * Tema.luz)
            border.width: 1.5; border.color: Tema.alfa(Tema.blanco, 0.55 * Tema.luz)
            opacity: 0; visible: opacity > 0.01
        }
        ParallelAnimation {
            id: ondaGrupoAnim
            NumberAnimation { target: ondaGrupo; property: "scale"; from: 0.25; to: 1.35; duration: Tema.tiempo("onda"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
            NumberAnimation { target: ondaGrupo; property: "opacity"; from: 0.85; to: 0; duration: Tema.tiempo("onda"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
        }
    }
    Rectangle {
        anchors.fill: parent
        radius: height / 2
        opacity: g.activo ? 0 : 1
        visible: opacity > 0.01
        Behavior on opacity { Mov { clave: "escritorio"; curvaNombre: "entra" } }
        // inactivo: su color, pálido; al pasar el puntero, un poco más
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop { position: 0; color: Tema.alfa(g.k1, zona.containsMouse ? 0.62 : 0.46)
                           Behavior on color { MovColor { clave: "hover" } } }
            GradientStop { position: 1; color: Tema.alfa(g.k2, zona.containsMouse ? 0.50 : 0.34)
                           Behavior on color { MovColor { clave: "hover" } } }
        }
        border.width: 1; border.color: Tema.alfa(g.k1, zona.containsMouse ? 0.85 : 0.65)
        Behavior on border.color { MovColor { clave: "hover" } }
    }

    MouseArea { id: zona; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                acceptedButtons: Qt.LeftButton | Qt.RightButton
                onClicked: ev => ev.button === Qt.RightButton ? g.menuPedido() : g.ir() }

    Item {
        id: etiqueta
        x: g.inicio ? (g.anchoBase - width) / 2 : 11
        anchors.verticalCenter: parent.verticalCenter
        implicitWidth: g.inicio ? 18 : (g.compacto === 2 && !g.activo ? 6
                       : texto.implicitWidth + (todas.visible ? todas.implicitWidth + 5 : 0))
        width: implicitWidth; height: 18
        Icono { visible: g.inicio; nombre: "casa"; lado: 18; color: g.activo ? Tema.sobreAcento : Tema.textoFuerte }
        Texto {
            id: texto
            visible: !g.inicio && !(g.compacto === 2 && !g.activo)
            anchors.verticalCenter: parent.verticalCenter
            text: g.compacto === 1 && !g.activo ? g.sigla.slice(0, 2) : g.sigla
            estilo: "control"; font.weight: 600
            color: g.activo ? Tema.sobreAcento : Tema.textoFuerte
        }
        Row {   // inactivo: las apps abiertas del grupo, junto a su sigla
            id: todas
            readonly property var clases: { const v = []; (g.apps || []).forEach((l, i) => g.appsDe(i).forEach(c => { if (v.indexOf(c) < 0 && v.length < 3) v.push(c) })); return v }
            visible: !g.activo && !g.inicio && g.compacto === 0 && clases.length > 0
            x: texto.implicitWidth + 5
            anchors.verticalCenter: parent.verticalCenter
            spacing: -3
            Repeater {
                model: todas.clases
                IconoImagen { required property string modelData; width: 16; height: 16; source: g.iconoDe(modelData) }
            }
        }
        Rectangle {
            visible: g.compacto === 2 && !g.activo && !g.inicio
            anchors.centerIn: parent; width: 6; height: 6; radius: 3; color: g.k1
        }
    }

    Row {
        id: numeros
        visible: opacity > 0.01
        opacity: g.conNumeros ? 1 : 0
        x: g.anchoBase - 6
        anchors.verticalCenter: parent.verticalCenter
        spacing: 2
        Behavior on opacity { Mov { clave: "escritorio"; curvaNombre: "entra" } }

        Item {
            width: fila.width; height: 24
            // la gota: se desliza al escritorio actual
            Rectangle {
                id: gota
                readonly property int i: Math.max(0, g.escritorios.indexOf(g.actual))
                readonly property Item casilla: rep.count > i ? rep.itemAt(i) : null
                width: casilla ? casilla.width : 24; height: 24; radius: 12
                x: casilla ? casilla.x : 0
                Behavior on width { NumberAnimation { duration: Tema.tiempo("escritorio"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") } }
                color: Tema.alfa(Tema.sobreAcento, 0.22)
                border.width: 1; border.color: Tema.alfa(Tema.sobreAcento, 0.35)
                Behavior on x { NumberAnimation { duration: Tema.tiempo("escritorio"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") } }
                Rectangle {
                    x: 8; y: 1; width: Math.max(0, parent.width - 16); height: 1
                    gradient: Gradient { orientation: Gradient.Horizontal
                        GradientStop { position: 0; color: "transparent" }
                        GradientStop { position: 0.5; color: Tema.alfa(Tema.blanco, 0.40 * Tema.luz) }
                        GradientStop { position: 1; color: "transparent" } }
                }
            }
            Row {
                id: fila
                spacing: 2
                Repeater {
                    id: rep
                    model: g.escritorios
                    Item {
                        id: casilla
                        required property int modelData
                        required property int index
                        readonly property var clases: g.appsDe(index)
                        width: Math.max(24, contenido.implicitWidth + 14); height: 24
                        Behavior on width { NumberAnimation { duration: Tema.tiempo("escritorio"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") } }
                        Row {
                            id: contenido
                            anchors.centerIn: parent
                            spacing: 4
                            Icono { visible: casilla.modelData === 0; anchors.verticalCenter: parent.verticalCenter   // su Inicio
                                    nombre: "casa"; lado: 15; color: Tema.sobreAcento }
                            Texto { visible: casilla.modelData !== 0; anchors.verticalCenter: parent.verticalCenter; text: casilla.modelData; estilo: "control"; tabular: true
                                    font.weight: casilla.modelData === g.actual ? 700 : 500; color: Tema.sobreAcento }
                            Row {   // las apps de ese escritorio, un poco montadas como fichas
                                anchors.verticalCenter: parent.verticalCenter
                                spacing: -3
                                Repeater {
                                    model: casilla.clases
                                    IconoImagen {
                                        required property string modelData
                                        width: 16; height: 16
                                        source: g.iconoDe(modelData)
                                    }
                                }
                            }
                        }
                        scale: cz.pressed ? 0.92 : (cz.containsMouse ? 1.04 : 1)
                        Behavior on scale { Mov { clave: cz.pressed ? "pulsar" : "hover" } }
                        MouseArea { id: cz; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: g.escritorio(casilla.modelData) }
                    }
                }
            }
        }
        Item {
            width: 22; height: 24
            visible: g.escritorios.filter(n => n > 0).length < 9
            scale: mas.pressed ? 0.90 : (mas.containsMouse ? 1.08 : 1)
            Behavior on scale { Mov { clave: mas.pressed ? "pulsar" : "hover" } }
            Texto { anchors.centerIn: parent; text: "+"; estilo: "control"; color: Tema.alfa(Tema.sobreAcento, mas.containsMouse ? 1 : 0.7) }
            MouseArea { id: mas; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: g.nuevo() }
        }
    }
}
