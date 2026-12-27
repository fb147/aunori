// SPDX-License-Identifier: GPL-3.0-or-later
// Asistente de bienvenida (09 §6.1): aparece mientras ajustes.json no diga «primer_uso.hecho».
// Siete pasos con avance arriba, Atrás, Siguiente y «Saltar este paso». Nada se escribe hasta
// «Empezar» (salvo el idioma y la red, que se aplican en su paso); entonces se aplica todo en
// orden y la isla ofrece el recorrido. Se retoma desde Ajustes › Sistema › Bienvenida.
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
    onPasoChanged: if (b.abierto && b.paso === 1) focoNombre.restart()
    Connections { target: Estado; function onBienvenidaIrChanged() { if (Estado.bienvenidaIr >= 0) { b.paso = Estado.bienvenidaIr; Estado.bienvenidaIr = -1 } } }
    readonly property var pasos: [Idioma.t("Idioma"), Idioma.t("Hola"), Idioma.t("Red"), Idioma.t("Paisaje"), Idioma.t("Para qué lo usarás"), Idioma.t("Cuentas"), Idioma.t("Listo")]
    // Paso 0 · Idioma
    property bool idiomaElegido: false
    readonly property var _titulosIdioma: ["Choose your language", "Selecciona tu idioma", "Escolha seu idioma", "Scegli la lingua", "Выберите язык"]
    property int _idxIdioma: 0
    property real _opTituloIdioma: 1
    onIdiomaElegidoChanged: if (idiomaElegido) _opTituloIdioma = 1
    SequentialAnimation {
        running: b.abierto && b.paso === 0 && !b.idiomaElegido && !Tema.reducido
        loops: Animation.Infinite
        PauseAnimation { duration: Tema.espera("idioma_titulo") }
        Mov { target: b; property: "_opTituloIdioma"; to: 0; clave: "desvanecer"; curvaNombre: "sale" }
        ScriptAction { script: b._idxIdioma = (b._idxIdioma + 1) % b._titulosIdioma.length }
        Mov { target: b; property: "_opTituloIdioma"; to: 1; clave: "capas"; curvaNombre: "entra" }
    }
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

    Timer { id: focoNombre; interval: 80; onTriggered: if (b.abierto && b.paso === 1) cNombre.enfocar() }
    function _iniciar() {
        const ap = Estado.ajustes.apariencia || {}
        paso = 0; idiomaElegido = false; _idxIdioma = 0; _opTituloIdioma = 1
        errores = ""; aplicando = false; entornosNuevos = deLosUsos(); google = []
        nombre = Persona.nombre      // vacío la primera vez: decirlo es opcional
        paisaje = Tema.paisaje; diario = ap.diario !== false; efectos = ap.efectos || "fuerte"
        ciudad = ((Estado.ajustes.ubicacion || {}).nombre) || ""; sinUbicacion = false
        cNombre.texto = nombre; cCiudad.texto = ciudad
    }
    Component.onCompleted: if (abierto) _iniciar()
    onAbiertoChanged: if (abierto) _iniciar()
    // Lo que se dijo al instalar («¿Para qué la vas a usar?», 10 §7) llega marcado, y aquí se cambia. Solo la primera vez
    FileView { id: fUsos; path: (Quickshell.env("XDG_CONFIG_HOME") || Quickshell.env("HOME") + "/.config") + "/aunori/instalacion.json"
               blockLoading: true; printErrors: false }
    function deLosUsos() {
        if ((Estado.ajustes.primer_uso || {}).hecho) return []
        let usos = []
        try { usos = JSON.parse(fUsos.text()).usos || [] } catch (x) { }
        const de = { estudiar: "escuela", oficina: "trabajo", programar: "trabajo", jugar: "juegos" }
        return usos.map(u => de[u]).filter((x, i, l) => x && l.indexOf(x) === i && !yaExiste(x))
    }

    readonly property var plantillas: [
        { id: "escuela", t: "Escuela", i: "libro", d: Idioma.t("Materias con su horario, entregas y apuntes") },
        { id: "trabajo", t: "Trabajo", i: "maletin", d: Idioma.t("Proyectos con su carpeta, pendientes y apps") },
        { id: "medios", t: "Medios", i: "video", d: Idioma.t("Música, video y lo que estás viendo") },
        { id: "juegos", t: "Juegos", i: "mando", d: Idioma.t("Tus juegos y tiendas; perfil Juego y No molestar") }]
    function yaExiste(id) { return (Estado.entornos || []).some(e => e.plantilla === id) }
    function alternar(lista, x) { const l = lista.slice(); const i = l.indexOf(x); if (i >= 0) l.splice(i, 1); else l.push(x); return l }

    function siguiente() { if (paso < 6) paso++; else empezar() }
    function atras() { if (paso > 0) paso-- }

    // ── Empezar: aplicar en orden, sin detenerse por un fallo (cada uno se informa) ──
    function empezar() {
        const l = []
        if (ciudad.trim() && !sinUbicacion) { l.push(["clima", "ubicar", ciudad.trim()]); l.push(["clima", "actualizar"]) }
        const ap = Estado.ajustes.apariencia || {}
        if (paisaje !== Tema.paisaje) l.push(["apariencia", "paisaje", paisaje])
        if (diario !== (ap.diario !== false)) l.push(["apariencia", "diario", diario ? "sí" : "no"])
        if (efectos !== (ap.efectos || "fuerte")) l.push(["apariencia", "luz", efectos])
        entornosNuevos.forEach(p => l.push(["entorno", "crear", p, Idioma.t(plantillas.find(x => x.id === p).t)]))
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
            if (b.errores) Estado.aviso(Idioma.t("Algo de la bienvenida no quedó: {error}", { error: b.errores.split("\n")[0] }))
            if (b.google.length) Estado.abrirAjustes("cuentas", "google")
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

        // Avance: 7 puntos
        Row {
            id: avance
            anchors.horizontalCenter: parent.horizontalCenter; y: 22; spacing: 8
            Repeater { model: 7
                Rectangle { required property int index; height: 8; radius: 4; width: index === b.paso ? 28 : 8
                            color: index <= b.paso ? Tema.acento : Tema.alfa(Tema.textoFuerte, 0.18)
                            Behavior on width { NumberAnimation { duration: Tema.tiempo("paneles"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") } } } }
        }

        Item {
            id: cuerpo
            anchors { top: avance.bottom; topMargin: 22; left: parent.left; right: parent.right; bottom: pie.top; leftMargin: 40; rightMargin: 40; bottomMargin: 12 }

            // 0 · Idioma
            Flickable {
                opacity: b.paso === 0 ? 1 : 0; visible: opacity > 0.01
                Rueda {}
                Behavior on opacity { Mov { clave: "contenido" } }
                transform: Translate { x: b.paso === 0 ? 0 : -14; Behavior on x { Mov { clave: "contenido"; curvaNombre: "entra" } } }
                anchors.fill: parent
                contentWidth: width; contentHeight: colIdioma.implicitHeight
                clip: true; boundsBehavior: Flickable.StopAtBounds
                Column {
                    id: colIdioma
                    width: parent.width; spacing: 10
                    Texto { text: "Hello · Hola · Olá · Ciao · Привет"; estilo: "meta"; color: Tema.textoSecundario }
                    Texto {
                        width: parent.width; wrapMode: Text.WordWrap
                        text: (b.idiomaElegido || Tema.reducido) ? Idioma.t("Selecciona tu idioma") : b._titulosIdioma[b._idxIdioma]
                        estilo: "titulo_vacio"; color: Tema.textoFuerte
                        opacity: (b.idiomaElegido || Tema.reducido) ? 1 : b._opTituloIdioma
                    }
                    Column {
                        width: parent.width; spacing: 8; topPadding: 4
                        Repeater {
                            model: Idioma.disponibles
                            FilaIdioma { width: parent.width; onElegido: b.idiomaElegido = true }
                        }
                    }
                }
            }

            // 1 · Hola
            Flickable {
                opacity: b.paso === 1 ? 1 : 0; visible: opacity > 0.01
                Rueda {}
                Behavior on opacity { Mov { clave: "contenido" } }
                transform: Translate { x: b.paso === 1 ? 0 : (b.paso > 1 ? -14 : 14); Behavior on x { Mov { clave: "contenido"; curvaNombre: "entra" } } }
                anchors.fill: parent
                contentWidth: width; contentHeight: colHola.implicitHeight
                clip: true; boundsBehavior: Flickable.StopAtBounds
                Column {
                    id: colHola
                    width: parent.width; spacing: 14
                    Texto { width: parent.width; wrapMode: Text.WordWrap
                            text: b.nombre ? Idioma.t("Hola, {nombre}", { nombre: b.nombre }) : Idioma.t("Hola"); estilo: "titulo_vacio"; color: Tema.textoFuerte }
                    Texto { width: parent.width; wrapMode: Text.WordWrap; estilo: "base"; color: Tema.texto
                            text: Idioma.t("Bienvenido a Aunori. Son siete pasos cortos y todos se pueden saltar o cambiar después en Ajustes.") }
                    Texto { text: Idioma.t("¿Cómo quieres que te salude? (opcional)"); estilo: "meta"; color: Tema.textoSecundario; topPadding: 6 }
                    Campo { id: cNombre; width: Math.min(320, parent.width); pista: Idioma.t("Tu nombre"); onTextoChanged: b.nombre = texto
                            onAceptado: cCiudad.enfocar() }
                    Texto { text: Idioma.t("¿En qué ciudad estás?"); estilo: "meta"; color: Tema.textoSecundario; topPadding: 6 }
                    Texto { width: parent.width; wrapMode: Text.WordWrap; estilo: "meta"; color: Tema.textoTenue
                            text: Idioma.t("Con ella el fondo sigue el sol de verdad y ves el clima. Solo se guarda en este equipo.") }
                    Row { spacing: 10
                        Campo { id: cCiudad; width: Math.max(200, Math.min(440, cuerpo.width - sinUbic.width - 10)); icono: "casa"; enabled: !b.sinUbicacion; pista: Idioma.t("Por ejemplo: Guadalajara")
                                onTextoChanged: b.ciudad = texto; onAceptado: b.siguiente() }
                        Chip { id: sinUbic; texto: Idioma.t("Sin ubicación"); icono: b.sinUbicacion ? "hecho" : "cerrar"; anchors.verticalCenter: parent.verticalCenter
                               onPulsado: b.sinUbicacion = !b.sinUbicacion } }
                    Texto { visible: b.sinUbicacion; width: parent.width; wrapMode: Text.WordWrap; text: Idioma.t("El clima queda apagado y el sol sigue horas fijas."); estilo: "meta"; color: Tema.textoSecundario }
                }
            }

            // 2 · Red (con Flickable para que la tarjeta de clave nunca tape los botones)
            Flickable {
                opacity: b.paso === 2 ? 1 : 0; visible: opacity > 0.01
                Rueda {}
                Behavior on opacity { Mov { clave: "contenido" } }
                transform: Translate { x: b.paso === 2 ? 0 : (b.paso > 2 ? -14 : 14); Behavior on x { Mov { clave: "contenido"; curvaNombre: "entra" } } }
                anchors.fill: parent
                contentWidth: width; contentHeight: red.implicitHeight
                clip: true; boundsBehavior: Flickable.StopAtBounds
                Column {
                    id: red
                    width: parent.width; spacing: 12
                    readonly property var wifi: (Networking.devices ? Networking.devices.values : []).find(d => d.type === DeviceType.Wifi) || null
                    readonly property var conectada: wifi && wifi.networks ? wifi.networks.values.find(n => n.connected) || null : null
                    Texto { text: Idioma.t("Red"); estilo: "titulo_vacio"; color: Tema.textoFuerte }
                    Texto { width: parent.width; wrapMode: Text.WordWrap; estilo: "base"; color: Tema.texto
                            text: red.conectada ? Idioma.t("Ya tienes red: {red}. Puedes seguir.", { red: red.conectada.name })
                                : !red.wifi ? Idioma.t("Este equipo no tiene Wi-Fi: con cable ya hay red. Puedes seguir.")
                                : Idioma.t("Elige tu red Wi-Fi. Si estás con cable o ya tienes red, sigue.") }
                    RedesWifi { visible: !!red.wifi; width: red.width; wifi: red.wifi; activo: b.paso === 2 && b.abierto; max: 6 }
                }
            }

            // 3 · Paisaje
            Flickable {
                opacity: b.paso === 3 ? 1 : 0; visible: opacity > 0.01
                Rueda {}
                Behavior on opacity { Mov { clave: "contenido" } }
                transform: Translate { x: b.paso === 3 ? 0 : (b.paso > 3 ? -14 : 14); Behavior on x { Mov { clave: "contenido"; curvaNombre: "entra" } } }
                anchors.fill: parent
                contentWidth: width; contentHeight: colPaisaje.implicitHeight
                clip: true; boundsBehavior: Flickable.StopAtBounds
                Column {
                    id: colPaisaje
                    width: parent.width; spacing: 14
                    Texto { text: Idioma.t("Paisaje"); estilo: "titulo_vacio"; color: Tema.textoFuerte }
                    Texto { width: parent.width; wrapMode: Text.WordWrap; estilo: "base"; color: Tema.texto
                            text: Idioma.t("El fondo vive: cambia con la hora y con el clima, y de él salen los colores de todo.") }
                    Flow {
                        width: parent.width; spacing: 12
                        Repeater {
                            model: ["tierra", "pradera", "bosque", "mar"]
                            MiniPaisaje { required property string modelData; width: (cuerpo.width - 36) / 4
                                          datos: b.datosPaisajes[modelData] || {}; elegido: b.paisaje === modelData; onPulsado: b.paisaje = modelData }
                        }
                    }
                    Row { spacing: 12
                        Texto { text: Idioma.t("Cambia cada día"); estilo: "control"; color: Tema.textoFuerte; anchors.verticalCenter: parent.verticalCenter }
                        Interruptor { encendido: b.diario; onCambiado: x => b.diario = x } }
                    Flow { width: parent.width; spacing: 12
                        Texto { text: Idioma.t("Efectos"); estilo: "control"; color: Tema.textoFuerte; height: segEf.implicitHeight; verticalAlignment: Text.AlignVCenter }
                        Segmentado { id: segEf; opciones: [Idioma.t("Fuerte"), Idioma.t("Equilibrado"), Idioma.t("Suave"), Idioma.t("Ninguno")]
                                     actual: Math.max(0, ["fuerte", "equilibrado", "suave", "ninguno"].indexOf(b.efectos))
                                     onElegido: i => b.efectos = ["fuerte", "equilibrado", "suave", "ninguno"][i] } }
                }
            }

            // 4 · Para qué lo usarás
            Flickable {
                opacity: b.paso === 4 ? 1 : 0; visible: opacity > 0.01
                Rueda {}
                Behavior on opacity { Mov { clave: "contenido" } }
                transform: Translate { x: b.paso === 4 ? 0 : (b.paso > 4 ? -14 : 14); Behavior on x { Mov { clave: "contenido"; curvaNombre: "entra" } } }
                anchors.fill: parent
                contentWidth: width; contentHeight: colUsos.implicitHeight
                clip: true; boundsBehavior: Flickable.StopAtBounds
                Column {
                    id: colUsos
                    width: parent.width; spacing: 12
                    Texto { text: Idioma.t("Para qué lo usarás"); estilo: "titulo_vacio"; color: Tema.textoFuerte }
                    Texto { width: parent.width; wrapMode: Text.WordWrap; estilo: "base"; color: Tema.texto
                            text: Idioma.t("«Personal» ya está. Agrega los ámbitos que quieras: llegan vacíos, con sugerencias en su Inicio. Se pueden agregar o borrar después.") }
                    Repeater {
                        model: b.plantillas
                        Rectangle {
                            required property var modelData
                            readonly property bool ya: b.yaExiste(modelData.id)
                            readonly property bool marcado: ya || b.entornosNuevos.indexOf(modelData.id) >= 0
                            width: parent.width; height: Math.max(56, colPl.implicitHeight + 16); radius: 16
                            Toque { pulsado: ze.pressed; hundir: 0.98 }   // el toque de Aunori (04 §1.8)
                            color: marcado ? Tema.alfa(Tema.acento, 0.16) : (ze.containsMouse ? Tema.alfa(Tema.textoFuerte, 0.06) : Tema.alfa(Tema.tinte, 0.05))
                            Behavior on color { MovColor { clave: "hover" } }
                            border.width: 1; border.color: marcado ? Tema.alfa(Tema.acento, 0.6) : Tema.alfa(Tema.bordeVidrio, 0.4)
                            Behavior on border.color { MovColor { clave: "hover" } }
                            Row { x: 14; width: parent.width - 56; spacing: 12; anchors.verticalCenter: parent.verticalCenter
                                Icono { nombre: modelData.i; lado: 24; anchors.verticalCenter: parent.verticalCenter }
                                Column { id: colPl; width: parent.width - 36; anchors.verticalCenter: parent.verticalCenter
                                    Texto { width: parent.width; wrapMode: Text.WordWrap
                                            text: ya ? Idioma.t("{nombre} · ya lo tienes", { nombre: Idioma.t(modelData.t) }) : Idioma.t(modelData.t)
                                            estilo: "control"; color: Tema.textoFuerte }
                                    Texto { width: parent.width; wrapMode: Text.WordWrap; text: modelData.d; estilo: "meta"; color: Tema.textoSecundario } } }
                            Icono { visible: marcado; nombre: "hecho"; lado: 18; anchors.right: parent.right; anchors.rightMargin: 16; anchors.verticalCenter: parent.verticalCenter }
                            MouseArea { id: ze; anchors.fill: parent; hoverEnabled: true; enabled: !ya; cursorShape: Qt.PointingHandCursor
                                        onClicked: b.entornosNuevos = b.alternar(b.entornosNuevos, modelData.id) }
                        }
                    }
                }
            }

            // 5 · Cuentas
            Flickable {
                opacity: b.paso === 5 ? 1 : 0; visible: opacity > 0.01
                Rueda {}
                Behavior on opacity { Mov { clave: "contenido" } }
                transform: Translate { x: b.paso === 5 ? 0 : (b.paso > 5 ? -14 : 14); Behavior on x { Mov { clave: "contenido"; curvaNombre: "entra" } } }
                anchors.fill: parent
                contentWidth: width; contentHeight: colCuentas.implicitHeight
                clip: true; boundsBehavior: Flickable.StopAtBounds
                Column {
                    id: colCuentas
                    width: parent.width; spacing: 12
                    Texto { text: Idioma.t("Cuentas (opcional)"); estilo: "titulo_vacio"; color: Tema.textoFuerte }
                    Texto { width: parent.width; wrapMode: Text.WordWrap; estilo: "base"; color: Tema.texto
                            text: Estado.googleConectada ? Idioma.t("Google ya está conectado: tu agenda, pendientes y carpetas se ven igual en el teléfono. Sus servicios se eligen en Ajustes › Cuentas.")
                                                         : Idioma.t("Google sirve para ver lo mismo en el teléfono. Al terminar te llevo a conectarlo, paso a paso.") }
                    Flow { width: parent.width; spacing: 8; visible: !Estado.googleConectada
                        Repeater { model: [["calendar", "Calendar"], ["tasks", "Tasks"], ["drive", "Drive"], ["gmail", Idioma.t("Gmail (solo avisos)")]]
                            Chip { required property var modelData; texto: modelData[1]; icono: b.google.indexOf(modelData[0]) >= 0 ? "hecho" : "mas"
                                   onPulsado: b.google = b.alternar(b.google, modelData[0]) } } }
                }
            }

            // 6 · Listo
            Flickable {
                opacity: b.paso === 6 ? 1 : 0; visible: opacity > 0.01
                Rueda {}
                Behavior on opacity { Mov { clave: "contenido" } }
                transform: Translate { x: b.paso === 6 ? 0 : 14; Behavior on x { Mov { clave: "contenido"; curvaNombre: "entra" } } }
                anchors.fill: parent
                contentWidth: width; contentHeight: colListo.implicitHeight
                clip: true; boundsBehavior: Flickable.StopAtBounds
                Column {
                    id: colListo
                    width: parent.width; spacing: 10
                    Texto { width: parent.width; wrapMode: Text.WordWrap
                            text: b.nombre ? Idioma.t("Listo, {nombre}", { nombre: b.nombre }) : Idioma.t("Listo"); estilo: "titulo_vacio"; color: Tema.textoFuerte }
                    Repeater {
                        model: {
                            const nomPaisaje = ({ tierra: Idioma.t("Ámbar"), pradera: Idioma.t("Flor"), bosque: Idioma.t("Bosque"), mar: Idioma.t("Mar"), montana: Idioma.t("Cielo") })[b.paisaje] || ""
                            const nomEfectos = ({ fuerte: Idioma.t("fuerte"), equilibrado: Idioma.t("equilibrado"), suave: Idioma.t("suave"), ninguno: Idioma.t("ninguno") })[b.efectos] || b.efectos
                            const listaEnt = (Estado.entornos || []).map(e => e.nombre)
                                .concat(b.entornosNuevos.map(x => Idioma.t(b.plantillas.find(p => p.id === x).t)))
                                .filter((n, i, l) => l.indexOf(n) === i).join(", ")
                            return [
                                Idioma.t("Idioma: {idioma}", { idioma: Idioma.nombreDe(Idioma.codigo) }),
                                (b.sinUbicacion || !b.ciudad.trim()) ? Idioma.t("Ciudad: sin ubicación") : Idioma.t("Ciudad: {ciudad}", { ciudad: b.ciudad.trim() }),
                                b.diario ? Idioma.t("Paisaje: {paisaje}, cambia cada día · efectos {efectos}", { paisaje: nomPaisaje, efectos: nomEfectos })
                                         : Idioma.t("Paisaje: {paisaje} · efectos {efectos}", { paisaje: nomPaisaje, efectos: nomEfectos }),
                                Idioma.t("Entornos: {lista}", { lista: listaEnt }),
                                Estado.googleConectada ? Idioma.t("Google: conectado")
                                    : b.google.length ? Idioma.t("Google: {servicios} (al terminar, a conectar)", { servicios: b.google.join(", ") })
                                    : Idioma.t("Google: después")
                            ]
                        }
                        Row { required property string modelData; width: parent.width; spacing: 10
                            Icono { nombre: "hecho"; lado: 16; anchors.verticalCenter: parent.verticalCenter }
                            Texto { width: parent.width - 26; wrapMode: Text.WordWrap; text: modelData; estilo: "base"; color: Tema.texto } }
                    }
                    Texto { width: parent.width; wrapMode: Text.WordWrap; topPadding: 8; estilo: "meta"; color: Tema.textoSecundario
                            text: Idioma.t("Todo se cambia después en Ajustes (Super + I). Los atajos están en Super + F8.") }
                }
            }
        }

        // Pie: Atrás · Saltar este paso · Siguiente / Empezar
        Row {
            id: pie
            anchors { bottom: parent.bottom; bottomMargin: 24; right: parent.right; rightMargin: 32 }
            spacing: 10
            Boton { tipo: "secundario"; texto: Idioma.t("Atrás"); visible: b.paso > 0; onPulsado: b.atras() }
            Boton { tipo: "secundario"; texto: Idioma.t("Saltar este paso"); visible: b.paso < 6 && b.paso > 1
                    onPulsado: {
                        if (b.paso === 3) { const ap = Estado.ajustes.apariencia || {}; b.paisaje = Tema.paisaje; b.diario = ap.diario !== false; b.efectos = ap.efectos || "fuerte" }
                        if (b.paso === 4) b.entornosNuevos = b.deLosUsos()
                        if (b.paso === 5) b.google = []
                        b.siguiente()
                    } }
            Boton { texto: b.paso < 6 ? Idioma.t("Siguiente") : (b.aplicando ? Idioma.t("Preparando…") : Idioma.t("Empezar")); enabled: !b.aplicando; onPulsado: b.siguiente() }
        }
        Boton { anchors { bottom: parent.bottom; bottomMargin: 24; left: parent.left; leftMargin: 32 }
                visible: b.paso === 0 || b.paso === 1; tipo: "secundario"; texto: Idioma.t("Saltar la bienvenida")
                onPulsado: { b.google = []; b.ciudad = ""; cCiudad.texto = ""; b.paso = 6 } }
    }
}
