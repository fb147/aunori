// SPDX-License-Identifier: GPL-3.0-or-later
// Lista de redes Wi-Fi, la misma en el Centro de control y en Ajustes › Red:
// - el orden no salta: se reordena cada pocos segundos y nunca con el puntero encima ni escribiendo;
//   las filas se conservan (ScriptModel), así nada de lo que se ve se rehace;
// - la contraseña se escribe en una tarjeta aparte, encima de la lista, con un ojo para verla;
//   mientras se escribe se deja de buscar redes;
// - cada intento se ve: «Conectando…» con su pulso, «Conectado», o qué falló y qué hacer.
import QtQuick
import Quickshell
import Quickshell.Networking
import qs.comun

Column {
    id: r
    property var wifi
    property bool activo: true               // a la vista: busca redes
    property int max: 14
    property bool conOlvidar: false          // Ajustes: «Olvidar» en las guardadas
    spacing: 8

    property var pidiendo: null              // la red que espera su contraseña
    property var intentando: null            // la red que se está conectando
    property string aviso: ""                // lo que pasó con el último intento
    property bool avisoMalo: false

    Binding { target: r.wifi; property: "scannerEnabled"; value: r.activo && !r.pidiendo; when: !!r.wifi }
    onActivoChanged: if (!activo) { pidiendo = null; aviso = "" }

    function pideClave(x) {
        const s = x.security
        return s !== WifiSecurityType.Open && s !== WifiSecurityType.Owe && s !== WifiSecurityType.Unknown
    }
    function conectar(x) {
        aviso = ""
        if (x.known || !pideClave(x)) { intentando = x; x.connect() }
        else { pidiendo = x; clave.texto = ""; clave.verClave = false; clave.enfocar() }
    }
    function unirse() {
        if (!pidiendo || clave.texto.length < 8) { clave.error = Idioma.t("Las contraseñas de Wi-Fi tienen al menos 8 caracteres."); return }
        clave.error = ""
        intentando = pidiendo
        pidiendo.connectWithPsk(clave.texto)
        pidiendo = null
    }

    // el intento en curso: éxito, fallo o silencio
    Connections {
        target: r.intentando
        ignoreUnknownSignals: true
        function onConnectedChanged() {
            if (r.intentando && r.intentando.connected) { r.aviso = Idioma.t("Conectado a «{nombre}».", { nombre: r.intentando.name }); r.avisoMalo = false; r.intentando = null; espera.stop() }
        }
        function onConnectionFailed(motivo) {
            const x = r.intentando
            r.intentando = null; espera.stop(); r.avisoMalo = true
            if (motivo === ConnectionFailReason.NoSecrets || motivo === ConnectionFailReason.WifiClientFailed || motivo === ConnectionFailReason.WifiAuthTimeout) {
                r.aviso = Idioma.t("La contraseña de «{nombre}» no es correcta. Revísala con el ojo e inténtalo otra vez.", { nombre: x.name })
                if (r.pideClave(x)) { r.pidiendo = x; clave.enfocar() }
            } else if (motivo === ConnectionFailReason.WifiNetworkLost) {
                r.aviso = Idioma.t("«{nombre}» dejó de verse. Acércate al módem o inténtalo en un momento.", { nombre: x.name })
            } else {
                r.aviso = Idioma.t("No se pudo conectar a «{nombre}». Inténtalo otra vez.", { nombre: x.name })
            }
        }
    }
    onIntentandoChanged: if (intentando) espera.restart()
    Timer { id: espera; interval: 30000
            onTriggered: if (r.intentando && !r.intentando.connected) { r.avisoMalo = true; r.aviso = Idioma.t("«{nombre}» no respondió. Inténtalo otra vez.", { nombre: r.intentando.name }); r.intentando = null } }

    // ── el orden: quieto mientras se mira o se escribe ──
    property var orden: []
    function reordenar() {
        const v = r.wifi && r.wifi.networks ? r.wifi.networks.values.slice() : []
        orden = v.sort((a, b) => (b.connected - a.connected) || (b.known - a.known) || (b.signalStrength - a.signalStrength)).slice(0, r.max)
    }
    readonly property bool quieto: !!r.pidiendo || mirar.hovered || !!r.intentando
    Timer { interval: 4000; repeat: true; running: r.activo && !r.quieto; triggeredOnStart: true; onTriggered: r.reordenar() }
    // las redes que aparecen o se van sí se notan, pero al final y sin mover las demás
    Connections {
        target: r.wifi ? r.wifi.networks : null
        ignoreUnknownSignals: true
        function onValuesChanged() {
            const v = r.wifi.networks.values
            if (!r.quieto && r.orden.length === 0) { r.reordenar(); return }
            const siguen = r.orden.filter(x => v.indexOf(x) >= 0)
            const nuevas = v.filter(x => siguen.indexOf(x) < 0).sort((a, b) => b.signalStrength - a.signalStrength)
            r.orden = siguen.concat(nuevas).slice(0, r.max)
        }
    }
    ScriptModel { id: modelo; values: r.orden }

    // ── la contraseña, aparte ──
    Rectangle {
        width: r.width; radius: 16
        height: r.pidiendo ? cont.implicitHeight + 24 : 0
        visible: height > 0; clip: true
        color: Tema.mezcla(Tema.vidrioElevado, Tema.acento, 0.10)
        border.width: 1; border.color: Tema.alfa(Tema.acento2, 0.45)
        Behavior on height { NumberAnimation { duration: Tema.tiempo("paneles"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") } }
        Column {
            id: cont
            x: 12; y: 12; width: parent.width - 24; spacing: 8
            Texto { width: parent.width; wrapMode: Text.WordWrap; estilo: "control"; font.weight: 700; color: Tema.textoFuerte
                    text: r.pidiendo ? Idioma.t("Contraseña de «{nombre}»", { nombre: r.pidiendo.name }) : "" }
            Campo { id: clave; width: parent.width; secreto: true; pista: Idioma.t("Escríbela aquí")
                    onAceptado: r.unirse(); alTeclear: ev => { if (ev.key === Qt.Key_Escape) { r.pidiendo = null; ev.accepted = true } } }
            Row {
                anchors.right: parent.right; spacing: 8
                Boton { mini: true; tipo: "secundario"; texto: Idioma.t("Cancelar"); onPulsado: { r.pidiendo = null; clave.error = "" } }
                Boton { mini: true; texto: Idioma.t("Unirse"); onPulsado: r.unirse() }
            }
        }
    }

    // ── lo que pasó ──
    Rectangle {
        width: r.width; radius: 12
        height: r.aviso && !r.pidiendo ? avisoTexto.implicitHeight + 16 : (r.aviso ? avisoTexto.implicitHeight + 16 : 0)
        visible: r.aviso !== ""
        color: Tema.alfa(r.avisoMalo ? Tema.error : Tema.exito, 0.14)
        border.width: 1; border.color: Tema.alfa(r.avisoMalo ? Tema.error : Tema.exito, 0.4)
        Texto { id: avisoTexto; x: 12; y: 8; width: parent.width - 24; wrapMode: Text.WordWrap; estilo: "meta"
                color: Tema.textoFuerte; text: r.aviso }
    }

    // ── las redes ──
    Column {
        width: r.width; spacing: 6
        HoverHandler { id: mirar }
        Repeater {
            model: modelo
            Rectangle {
                id: f
                required property var modelData
                readonly property bool conectando: modelData === r.intentando
                    || (!modelData.connected && modelData.state === ConnectionState.Connecting)
                readonly property bool soltando: modelData.state === ConnectionState.Disconnecting
                // angosta (escala 2.0, texto grande, Ajustes junto a otra ventana): los botones bajan y el nombre se lee entero
                readonly property bool apilada: width - 40 - acciones.width - 20 < Math.min(170, Math.max(nombreT.implicitWidth, estadoT.implicitWidth))
                width: parent.width; height: apilada ? textosRed.height + acciones.height + 26 : 52; radius: 14
                color: Tema.alfa(f.conectando ? Tema.acento : Tema.tinte, modelData.connected ? 0.14 : (f.conectando ? 0.12 : (z.hovered ? 0.09 : 0.04)))
                Behavior on color { MovColor { clave: "hover" } }
                Icono {
                    id: ic; x: 12; y: f.apilada ? 14 : (f.height - height) / 2; nombre: "wifi"; lado: 18
                    opacity: f.conectando ? 1 : 0.4 + 0.6 * f.modelData.signalStrength
                    // mientras conecta, late: se nota que algo pasa
                    SequentialAnimation on scale {
                        running: f.conectando && Tema.nivel !== "ninguno"; loops: Animation.Infinite
                        NumberAnimation { to: 1.10; duration: Tema.tiempo("anillo") / 2; easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
                        NumberAnimation { to: 1.0; duration: Tema.tiempo("anillo") / 2; easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
                        onRunningChanged: if (!running) ic.scale = 1
                    }
                }
                Column {
                    id: textosRed
                    x: 40; y: f.apilada ? 10 : (f.height - height) / 2
                    width: f.apilada ? parent.width - 52 : parent.width - 40 - acciones.width - 20
                    Texto { id: nombreT; width: parent.width; elide: Text.ElideRight; text: f.modelData.name || Idioma.t("Sin nombre")
                            estilo: "control"; font.weight: f.modelData.connected ? 700 : 500; color: Tema.textoFuerte }
                    Texto { id: estadoT; width: parent.width; elide: Text.ElideRight; estilo: "meta"
                            color: f.conectando ? Tema.acento2 : Tema.textoSecundario
                            text: f.conectando ? Idioma.t("Conectando…") : f.soltando ? Idioma.t("Desconectando…")
                                : f.modelData.connected ? Idioma.t("Conectado")
                                : (f.modelData.known ? Idioma.t("Guardada") : (r.pideClave(f.modelData) ? Idioma.t("Con contraseña") : Idioma.t("Abierta"))) }
                }
                Row {
                    id: acciones
                    x: f.apilada ? 40 : parent.width - width - 10
                    y: f.apilada ? textosRed.y + textosRed.height + 6 : (f.height - height) / 2; spacing: 6
                    Boton { mini: true; tipo: "secundario"; texto: Idioma.t("Olvidar"); visible: r.conOlvidar && f.modelData.known && !f.conectando
                            onPulsado: f.modelData.forget() }
                    Boton { mini: true; tipo: f.modelData.connected || f.conectando ? "secundario" : "principal"
                            texto: f.conectando ? Idioma.t("Cancelar") : (f.modelData.connected ? Idioma.t("Desconectar") : Idioma.t("Conectar"))
                            enabled: !f.soltando
                            onPulsado: {
                                if (f.conectando) { f.modelData.disconnect(); r.intentando = null; r.aviso = "" }
                                else if (f.modelData.connected) f.modelData.disconnect()
                                else r.conectar(f.modelData)
                            } }
                }
                HoverHandler { id: z }   // la fila sigue encendida sobre su botón
            }
        }
    }
    // con solo la conectada, sigue buscando las demás
    Texto { visible: r.orden.length <= 1; estilo: "base"; color: Tema.textoSecundario
            text: !r.wifi ? Idioma.t("Este equipo no tiene Wi-Fi.") : Networking.wifiEnabled ? Idioma.t("Buscando redes…") : Idioma.t("El Wi-Fi está apagado.") }
}
