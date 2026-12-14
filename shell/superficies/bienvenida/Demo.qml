// SPDX-License-Identifier: GPL-3.0-or-later
// Animación de un paso del recorrido: una escena en miniatura de lo que pasa, con las
// teclas que lo hacen. Solo corre la del paso a la vista; con movimiento reducido o efectos «ninguno»
// queda quieta en su último cuadro.
import QtQuick
import qs.comun

Item {
    id: d
    property string tipo: ""
    property bool corre: true
    readonly property bool mueve: corre && !Tema.reducido && Tema.nivel !== "ninguno"
    implicitHeight: Math.round(128 * Math.max(1, Tema.escalaTexto * 0.92))
    clip: true

    Rectangle {   // el escenario: vidrio hundido
        anchors.fill: parent; radius: 18
        color: Tema.alfa(Tema.fondo, 0.45)
        border.width: 1; border.color: Tema.alfa(Tema.bordeVidrio, 0.18)
    }

    // ── piezas ──
    component Tecla: Rectangle {
        id: t
        property string texto
        property bool pulsada: false
        width: Math.max(30, et.implicitWidth + 16); height: 26; radius: 8
        color: pulsada ? Tema.acento : Tema.alfa(Tema.tinte, 0.12)
        border.width: 1; border.color: Tema.alfa(Tema.tinte, 0.28)
        scale: pulsada ? 0.92 : 1
        Behavior on scale { NumberAnimation { duration: 120 } }
        Behavior on color { ColorAnimation { duration: 120 } }
        Texto { id: et; anchors.centerIn: parent; text: t.texto; estilo: "meta"; font.weight: 700
                color: t.pulsada ? Tema.sobreAcento : Tema.textoFuerte }
    }
    component Pastilla: Rectangle {
        id: pa
        property alias texto: tx.text
        property bool activa: false
        height: 24; width: tx.implicitWidth + 20; radius: 12
        gradient: Gradient { orientation: Gradient.Horizontal
            GradientStop { position: 0; color: pa.activa ? Tema.acento : Tema.alfa(Tema.tinte, 0.10) }
            GradientStop { position: 1; color: pa.activa ? Tema.acento2 : Tema.alfa(Tema.tinte, 0.10) } }
        Texto { id: tx; anchors.centerIn: parent; estilo: "meta"; font.weight: 600; color: pa.activa ? Tema.sobreAcento : Tema.textoFuerte }
    }
    component Puntero: Rectangle {   // un puntero que señala y hace clic (onda)
        id: pu
        property bool clic: false
        width: 14; height: 14; radius: 7; z: 10
        color: Tema.textoVivo; border.width: 2; border.color: Tema.fondo
        Rectangle { anchors.centerIn: parent; width: pu.clic ? 34 : 14; height: width; radius: width / 2
                    color: "transparent"; border.width: 2; border.color: Tema.alfa(Tema.acento2, pu.clic ? 0 : 0.8)
                    Behavior on width { NumberAnimation { duration: pu.clic ? 420 : 0 } }
                    Behavior on border.color { ColorAnimation { duration: pu.clic ? 420 : 0 } } }
    }

    Loader {
        anchors.fill: parent
        sourceComponent: ({ entornos: cEntornos, escritorios: cEscritorios, lateral: cLateral, muelle: cMuelle, mover: cMover,
                            isla: cIsla, centro: cCentro, rendimiento: cRendimiento, editar: cEditar, inicio: cInicio })[d.tipo] || null
    }

    // Entornos: el nombre cambia hacia arriba o abajo con Super + ↑/↓
    Component { id: cEntornos; Item {
        property int i: 0
        readonly property var nombres: [Idioma.t("Personal"), Idioma.t("Escuela"), Idioma.t("Trabajo")]
        Item { x: 24; y: 30; width: 150; height: 68; clip: true
            property real contentY: 0       // es un carrusel: el corte en el borde es el efecto
            Column { y: -i * 34 + 17; spacing: 10
                Behavior on y { NumberAnimation { duration: 420; easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") } }
                Repeater { model: nombres; Pastilla { required property string modelData; required property int index; texto: modelData; activa: index === i } } } }
        Row { x: 180; y: 50; spacing: 6; Tecla { texto: "Super"; pulsada: ab.pulsada || ar.pulsada } Tecla { texto: "Ctrl"; pulsada: ab.pulsada || ar.pulsada } Tecla { id: ar; texto: "↑" } Tecla { id: ab; texto: "↓" } }
        SequentialAnimation { running: d.mueve; loops: Animation.Infinite
            PauseAnimation { duration: 700 }
            ScriptAction { script: ab.pulsada = true } PauseAnimation { duration: 160 } ScriptAction { script: { ab.pulsada = false; i = (i + 1) % 3 } }
            PauseAnimation { duration: 1100 } }
    } }

    // Escritorios: la gota recorre Inicio, el grupo de una materia y Libre con Super + Alt + ←/→
    // (Super + Ctrl + ←/→ solo pasa entre los escritorios de un grupo; desde Inicio no hace nada)
    Component { id: cEscritorios; Item {
        property int i: 0
        Row { id: barra; x: 22; y: 16; spacing: 6
            Pastilla { texto: "⌂"; activa: i === 0 } Pastilla { texto: "ALG  1  2"; activa: i === 1 } Pastilla { texto: "Li  1"; activa: i === 2 } }
        Texto { x: 22; y: barra.y + barra.height + 8; width: parent.width - 44; wrapMode: Text.WordWrap; maximumLineCount: 2; elide: Text.ElideRight; estilo: "meta"; color: Tema.textoSecundario
                text: [Idioma.t("Inicio: tu portada, sin ventanas"), Idioma.t("Una materia: su Inicio y sus escritorios"), Idioma.t("Libre: lo de ningún elemento, siempre a la mano")][i] }
        Row { x: 22; anchors.bottom: parent.bottom; anchors.bottomMargin: 10; spacing: 6; Tecla { texto: "Super"; pulsada: de.pulsada } Tecla { texto: "Alt"; pulsada: de.pulsada } Tecla { texto: "←" } Tecla { id: de; texto: "→" } }
        SequentialAnimation { running: d.mueve; loops: Animation.Infinite
            PauseAnimation { duration: 900 }
            ScriptAction { script: de.pulsada = true } PauseAnimation { duration: 150 } ScriptAction { script: { de.pulsada = false; i = (i + 1) % 3 } } }
    } }

    // Barra lateral: el puntero se acerca, se despliega con los nombres y un clic abre la materia
    Component { id: cLateral; Item {
        property bool abierta: false
        property bool grupo: false
        readonly property real anchoAbierto: Math.min(parent.width - 140, Math.round(156 * Tema.escalaTexto))
        Rectangle { id: col; x: 14; y: 12; height: parent.height - 24; radius: 16; width: abierta ? anchoAbierto : 40
            Behavior on width { NumberAnimation { duration: 320; easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") } }
            color: Tema.alfa(Tema.vidrioElevado, 0.9); border.width: 1; border.color: Tema.alfa(Tema.bordeVidrio, 0.3); clip: true
            Column { x: 6; anchors.verticalCenter: parent.verticalCenter; spacing: 6
                Repeater { model: [["ALG", Idioma.t("Álgebra"), Tema.acento], ["FIS", Idioma.t("Física"), Tema.enlace], ["PRO", Idioma.t("Programación"), Tema.exito]]
                    Row { required property var modelData; spacing: 8
                        Rectangle { width: 28; height: 26; radius: 9; color: modelData[2]
                                    Texto { anchors.centerIn: parent; width: parent.width - 4; horizontalAlignment: Text.AlignHCenter; fontSizeMode: Text.Fit; minimumPointSize: 5
                                            text: modelData[0]; estilo: "meta"; font.weight: 700; color: Tema.blanco } }   // con texto grande se achica, no se sale
                        Texto { anchors.verticalCenter: parent.verticalCenter; width: Math.max(40, anchoAbierto - 48); elide: Text.ElideRight
                                text: modelData[1]; estilo: "meta"; color: Tema.textoFuerte; opacity: abierta ? 1 : 0
                                Behavior on opacity { NumberAnimation { duration: 200 } } } } } } }
        Rectangle { anchors.right: parent.right; anchors.rightMargin: 14; y: 16; width: Math.max(106, parent.width - anchoAbierto - 38); height: parent.height - 32; radius: 10; opacity: grupo ? 1 : 0; scale: grupo ? 1 : 0.9
            Behavior on opacity { NumberAnimation { duration: 300 } } Behavior on scale { NumberAnimation { duration: 300; easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") } }
            color: Tema.alfa(Tema.ventana, 0.95); border.width: 2; border.color: Tema.acento
            Texto { anchors.centerIn: parent; width: parent.width - 12; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap; text: Idioma.t("Grupo de Álgebra"); estilo: "meta"; color: Tema.textoFuerte } }
        Puntero { id: pp; x: 120; y: 100 }
        SequentialAnimation { running: d.mueve; loops: Animation.Infinite
            ScriptAction { script: { abierta = false; grupo = false; pp.x = 150; pp.y = 64 } }
            NumberAnimation { target: pp; property: "x"; to: 28; duration: 700; easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") }
            ScriptAction { script: abierta = true } PauseAnimation { duration: 700 }
            NumberAnimation { target: pp; property: "y"; to: 24; duration: 300 }
            ScriptAction { script: pp.clic = true } PauseAnimation { duration: 200 } ScriptAction { script: { pp.clic = false; grupo = true } }
            PauseAnimation { duration: 1500 } }
    } }

    // Muelle: la lupa recorre los íconos y uno se abre (su punto)
    Component { id: cMuelle; Item {
        id: mu
        property real px: -100
        property int abierto: -1
        Rectangle { anchors.horizontalCenter: parent.horizontalCenter; y: 58; width: fila.width + 24; height: 50; radius: 18
                    color: Tema.alfa(Tema.vidrioElevado, 0.9); border.width: 1; border.color: Tema.alfa(Tema.bordeVidrio, 0.3) }
        Row { id: fila; anchors.horizontalCenter: parent.horizontalCenter; y: 64; spacing: 8
            Repeater { model: [Tema.acento, Tema.enlace, Tema.exito, Tema.aviso, Tema.acento2]
                Item { required property color modelData; required property int index; width: 34; height: 34
                    readonly property real cerca: Math.max(0, 1 - Math.abs(px - (index * 42 + 17)) / 70)
                    Rectangle { anchors.bottom: parent.bottom; anchors.horizontalCenter: parent.horizontalCenter
                                width: 34 * (1 + 0.38 * cerca); height: width; radius: width * 0.28; color: modelData
                                Behavior on width { NumberAnimation { duration: 120 } } }
                    Rectangle { visible: abierto === index; anchors.horizontalCenter: parent.horizontalCenter; y: 38; width: 5; height: 5; radius: 2.5; color: Tema.textoFuerte } } } }
        Texto { x: 20; y: 14; width: parent.width - 40; elide: Text.ElideRight; estilo: "meta"; color: Tema.textoSecundario; text: abierto >= 0 ? Idioma.t("Clic: la abre aquí (o te lleva a su ventana)") : Idioma.t("Las apps de este entorno") }
        SequentialAnimation { running: d.mueve; loops: Animation.Infinite
            ScriptAction { script: abierto = -1 }
            NumberAnimation { target: mu; property: "px"; from: -40; to: 210; duration: 1800; easing.type: Easing.InOutQuad }
            NumberAnimation { target: mu; property: "px"; to: 101; duration: 700; easing.type: Easing.InOutQuad }
            ScriptAction { script: abierto = 2 } PauseAnimation { duration: 1400 }
            NumberAnimation { target: mu; property: "px"; to: -100; duration: 400 } }
    } }

    // Mover ventanas: la ventana pasa al escritorio de al lado con Super + Shift + →
    Component { id: cMover; Item {
        property int en: 0
        Repeater { model: 2
            Rectangle { required property int index; x: 20 + index * 150; y: 14; width: 136; height: 74; radius: 10
                        color: Tema.alfa(Tema.tinte, 0.05); border.width: 1; border.color: Tema.alfa(Tema.tinte, index === en ? 0.5 : 0.15)
                        Texto { x: 8; y: 4; text: Idioma.t("Escritorio {n}", { n: index + 1 }); estilo: "meta"; color: Tema.textoSecundario } } }
        Rectangle { y: 34; width: 100; height: 48; radius: 8; x: 38 + en * 150
            Behavior on x { NumberAnimation { duration: 450; easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") } }
            color: Tema.alfa(Tema.ventana, 0.95); border.width: 2; border.color: Tema.acento }
        Row { x: 20; y: 96; spacing: 6; Tecla { texto: "Super"; pulsada: fl.pulsada } Tecla { texto: "Shift"; pulsada: fl.pulsada } Tecla { id: fl; texto: en === 0 ? "→" : "←" } }
        SequentialAnimation { running: d.mueve; loops: Animation.Infinite
            PauseAnimation { duration: 900 }
            ScriptAction { script: fl.pulsada = true } PauseAnimation { duration: 160 } ScriptAction { script: { fl.pulsada = false; en = 1 - en } }
            PauseAnimation { duration: 900 } }
    } }

    // La isla: la hora se abre en el calendario
    Component { id: cIsla; Item {
        property bool abre: false
        Rectangle { anchors.horizontalCenter: parent.horizontalCenter; y: 12; radius: abre ? 16 : 13
            width: abre ? 210 : 70; height: abre ? 104 : 26
            Behavior on width { NumberAnimation { duration: 380; easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") } }
            Behavior on height { NumberAnimation { duration: 380; easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") } }
            color: Tema.isla; border.width: 1; border.color: Tema.alfa(Tema.bordeVidrio, 0.35); clip: true
            Texto { anchors.horizontalCenter: parent.horizontalCenter; y: 5; text: "10:00"; estilo: "meta"; font.weight: 700; color: Tema.textoVivo }
            Grid { anchors.horizontalCenter: parent.horizontalCenter; y: 32; columns: 7; spacing: 6; opacity: abre ? 1 : 0
                Behavior on opacity { NumberAnimation { duration: 250 } }
                Repeater { model: 21; Rectangle { required property int index; width: 18; height: 16; radius: 5
                    color: index === 9 ? Tema.acento : Tema.alfa(Tema.tinte, 0.10) } } } }
        SequentialAnimation { running: d.mueve; loops: Animation.Infinite
            PauseAnimation { duration: 1000 } ScriptAction { script: abre = true } PauseAnimation { duration: 1800 } ScriptAction { script: abre = false } }
    } }

    // Centro de control: los mosaicos se encienden y el brillo sube
    Component { id: cCentro; Item {
        id: ce
        property int prendidos: 0
        property real nivel: 0.3
        Grid { x: 24; y: 16; columns: 2; spacing: 8
            Repeater { model: ["Wi-Fi", "Bluetooth", Idioma.t("No molestar"), Idioma.t("No dormir")]
                Rectangle { required property string modelData; required property int index; width: 130; height: 32; radius: 12
                    color: (ce.prendidos >> index) & 1 ? Tema.acento : Tema.alfa(Tema.tinte, 0.10)
                    Behavior on color { ColorAnimation { duration: 220 } }
                    Texto { anchors.centerIn: parent; text: modelData; estilo: "meta"; font.weight: 600; color: (ce.prendidos >> index) & 1 ? Tema.sobreAcento : Tema.textoFuerte } } } }
        Rectangle { x: 24; y: 98; width: 268; height: 12; radius: 6; color: Tema.alfa(Tema.tinte, 0.12)
            Rectangle { width: parent.width * nivel; height: parent.height; radius: 6
                        gradient: Gradient { orientation: Gradient.Horizontal; GradientStop { position: 0; color: Tema.acento2 } GradientStop { position: 1; color: Tema.brilloFin } } } }
        SequentialAnimation { running: d.mueve; loops: Animation.Infinite
            ScriptAction { script: { ce.prendidos = 0; ce.nivel = 0.3 } }
            PauseAnimation { duration: 500 } ScriptAction { script: ce.prendidos = 1 } PauseAnimation { duration: 400 } ScriptAction { script: ce.prendidos = 3 }
            PauseAnimation { duration: 400 } ScriptAction { script: ce.prendidos = 7 }
            NumberAnimation { target: ce; property: "nivel"; to: 0.85; duration: 900; easing.type: Easing.InOutQuad }
            PauseAnimation { duration: 1200 } }
    } }

    // Rendimiento: la cápsula cambia sola; un clic abre el detalle con sus barras
    Component { id: cRendimiento; Item {
        id: re
        property real cpu: 0.06
        property bool abierto: false
        Rectangle { x: 24; y: 16; width: fr.implicitWidth + 24; height: 28; radius: 14; color: Tema.alfa(Tema.tinte, 0.12)
            Row { id: fr; anchors.centerIn: parent; spacing: 8
                Icono { nombre: "pulso"; lado: 14; anchors.verticalCenter: parent.verticalCenter }
                Texto { text: "CPU " + Math.round(re.cpu * 100) + "%"; estilo: "meta"; tabular: true; color: Tema.textoFuerte }
                Texto { text: "RAM 41%"; estilo: "meta"; color: Tema.textoFuerte }
                Texto { text: "58°C"; estilo: "meta"; color: Tema.textoFuerte } } }
        Column { x: 24; y: 56; spacing: 8; opacity: re.abierto ? 1 : 0
            Behavior on opacity { Mov { clave: "hover" } }
            Repeater { model: [[Idioma.t("Procesador"), 0], [Idioma.t("Memoria"), 0.41], [Idioma.t("Gráfica"), 0.18]]
                Row { required property var modelData; spacing: 10
                    Texto { width: 92; elide: Text.ElideRight; text: modelData[0]; estilo: "meta"; color: Tema.textoSecundario }
                    Rectangle { width: 160; height: 8; radius: 4; anchors.verticalCenter: parent.verticalCenter; color: Tema.alfa(Tema.tinte, 0.12)
                        Rectangle { height: parent.height; radius: 4; width: parent.width * (modelData[1] || re.cpu)
                                    gradient: Gradient { orientation: Gradient.Horizontal; GradientStop { position: 0; color: Tema.acento2 } GradientStop { position: 1; color: Tema.brilloFin } } } } } } }
        Puntero { id: pr; x: 70; y: 40; opacity: re.abierto ? 0 : 1 }
        SequentialAnimation { running: d.mueve; loops: Animation.Infinite
            ScriptAction { script: { re.abierto = false; re.cpu = 0.06; pr.clic = false } }
            NumberAnimation { target: re; property: "cpu"; to: 0.34; duration: 900; easing.type: Easing.InOutQuad }
            NumberAnimation { target: re; property: "cpu"; to: 0.12; duration: 700; easing.type: Easing.InOutQuad }
            ScriptAction { script: pr.clic = true } PauseAnimation { duration: 300 } ScriptAction { script: re.abierto = true }
            PauseAnimation { duration: 1800 } }
    } }

    // Editar Inicio: un widget se levanta y cambia de lugar
    Component { id: cEditar; Item {
        property bool cambio: false
        property bool alzado: false
        Repeater { model: 3
            // Pendientes se levanta, pasa por encima de Hoy y baja en su nuevo lugar
            Rectangle { required property int index; width: 88; height: 64; radius: 12
                z: index === 0 ? 2 : 1
                y: index === 0 && alzado ? 0 : 22
                Behavior on y { Mov { clave: "crecer"; curvaNombre: "entra" } }
                x: 20 + (index === 0 ? (cambio ? 1 : 0) : index === 1 ? (cambio ? 0 : 1) : 2) * 100   // Pendientes y Hoy cambian de lugar
                Behavior on x { NumberAnimation { duration: 480; easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") } }
                scale: index === 0 && alzado ? 1.06 : 1
                Behavior on scale { NumberAnimation { duration: 180 } }
                color: index === 0 ? Tema.alfa(Tema.acento, 0.35) : Tema.alfa(Tema.tinte, 0.10)
                border.width: 1; border.color: Tema.alfa(Tema.tinte, 0.25)
                Texto { anchors.centerIn: parent; width: parent.width - 8; horizontalAlignment: Text.AlignHCenter; elide: Text.ElideRight; text: [Idioma.t("Pendientes"), Idioma.t("Hoy"), Idioma.t("Clima")][index]; estilo: "meta"; color: Tema.textoFuerte } } }
        Row { x: 20; y: 96; spacing: 6; Tecla { texto: "Super" } Tecla { texto: "E" } Texto { text: Idioma.t("todo con Deshacer"); estilo: "meta"; color: Tema.textoSecundario; anchors.verticalCenter: parent.verticalCenter } }
        SequentialAnimation { running: d.mueve; loops: Animation.Infinite
            PauseAnimation { duration: 900 } ScriptAction { script: alzado = true } PauseAnimation { duration: 200 }
            ScriptAction { script: cambio = !cambio } PauseAnimation { duration: 500 } ScriptAction { script: alzado = false } }
    } }

    // Inicio: las tarjetas entran en cascada
    Component { id: cInicio; Item {
        property int n: 0
        Texto { x: 20; y: 12; text: Idioma.t("Buenos días"); estilo: "control"; font.weight: 700; color: Tema.textoFuerte }
        Repeater { model: 3
            Rectangle { required property int index; x: 20 + index * 100; y: 42 + (n > index ? 0 : 14); width: 90; height: 66; radius: 12
                opacity: n > index ? 1 : 0
                Behavior on opacity { NumberAnimation { duration: 300 } } Behavior on y { NumberAnimation { duration: 400; easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") } }
                color: Tema.alfa(Tema.tinte, 0.10); border.width: 1; border.color: Tema.alfa(Tema.tinte, 0.25) } }
        SequentialAnimation { running: d.mueve; loops: Animation.Infinite
            ScriptAction { script: n = 0 } PauseAnimation { duration: 400 }
            ScriptAction { script: n = 1 } PauseAnimation { duration: 180 } ScriptAction { script: n = 2 } PauseAnimation { duration: 180 } ScriptAction { script: n = 3 }
            PauseAnimation { duration: 2000 } }
    } }
}
