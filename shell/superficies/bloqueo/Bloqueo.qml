// SPDX-License-Identifier: GPL-3.0-or-later
// La pantalla de bloqueo en un monitor (04 §6.3, 05 §17): el mismo paisaje del escritorio, el reloj grande y, en la
// pantalla que se usa, la tarjeta para entrar. En las demás solo el reloj; al pasar a otra, la tarjeta se muda.
// Las medidas son de una pantalla de 1920 × 1080 o menos: en una más grande sin escala, todo crece con ella.
// Es una pieza normal (sin ventana) para poder verla en su banco sin bloquear nada: shell/galeria_bloqueo.qml.
import QtQuick
import QtQuick.Effects
import Quickshell
import qs.comun
import qs.superficies.fondo

Item {
    id: b
    required property var clave                 // Clave.qml, una para todas las pantallas
    required property string pantalla
    property string proximo: ""                 // lo que sigue hoy («15:59 · Lenguajes»), o nada
    property bool puesta: true                  // ya tapa el escritorio: empieza la entrada
    property bool abriendo: false               // contraseña buena: todo se recoge y se suelta
    readonly property bool mia: clave.pantalla === pantalla
    readonly property real k: Math.max(1, Math.min(width / 1920, height / 1080))
    // Los tres estilos (05 §17). Clásico: el reloj y debajo la tarjeta. Espacial: el reloj amplio con aire y la tarjeta
    // compacta abajo. Mínimo: solo la hora y la fecha en su esquina; lo demás aparece al tocar algo
    property bool muestra: false                // una miniatura de Ajustes: quieta y sin foco
    property string formaFija: ""
    readonly property string forma: formaFija || Tema._ap.bloqueo || "clasico"
    readonly property bool minimo: forma === "minimo"
    readonly property bool espacial: forma === "espacial"
    readonly property real factor: minimo ? 0.8 : espacial ? 1.3 : 1
    readonly property bool atenta: !minimo || callada.running || clave.texto !== "" || clave.estado !== "" || botones.ocupado
    function tocar() { if (minimo && !clave.dormida) callada.restart() }
    Timer { id: callada; interval: Tema.espera("aviso") }

    function enfocar() { campo.enfocar() }
    readonly property var piezas: [{ n: "reloj", quien: cabeza }, { n: "tarjeta", quien: tarjeta }, { n: "debajo", quien: debajo }, { n: "aparatos", quien: aparatos }, { n: "botones", quien: botones }]   // para el banco
    Component.onCompleted: if (!muestra) enfocar()

    property real salida: abriendo ? 0 : 1
    Behavior on salida { Mov { clave: "desbloquear"; curvaNombre: "sale" } }

    // Dónde se está: la pantalla en la que se mueve el puntero (la primera posición no cuenta: no es un movimiento)
    HoverHandler {
        id: puntero
        enabled: !b.muestra
        property point antes: Qt.point(-1, -1)
        onPointChanged: {
            const p = point.position
            if (antes.x >= 0 && Math.abs(p.x - antes.x) + Math.abs(p.y - antes.y) > 3) { b.clave.pantalla = b.pantalla; b.tocar() }
            antes = Qt.point(p.x, p.y)
        }
    }
    // Una letra con un botón elegido (Tab): va a la contraseña, no se pierde
    Keys.onPressed: ev => {
        b.clave.despertar(); b.clave.pantalla = b.pantalla; b.tocar()
        if (ev.text.length === 1 && ev.text.charCodeAt(0) > 32 && !(ev.modifiers & (Qt.ControlModifier | Qt.AltModifier | Qt.MetaModifier))) { campo.escribir(ev.text); ev.accepted = true }
        else if (ev.key === Qt.Key_Escape) { b.clave.texto = ""; campo.enfocar(); ev.accepted = true }
    }

    Rectangle { anchors.fill: parent; color: Tema.fondo }
    Item {
        id: paisaje
        anchors.fill: parent
        opacity: b.puesta ? 1 : 0
        Behavior on opacity { Mov { clave: "bloquear"; curvaNombre: "entra" } }
        Escena {
            anchors.fill: parent
            readonly property date hoy: reloj.date
            semilla: hoy.getFullYear() * 400 + hoy.getMonth() * 32 + hoy.getDate()     // la misma del escritorio
            vivo: b.mia && !b.muestra && !b.clave.dormida && Tema.profundidad && Tema.nivel !== "ninguno" && Energia.datos.perfil !== "ahorro"
        }
        Rectangle {   // un velo para leer bien el reloj y las esquinas, sea cual sea el paisaje
            anchors.fill: parent
            gradient: Gradient {
                GradientStop { position: 0; color: Tema.alfa(Tema.fondo, 0.42) }
                GradientStop { position: 0.45; color: Tema.alfa(Tema.fondo, 0.16) }
                GradientStop { position: 1; color: Tema.alfa(Tema.fondo, 0.46) }
            }
        }
    }

    SystemClock { id: reloj; precision: SystemClock.Minutes }

    component Pieza: Item {       // llega en cascada desde 16 px más abajo
        id: pz
        property int orden: 0
        property real llegada: 0
        opacity: llegada * b.salida
        transform: Translate { y: 16 * (1 - pz.llegada) - 14 * (1 - b.salida) }
        SequentialAnimation on llegada {
            running: b.puesta
            PauseAnimation { duration: Tema.tiempo("cascada") / 8 * pz.orden }
            NumberAnimation { to: 1; duration: Tema.tiempo("cascada"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") }
        }
    }

    Item {
        id: lienzo
        width: b.width / b.k; height: b.height / b.k
        transformOrigin: Item.TopLeft; scale: b.k
        // El reparto de arriba abajo, por prioridad: la tarjeta siempre entera (con sitio para su aviso, para que nada
        // salte al fallar); si no cabe, el reloj se achica hasta la mitad y, si aún falta, se guarda primero lo que
        // sigue hoy y luego la música
        readonly property real renglon: 1.364 * Tema.escalaTexto                     // alto de una línea por px de letra
        readonly property real relojEntero: Tema.px("reloj_bloqueo") * renglon * b.factor
        readonly property real fechaAlto: Tema.px("titulo_panel") * renglon
        readonly property real tarjetaAlto: dentro.height - cajaAviso.height + 48 * Tema.escalaTexto + 52
        readonly property real fijo: 62 + fechaAlto + tarjetaAlto
        readonly property real tope: height - 96                                     // menos las esquinas y el aire de arriba
        function bajo(agenda, musica) { return (agenda && b.proximo !== "" ? 58 : 0) + (musica && Medios.hay && !b.muestra ? 84 : 0) }
        readonly property bool conMusica: fijo + relojEntero * 0.5 + bajo(false, true) <= tope
        readonly property bool conAgenda: fijo + relojEntero * 0.5 + bajo(true, conMusica) <= tope
        readonly property real encoge: Math.max(0.5, Math.min(1, (tope - fijo - bajo(conAgenda, conMusica)) / relojEntero))
        readonly property real abajo: bajo(conAgenda, conMusica)
        readonly property real cabezaAlto: relojEntero * encoge + fechaAlto + 30
        readonly property real arriba: Math.max(12, Math.min(height * 0.13, (tope - fijo - relojEntero * encoge - abajo) / 2 + 12))
        readonly property real tarjetaY: b.minimo ? 66 + Math.max(0, height - cabezaAlto - 76 - tarjetaAlto - abajo) / 2
                                       : b.espacial ? Math.min(height * 0.62, height - 98 - tarjetaAlto - abajo) : arriba + cabezaAlto + 18
        readonly property real cabezaY: b.minimo ? height - cabezaAlto - 10 : !b.mia ? (height - cabezaAlto) * 0.42
                                      : b.espacial ? Math.max(12, (tarjetaY - cabezaAlto) * 0.48) : arriba

        Pieza {
            id: cabeza
            orden: 0
            x: b.minimo ? 16 : (lienzo.width - width) / 2
            y: lienzo.cabezaY
            Behavior on y { enabled: cabeza.llegada === 1; Mov { clave: "lateral"; curvaNombre: "entra" } }
            width: letras.width; height: letras.height
            layer.enabled: Tema.conEfectos       // la sombra de las letras; quieta: solo se rehace al cambiar el minuto
            layer.effect: MultiEffect { shadowEnabled: true; shadowColor: Tema.alfa(Tema.sombra, 0.55); shadowBlur: 0.7; shadowVerticalOffset: 3; shadowHorizontalOffset: 0 }
            Column {
                id: letras
                padding: 16; spacing: -2
                Texto {
                    anchors.horizontalCenter: b.minimo ? undefined : parent.horizontalCenter
                    estilo: "reloj_bloqueo"; tabular: true; color: Tema.textoVivo
                    font.pointSize: Tema.puntos("reloj_bloqueo") * b.factor * lienzo.encoge
                    font.letterSpacing: b.forma === "espacial" ? 3 : 0
                    renderType: Text.QtRendering
                    readonly property int h: reloj.date.getHours()
                    text: (Tema.reloj24 ? String(h).padStart(2, "0") : (h % 12 || 12)) + ":" + String(reloj.date.getMinutes()).padStart(2, "0")
                }
                Row {
                    anchors.horizontalCenter: b.minimo ? undefined : parent.horizontalCenter
                    spacing: 9
                    Texto { text: Idioma.fechaLarga(reloj.date); estilo: "titulo_panel"; color: Tema.textoFuerte }
                    Rectangle { visible: Clima.hay; width: 4; height: 4; radius: 2; color: Tema.textoSecundario; anchors.verticalCenter: parent.verticalCenter }
                    Row {
                        visible: Clima.hay; spacing: 6
                        Icono { nombre: Clima.icono; lado: 20; anchors.verticalCenter: parent.verticalCenter }
                        Texto { text: Clima.temperatura + "°"; estilo: "titulo_panel"; color: Tema.textoFuerte }
                    }
                }
            }
        }

        // ── La tarjeta: solo en la pantalla que se usa ──
        Pieza {
            id: tarjeta
            orden: 1
            anchors.horizontalCenter: parent.horizontalCenter
            y: lienzo.tarjetaY
            visible: hoja.opacity > 0.01       // no por «hoja.visible»: escondida la tarjeta, sería siempre falso
            width: Tema.ancho(400); height: dentro.height + 52
            Item {
                id: hoja
                anchors.fill: parent
                opacity: b.mia && b.atenta ? 1 : 0
                visible: opacity > 0.01
                scale: (b.mia && b.atenta ? 1 : 0.97) * (0.96 + 0.04 * b.salida)
                Behavior on opacity { Mov { clave: "contenido" } }
                Behavior on scale { Mov { clave: "contenido" } }
                Esmerilado { anchors.fill: parent; paisaje: paisaje; escala: b.k; radio: 34 }
                Column {
                    id: dentro
                    anchors.horizontalCenter: parent.horizontalCenter
                    y: 26; width: parent.width - 64; spacing: 0
                    transform: Translate { id: mueve }
                    Retrato { visible: !b.espacial; anchors.horizontalCenter: parent.horizontalCenter }
                    Item { visible: !b.espacial; width: 1; height: 12 }
                    Texto { width: parent.width; horizontalAlignment: Text.AlignHCenter; elide: Text.ElideRight
                            fontSizeMode: Text.HorizontalFit; minimumPointSize: font.pointSize * 0.7
                            text: Persona.saludo(reloj.date.getHours()); estilo: "titulo_vacio"; color: Tema.textoFuerte }
                    Item { width: 1; height: 16 }
                    CampoClave { id: campo; width: parent.width; clave: b.clave; focus: !b.muestra; onTecla: { b.clave.pantalla = b.pantalla; b.tocar() } }
                    // debajo del campo: qué pasó o qué falta; sin nada que decir, no ocupa
                    Item {
                        id: cajaAviso
                        width: parent.width; height: aviso.texto ? aviso.height + 12 : 0
                        Behavior on height { Mov { clave: "crecer"; curvaNombre: "entra" } }
                        Texto {
                            id: aviso
                            property string texto: b.clave.mensaje
                            onTextoChanged: if (texto) text = texto        // al irse se desvanece con su última frase
                            y: 12; width: parent.width; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap
                            estilo: "control"
                            // más claro que el borde del campo: el vidrio deja pasar el paisaje, y hay que poder leerlo sobre cualquiera
                            color: b.clave.estado === "mal" || b.clave.estado === "averia" ? Tema.mezcla(Tema.error, Tema.textoVivo, 0.45) : Tema.mezcla(Tema.aviso, Tema.textoVivo, 0.3)
                            opacity: texto ? 1 : 0
                            Behavior on opacity { Mov { clave: "hover" } }
                        }
                    }
                    Item {   // con varias distribuciones, cuál está puesta: escribir con la otra es el fallo más común
                        visible: Teclado.varias
                        width: parent.width; height: visible ? 42 : 0
                        Rectangle {
                            anchors.horizontalCenter: parent.horizontalCenter; y: 14
                            width: filaTec.width + 24; height: 28; radius: 14
                            color: Tema.alfa(Tema.tinte, zt.containsMouse ? 0.14 : 0.06)
                            Behavior on color { MovColor { clave: "hover" } }
                            Toque { pulsado: zt.pressed }
                            Row { id: filaTec; anchors.centerIn: parent; spacing: 7
                                  Icono { nombre: "teclado"; lado: 15; anchors.verticalCenter: parent.verticalCenter }
                                  Texto { text: Teclado.nombre(Teclado.lista[Teclado.puesta]); estilo: "meta"; color: Tema.texto } }
                            MouseArea { id: zt; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: Teclado.alternar() }
                        }
                    }
                }
            }
        }

        // ── Debajo: lo que sigue hoy y lo que suena; sin nada, no hay cajas vacías ──
        Pieza {
            id: debajo
            orden: 2
            anchors.horizontalCenter: parent.horizontalCenter
            y: tarjeta.y + tarjeta.height + 14
            width: tarjeta.width; height: cajas.height
            visible: cajas.opacity > 0.01
            Column {
                id: cajas
                width: parent.width; spacing: 12
                opacity: b.mia && b.atenta ? 1 : 0
                visible: opacity > 0.01
                Behavior on opacity { Mov { clave: "contenido" } }
                Esmerilado {
                    visible: b.proximo !== "" && lienzo.conAgenda
                    width: parent.width; height: 46; paisaje: paisaje; escala: b.k; radio: 23
                    Row {
                        anchors.centerIn: parent; spacing: 10
                        Icono { nombre: "calendario"; lado: 17; anchors.verticalCenter: parent.verticalCenter }
                        Texto { text: b.proximo; estilo: "control"; color: Tema.textoFuerte
                                width: Math.min(implicitWidth, cajas.width - 70); elide: Text.ElideRight }
                    }
                }
                Esmerilado {
                    visible: Medios.hay && lienzo.conMusica
                    width: parent.width; height: 72; paisaje: paisaje; escala: b.k; radio: 26
                    Reproductor { anchors.fill: parent }
                }
            }
        }

        Pieza {   // las esquinas, discretas: batería y red; suspender y apagar. En Mínimo, arriba: abajo está la hora
            orden: 3
            x: 26; y: b.minimo ? 20 : lienzo.height - 66
            width: lienzo.width - 52; height: 40
            Aparatos { id: aparatos; anchors { left: parent.left; verticalCenter: parent.verticalCenter }
                       opacity: b.minimo && !(b.mia && b.atenta) ? 0 : 1; visible: opacity > 0.01; Behavior on opacity { Mov { clave: "contenido" } } }
            BotonesEquipo { id: botones; anchors { right: parent.right; verticalCenter: parent.verticalCenter }
                            paisaje: paisaje; escala: b.k; opacity: b.mia && b.atenta ? 1 : 0; visible: opacity > 0.01; Behavior on opacity { Mov { clave: "contenido" } } }
        }
    }

    // Con las pantallas apagadas, un clic solo las enciende: nunca pulsa lo que no se ve
    MouseArea { anchors.fill: parent; enabled: !b.muestra && b.clave.dormida; visible: enabled }

    Connections {
        target: b.clave
        function onFallo() { if (b.mia) tiembla.restart(); campo.enfocar() }
    }
    SequentialAnimation {   // contraseña rechazada: el mismo «no» de la pantalla de entrada (04 §6.1)
        id: tiembla
        readonly property int t: Tema.reducido ? 0 : Tema.tiempo("sacudida")
        NumberAnimation { target: mueve; property: "x"; to: 7; duration: tiembla.t / 2; easing.type: Easing.InOutQuad }
        NumberAnimation { target: mueve; property: "x"; to: -6; duration: tiembla.t; easing.type: Easing.InOutQuad }
        NumberAnimation { target: mueve; property: "x"; to: 4; duration: tiembla.t; easing.type: Easing.InOutQuad }
        NumberAnimation { target: mueve; property: "x"; to: 0; duration: tiembla.t; easing.type: Easing.InOutQuad }
    }
}
