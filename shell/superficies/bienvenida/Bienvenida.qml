// SPDX-License-Identifier: GPL-3.0-or-later
// Asistente de bienvenida (09 §6.1): aparece mientras ajustes.json no diga «primer_uso.hecho».
// Seis pasos con avance arriba, Atrás, Siguiente y «Saltar este paso». Nada se escribe hasta
// «Empezar» (salvo la red, que se conecta en su paso); entonces se aplica todo en orden y la isla
// ofrece el recorrido. Se retoma desde Ajustes › Sistema › Bienvenida.
import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import Quickshell.Networking
import qs.comun
import qs.controles
import qs.superficies.editor

PanelWindow {
    id: b
    required property var modelData
    screen: modelData
    readonly property bool abierto: Estado.bienvenida === modelData.name
    visible: abierto || velo.opacity > 0.01
    // al cerrarse sigue visible mientras se desvanece: ya no toma el puntero
    mask: abierto ? null : sinPuntero
    Region { id: sinPuntero }
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.namespace: "aunori-bienvenida"
    WlrLayershell.keyboardFocus: abierto ? WlrKeyboardFocus.Exclusive : WlrKeyboardFocus.None
    exclusionMode: ExclusionMode.Ignore
    anchors { top: true; bottom: true; left: true; right: true }
    color: "transparent"

    property int paso: 0
    Connections { target: Estado; function onBienvenidaIrChanged() { if (Estado.bienvenidaIr >= 0) { b.paso = Estado.bienvenidaIr; Estado.bienvenidaIr = -1 } } }
    readonly property var pasos: ["Hola", "Red", "Paisaje", "Para qué lo usarás", "Cuentas", "Listo"]
    // Lo elegido
    property string nombre: ""
    property string ciudad: ""
    property bool sinUbicacion: false
    property string paisaje: Tema.paisaje
    property bool diario: true
    property string efectos: "fuerte"
    FileView { id: fFuente; path: b.visible ? Quickshell.shellDir + "/../tema/paletas/fuente.json" : ""; printErrors: false }
    readonly property var datosPaisajes: { try { return JSON.parse(fFuente.text()).paisajes } catch (e) { return {} } }
    property var entornosNuevos: []
    property var google: []
    property bool aplicando: false
    property string errores: ""

    Timer { id: focoNombre; interval: 80; onTriggered: if (b.abierto && b.paso === 0) cNombre.enfocar() }
    onAbiertoChanged: if (abierto) {
        const ap = Estado.ajustes.apariencia || {}
        paso = 0; errores = ""; aplicando = false; entornosNuevos = []; google = []
        nombre = ((Estado.ajustes.primer_uso || {}).nombre) || ""
        paisaje = Tema.paisaje; diario = ap.diario !== false; efectos = ap.efectos || "fuerte"
        ciudad = ((Estado.ajustes.ubicacion || {}).nombre) || ""; sinUbicacion = false
        cNombre.texto = nombre; cCiudad.texto = ciudad
        if (!nombre) leerNombre.running = true
        focoNombre.restart()
    }
    Process { id: leerNombre; command: ["sh", "-c", "getent passwd \"$USER\" | cut -d: -f5 | cut -d, -f1"]
              stdout: StdioCollector { onStreamFinished: { const t = text.trim(); if (!b.nombre) { b.nombre = t ? t.charAt(0).toUpperCase() + t.slice(1).toLowerCase() : ""; cNombre.texto = b.nombre } } } }

    readonly property var plantillas: [
        { id: "escuela", t: "Escuela", i: "libro", d: "Materias con su horario, entregas y apuntes" },
        { id: "trabajo", t: "Trabajo", i: "maletin", d: "Proyectos con su carpeta, pendientes y apps" },
        { id: "medios", t: "Medios", i: "video", d: "Música, video y lo que estás viendo" },
        { id: "juegos", t: "Juegos", i: "mando", d: "Tus juegos y tiendas; perfil Juego y No molestar" }]
    function yaExiste(id) { return (Estado.entornos || []).some(e => e.plantilla === id) }
    function alternar(lista, x) { const l = lista.slice(); const i = l.indexOf(x); if (i >= 0) l.splice(i, 1); else l.push(x); return l }

    function siguiente() { if (paso < 5) paso++; else empezar() }
    function atras() { if (paso > 0) paso-- }

    // ── Empezar: aplicar en orden, sin detenerse por un fallo (cada uno se informa) ──
    function empezar() {
        const l = []
        if (ciudad.trim() && !sinUbicacion) { l.push(["clima", "ubicar", ciudad.trim()]); l.push(["clima", "actualizar"]) }
        const ap = Estado.ajustes.apariencia || {}
        if (paisaje !== Tema.paisaje) l.push(["apariencia", "paisaje", paisaje])
        if (diario !== (ap.diario !== false)) l.push(["apariencia", "diario", diario ? "sí" : "no"])
        if (efectos !== (ap.efectos || "fuerte")) l.push(["apariencia", "luz", efectos])
        entornosNuevos.forEach(p => l.push(["entorno", "crear", p, plantillas.find(x => x.id === p).t]))
        google.forEach(s => l.push(["cuentas", "servicio", s, "sí"]))
        l.push(["ajustes", "bienvenida", "hecha", nombre.trim()])
        const q = x => "'" + String(x).replace(/'/g, "'\\''") + "'"
        aplicar.command = ["sh", "-c", l.map(a => "e=$(aunori " + a.map(q).join(" ") + " --origen shell 2>&1 >/dev/null) || printf '%s\\n' \"$e\"").join("; ")]
        aplicar._fp = false; aplicar._fs = false
        aplicando = true
        aplicar.running = true
    }
    Process {
        id: aplicar
        property bool _fp: false; property bool _fs: false
        function _fin() {
            if (!_fp || !_fs) return
            _fp = false; _fs = false
            b.aplicando = false
            Estado.bienvenida = ""
            Estado.orden(["entorno", "inicio"])
            if (b.errores) Estado.aviso("Algo de la bienvenida no quedó: " + b.errores.split("\n")[0])
            if (b.google.length) Estado.abrirAjustes("cuentas", "Cuenta de Google")
            else Estado.ofrecerRecorrido = true
        }
        stdout: StdioCollector { onStreamFinished: { b.errores = text.trim(); aplicar._fs = true; aplicar._fin() } }
        onExited: { aplicar._fp = true; aplicar._fin() }
    }

    Rectangle { id: velo; anchors.fill: parent; color: Tema.sombra; opacity: b.abierto ? 0.55 : 0
                Behavior on opacity { NumberAnimation { duration: Tema.tiempo("paneles") } } }

    Vidrio {
        id: caja
        anchors.centerIn: parent
        width: Math.min(720, b.width - 80)
        height: Math.min(560, b.height - 80)
        radio: 30; elevado: true; flotante: true
        opacity: b.abierto ? 1 : 0
        scale: b.abierto ? 1 : 0.95
        Behavior on opacity { Mov { clave: b.abierto ? "paneles" : "cerrar_ventana"; curvaNombre: b.abierto ? "entra" : "sale" } }
        Behavior on scale { Mov { clave: b.abierto ? "paneles" : "cerrar_ventana"; curvaNombre: b.abierto ? "entra" : "sale" } }
        focus: b.abierto
        Keys.onEscapePressed: Estado.bienvenida = ""   // vuelve al siguiente inicio de sesión mientras no esté hecha

        // Avance: 6 puntos
        Row {
            id: avance
            anchors.horizontalCenter: parent.horizontalCenter; y: 22; spacing: 8
            Repeater { model: 6
                Rectangle { required property int index; height: 8; radius: 4; width: index === b.paso ? 28 : 8
                            color: index <= b.paso ? Tema.acento : Tema.alfa(Tema.textoFuerte, 0.18)
                            Behavior on width { NumberAnimation { duration: Tema.tiempo("paneles"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") } } } }
        }

        Item {
            id: cuerpo
            anchors { top: avance.bottom; topMargin: 22; left: parent.left; right: parent.right; bottom: pie.top; leftMargin: 40; rightMargin: 40; bottomMargin: 12 }

            // 1 · Hola
            Column {
                opacity: b.paso === 0 ? 1 : 0; visible: opacity > 0.01
                Behavior on opacity { Mov { clave: "contenido" } }
                transform: Translate { x: b.paso === 0 ? 0 : (b.paso > 0 ? -14 : 14); Behavior on x { Mov { clave: "contenido"; curvaNombre: "entra" } } }
                width: parent.width; spacing: 14
                Texto { text: "Hola" + (b.nombre ? ", " + b.nombre : ""); estilo: "titulo_vacio"; color: Tema.textoFuerte }
                Texto { width: cuerpo.width; wrapMode: Text.WordWrap; estilo: "base"; color: Tema.texto
                        text: "Bienvenido a Aunori. Son seis pasos cortos y todos se pueden saltar o cambiar después en Ajustes." }
                Texto { text: "¿Cómo te llamas?"; estilo: "meta"; color: Tema.textoSecundario; topPadding: 6 }
                Campo { id: cNombre; width: 320; pista: "Tu nombre"; onTextoChanged: b.nombre = texto
                        onAceptado: cCiudad.enfocar() }
                Texto { text: "¿En qué ciudad estás?"; estilo: "meta"; color: Tema.textoSecundario; topPadding: 6 }
                Texto { width: cuerpo.width; wrapMode: Text.WordWrap; estilo: "meta"; color: Tema.textoTenue
                        text: "Con ella el fondo sigue el sol de verdad y ves el clima. Solo se guarda en este equipo." }
                Row { spacing: 10
                    Campo { id: cCiudad; width: Math.max(260, Math.min(440, cuerpo.width - sinUbic.width - 10)); icono: "casa"; enabled: !b.sinUbicacion; pista: "Por ejemplo: Guadalajara"
                            onTextoChanged: b.ciudad = texto; onAceptado: b.siguiente() }
                    Chip { id: sinUbic; texto: "Sin ubicación"; icono: b.sinUbicacion ? "hecho" : "cerrar"; anchors.verticalCenter: parent.verticalCenter
                           onPulsado: b.sinUbicacion = !b.sinUbicacion } }
                Texto { visible: b.sinUbicacion; text: "El clima queda apagado y el sol sigue horas fijas."; estilo: "meta"; color: Tema.textoSecundario }
            }

            // 2 · Red (con Flickable para que la tarjeta de clave nunca tape los botones)
            Flickable {
                opacity: b.paso === 1 ? 1 : 0; visible: opacity > 0.01
                Behavior on opacity { Mov { clave: "contenido" } }
                transform: Translate { x: b.paso === 1 ? 0 : (b.paso > 1 ? -14 : 14); Behavior on x { Mov { clave: "contenido"; curvaNombre: "entra" } } }
                anchors.fill: parent
                contentWidth: width; contentHeight: red.implicitHeight
                clip: true; boundsBehavior: Flickable.StopAtBounds
                Column {
                    id: red
                    width: parent.width; spacing: 12
                    readonly property var wifi: (Networking.devices ? Networking.devices.values : []).find(d => d.type === DeviceType.Wifi) || null
                    readonly property var conectada: wifi && wifi.networks ? wifi.networks.values.find(n => n.connected) || null : null
                    Texto { text: "Red"; estilo: "titulo_vacio"; color: Tema.textoFuerte }
                    Texto { width: parent.width; wrapMode: Text.WordWrap; estilo: "base"; color: Tema.texto
                            text: red.conectada ? "Ya tienes red: " + red.conectada.name + ". Puedes seguir."
                                : !red.wifi ? "Este equipo no tiene Wi-Fi: con cable ya hay red. Puedes seguir."
                                : "Elige tu red Wi-Fi. Si estás con cable o ya tienes red, sigue." }
                    RedesWifi { visible: !!red.wifi; width: red.width; wifi: red.wifi; activo: b.paso === 1 && b.abierto; max: 6 }
                    Boton { mini: true; tipo: "secundario"; texto: "Red de escuela o empresa (802.1X)…"
                            onPulsado: Quickshell.execDetached(["sh", "-c", "command -v nm-connection-editor >/dev/null && exec nm-connection-editor || exec kitty nmtui"]) }
                }
            }

            // 3 · Paisaje
            Column {
                opacity: b.paso === 2 ? 1 : 0; visible: opacity > 0.01
                Behavior on opacity { Mov { clave: "contenido" } }
                transform: Translate { x: b.paso === 2 ? 0 : (b.paso > 2 ? -14 : 14); Behavior on x { Mov { clave: "contenido"; curvaNombre: "entra" } } }
                width: parent.width; spacing: 14
                Texto { text: "Paisaje"; estilo: "titulo_vacio"; color: Tema.textoFuerte }
                Texto { width: cuerpo.width; wrapMode: Text.WordWrap; estilo: "base"; color: Tema.texto
                        text: "El fondo vive: cambia con la hora y con el clima, y de él salen los colores de todo." }
                Flow {
                    width: parent.width; spacing: 12
                    Repeater {
                        model: ["tierra", "pradera", "bosque", "mar", "montana"]
                        MiniPaisaje { required property string modelData; width: (cuerpo.width - 48) / 5; height: 150
                                      datos: b.datosPaisajes[modelData] || {}; elegido: b.paisaje === modelData; onPulsado: b.paisaje = modelData }
                    }
                }
                Row { spacing: 12
                    Texto { text: "Cambia cada día"; estilo: "control"; color: Tema.textoFuerte; anchors.verticalCenter: parent.verticalCenter }
                    Interruptor { encendido: b.diario; onCambiado: x => b.diario = x } }
                Row { spacing: 12
                    Texto { text: "Efectos"; estilo: "control"; color: Tema.textoFuerte; anchors.verticalCenter: parent.verticalCenter }
                    Segmentado { opciones: ["Fuerte", "Equilibrado", "Suave", "Ninguno"]
                                 actual: Math.max(0, ["fuerte", "equilibrado", "suave", "ninguno"].indexOf(b.efectos))
                                 onElegido: i => b.efectos = ["fuerte", "equilibrado", "suave", "ninguno"][i] } }
            }

            // 4 · Para qué lo usarás
            Column {
                opacity: b.paso === 3 ? 1 : 0; visible: opacity > 0.01
                Behavior on opacity { Mov { clave: "contenido" } }
                transform: Translate { x: b.paso === 3 ? 0 : (b.paso > 3 ? -14 : 14); Behavior on x { Mov { clave: "contenido"; curvaNombre: "entra" } } }
                width: parent.width; spacing: 12
                Texto { text: "Para qué lo usarás"; estilo: "titulo_vacio"; color: Tema.textoFuerte }
                Texto { width: cuerpo.width; wrapMode: Text.WordWrap; estilo: "base"; color: Tema.texto
                        text: "«Personal» ya está. Agrega los ámbitos que quieras: llegan vacíos, con sugerencias en su Inicio. Se pueden agregar o borrar después." }
                Repeater {
                    model: b.plantillas
                    Rectangle {
                        required property var modelData
                        readonly property bool ya: b.yaExiste(modelData.id)
                        readonly property bool marcado: ya || b.entornosNuevos.indexOf(modelData.id) >= 0
                        width: parent.width; height: 56; radius: 16
                        scale: ze.pressed ? 0.98 : 1
                        Behavior on scale { Mov { clave: "pulsar" } }
                        color: marcado ? Tema.alfa(Tema.acento, 0.16) : (ze.containsMouse ? Tema.alfa(Tema.textoFuerte, 0.06) : Tema.alfa(Tema.tinte, 0.05))
                        Behavior on color { MovColor { clave: "hover" } }
                        border.width: 1; border.color: marcado ? Tema.alfa(Tema.acento, 0.6) : Tema.alfa(Tema.bordeVidrio, 0.4)
                        Behavior on border.color { MovColor { clave: "hover" } }
                        Row { x: 14; spacing: 12; anchors.verticalCenter: parent.verticalCenter
                            Icono { nombre: modelData.i; lado: 24; anchors.verticalCenter: parent.verticalCenter }
                            Column { anchors.verticalCenter: parent.verticalCenter
                                Texto { text: modelData.t + (ya ? " · ya lo tienes" : ""); estilo: "control"; color: Tema.textoFuerte }
                                Texto { text: modelData.d; estilo: "meta"; color: Tema.textoSecundario } } }
                        Icono { visible: marcado; nombre: "hecho"; lado: 18; anchors.right: parent.right; anchors.rightMargin: 16; anchors.verticalCenter: parent.verticalCenter }
                        MouseArea { id: ze; anchors.fill: parent; hoverEnabled: true; enabled: !ya; cursorShape: Qt.PointingHandCursor
                                    onClicked: b.entornosNuevos = b.alternar(b.entornosNuevos, modelData.id) }
                    }
                }
            }

            // 5 · Cuentas
            Column {
                opacity: b.paso === 4 ? 1 : 0; visible: opacity > 0.01
                Behavior on opacity { Mov { clave: "contenido" } }
                transform: Translate { x: b.paso === 4 ? 0 : (b.paso > 4 ? -14 : 14); Behavior on x { Mov { clave: "contenido"; curvaNombre: "entra" } } }
                width: parent.width; spacing: 12
                Texto { text: "Cuentas (opcional)"; estilo: "titulo_vacio"; color: Tema.textoFuerte }
                Texto { width: cuerpo.width; wrapMode: Text.WordWrap; estilo: "base"; color: Tema.texto
                        text: Estado.googleConectada ? "Google ya está conectado: tu agenda, pendientes y carpetas se ven igual en el teléfono. Sus servicios se eligen en Ajustes › Cuentas."
                                                     : "Google sirve para ver lo mismo en el teléfono. Al terminar te llevo a conectarlo, paso a paso." }
                Flow { width: parent.width; spacing: 8; visible: !Estado.googleConectada
                    Repeater { model: [["calendar", "Calendar"], ["tasks", "Tasks"], ["drive", "Drive"], ["gmail", "Gmail (solo avisos)"]]
                        Chip { required property var modelData; texto: modelData[1]; icono: b.google.indexOf(modelData[0]) >= 0 ? "hecho" : "mas"
                               onPulsado: b.google = b.alternar(b.google, modelData[0]) } } }
            }

            // 6 · Listo
            Column {
                opacity: b.paso === 5 ? 1 : 0; visible: opacity > 0.01
                Behavior on opacity { Mov { clave: "contenido" } }
                transform: Translate { x: b.paso === 5 ? 0 : 14; Behavior on x { Mov { clave: "contenido"; curvaNombre: "entra" } } }
                width: parent.width; spacing: 10
                Texto { text: "Listo" + (b.nombre ? ", " + b.nombre : ""); estilo: "titulo_vacio"; color: Tema.textoFuerte }
                Repeater {
                    model: [
                        "Ciudad: " + (b.sinUbicacion || !b.ciudad.trim() ? "sin ubicación" : b.ciudad.trim()),
                        "Paisaje: " + ({ tierra: "Ámbar", pradera: "Flor", bosque: "Bosque", mar: "Mar", montana: "Cielo" })[b.paisaje] + (b.diario ? ", cambia cada día" : "") + " · efectos " + b.efectos,
                        // al pulsar Empezar los nuevos ya están en Estado.entornos: sin repetirlos
                        "Entornos: " + (Estado.entornos || []).map(e => e.nombre).concat(b.entornosNuevos.map(x => b.plantillas.find(p => p.id === x).t))
                            .filter((n, i, l) => l.indexOf(n) === i).join(", "),
                        "Google: " + (Estado.googleConectada ? "conectado" : b.google.length ? b.google.join(", ") + " (al terminar, a conectar)" : "después")]
                    Row { required property string modelData; spacing: 10
                        Icono { nombre: "hecho"; lado: 16; anchors.verticalCenter: parent.verticalCenter }
                        Texto { text: modelData; estilo: "base"; color: Tema.texto } }
                }
                Texto { width: cuerpo.width; wrapMode: Text.WordWrap; topPadding: 8; estilo: "meta"; color: Tema.textoSecundario
                        text: "Todo se cambia después en Ajustes (Super + I). Los atajos están en Super + F8." }
            }
        }

        // Pie: Atrás · Saltar este paso · Siguiente / Empezar
        Row {
            id: pie
            anchors { bottom: parent.bottom; bottomMargin: 24; right: parent.right; rightMargin: 32 }
            spacing: 10
            Boton { tipo: "secundario"; texto: "Atrás"; visible: b.paso > 0; onPulsado: b.atras() }
            Boton { tipo: "secundario"; texto: "Saltar este paso"; visible: b.paso < 5 && b.paso > 0
                    onPulsado: {
                        if (b.paso === 2) { const ap = Estado.ajustes.apariencia || {}; b.paisaje = Tema.paisaje; b.diario = ap.diario !== false; b.efectos = ap.efectos || "fuerte" }
                        if (b.paso === 3) b.entornosNuevos = []
                        if (b.paso === 4) b.google = []
                        b.siguiente()
                    } }
            Boton { texto: b.paso < 5 ? "Siguiente" : (b.aplicando ? "Preparando…" : "Empezar"); enabled: !b.aplicando; onPulsado: b.siguiente() }
        }
        Boton { anchors { bottom: parent.bottom; bottomMargin: 24; left: parent.left; leftMargin: 32 }
                visible: b.paso === 0; tipo: "secundario"; texto: "Saltar la bienvenida"
                onPulsado: { b.google = []; b.entornosNuevos = []; b.ciudad = ""; cCiudad.texto = ""; b.paso = 5 } }
    }
}
