// SPDX-License-Identifier: GPL-3.0-or-later
// Centro de control (05 §4): mosaicos en dos columnas, deslizadores de volumen y brillo, perfil de
// energía con su motivo, tarjeta del reproductor y pie (lápiz y engrane). Los cambios van al motor
// (aunori <área> …) y el mosaico cambia cuando el sistema lo confirma: Wi-Fi y Bluetooth por eventos;
// luz nocturna, modo avión, perfil y brillo se vuelven a leer al terminar cada orden.
import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Services.Pipewire
import Quickshell.Networking
import Quickshell.Bluetooth
import qs.comun
import qs.controles

Item {
    id: c
    property string pantalla
    property string detalle: ""               // "" · red · bt · luz · nm
    implicitHeight: detalle ? det.implicitHeight : todo.implicitHeight

    // ── Estado del sistema ──────────────────────────────────────────────────────────────
    readonly property var wifi: (Networking.devices ? Networking.devices.values : []).find(d => d.type === DeviceType.Wifi) || null
    readonly property var red: wifi && wifi.networks ? wifi.networks.values.find(n => n.connected) || null : null
    readonly property var adaptador: Bluetooth.defaultAdapter
    readonly property var conectados: adaptador ? adaptador.devices.values.filter(d => d.connected) : []
    readonly property var salida: Pipewire.defaultAudioSink
    PwObjectTracker { objects: [c.salida] }

    property bool editando: false
    readonly property var visibles: (Estado.ajustes.apariencia || {}).mosaicos || ["wifi", "bt", "nm", "luz"]
    readonly property var catalogo: ["wifi", "bt", "nm", "luz", "avion", "vpn", "microfono", "punto", "ecualizador", "perfil", "desechable", "despierto"]
    readonly property var ocultos: catalogo.filter(x => visibles.indexOf(x) < 0)
    readonly property var nombres: ({ wifi: "Wi-Fi", bt: "Bluetooth", nm: "No molestar", luz: "Luz nocturna", avion: "Modo avión",
        vpn: "VPN", microfono: "Micrófono", punto: "Punto de acceso", ecualizador: "Ecualizador", perfil: "Perfil", desechable: "Desechable", despierto: "No dormir" })
    function guardarMosaicos(l) { Estado.orden(["apariencia", "mosaicos", l.join(",")]) }
    function mover(i, d) { const l = visibles.slice(); l.splice(i + d, 0, l.splice(i, 1)[0]); guardarMosaicos(l) }
    readonly property var entrada: Pipewire.defaultAudioSource
                                   || Pipewire.nodes.values.find(n => n.audio && !n.isStream && !n.isSink) || null   // sin entrada elegida, la primera
    PwObjectTracker { objects: [c.entrada] }
    readonly property var mosaico: ({ wifi: mWifi, bt: mBt, nm: mNm, luz: mLuz, avion: mAvion, vpn: mVpn, microfono: mMic,
        punto: mPunto, ecualizador: mEcu, perfil: mPerfil, desechable: mDes, despierto: mDesp })

    Component { id: mWifi; Mosaico {
        icono: "wifi"; titulo: "Wi-Fi"; conDetalle: true
        disponible: !!c.wifi || Estado.hayWifi; motivo: "No hay tarjeta de Wi-Fi"
        encendido: Networking.wifiEnabled; espera: !!c.esperando.wifi && Networking.wifiEnabled !== !!c.esperando.wifiQuiere
        estado: !Networking.wifiEnabled ? "Apagado" : (c.red ? c.red.name : "Sin conectar")
        onAlternar: { c.esperando = Object.assign({}, c.esperando, { wifiQuiere: !Networking.wifiEnabled }); c.pedir("wifi", ["red", "wifi", Networking.wifiEnabled ? "no" : "sí"]) }
        onDetalle: c.detalle = "red" } }
    Component { id: mBt; Mosaico {
        icono: "bluetooth"; titulo: "Bluetooth"; conDetalle: true
        disponible: !!c.adaptador; motivo: "No hay Bluetooth"
        encendido: !!c.adaptador && c.adaptador.enabled
        espera: !!c.esperando.bt
        estado: !encendido ? "Apagado" : (c.conectados.length ? (c.conectados.length === 1 ? c.conectados[0].name : c.conectados.length + " conectados") : "Ninguno")
        onAlternar: c.pedir("bt", ["bt", "encendido", encendido ? "no" : "sí"])
        onDetalle: c.detalle = "bt" } }
    Component { id: mNm; Mosaico {
        icono: "luna"; titulo: "No molestar"; encendido: Avisos.noMolestar; conDetalle: true; onDetalle: c.detalle = "nm"
        estado: Avisos.noMolestar ? (Avisos.noMolestarHasta ? "Hasta las " + Avisos.noMolestarHasta : "Activado") : "Desactivado"
        onAlternar: c.pedir("nm", ["avisos", "no-molestar", Avisos.noMolestar ? "no" : "sí"]) } }
    Component { id: mLuz; Mosaico {
        icono: "sol"; titulo: "Luz nocturna"; encendido: c.leido.luz === "1"; espera: !!c.esperando.luz; conDetalle: true; onDetalle: c.detalle = "luz"
        readonly property string apagar: ((Estado.ajustes.pantalla || {}).noche || {}).apagar || ""
        estado: encendido ? (apagar ? "Hasta las " + apagar.slice(11, 16) : "Más cálida") : "Apagada"
        onAlternar: c.pedir("luz", ["pantalla", "luz-nocturna", encendido ? "no" : "sí"]) } }
    Component { id: mAvion; Mosaico {
        icono: "avion"; titulo: "Modo avión"; encendido: c.leido.avion === "1"; espera: !!c.esperando.avion
        estado: encendido ? "Sin radios" : "Desactivado"
        onAlternar: c.pedir("avion", ["red", "avion", encendido ? "no" : "sí"]) } }
    Component { id: mVpn; Mosaico {
        icono: "escudo"; titulo: "VPN"; encendido: Number(c.leido.vpnon || 0) > 0
        disponible: (c.leido.vpn || "") !== ""; motivo: "No hay una VPN configurada"
        estado: encendido ? c.leido.vpn : "Desconectada"
        onAlternar: c.pedir("vpn", ["red", "vpn", encendido ? "no" : "sí"]) } }
    Component { id: mMic; Mosaico {
        icono: "microfono"; titulo: "Micrófono"
        disponible: !!(c.entrada && c.entrada.audio); motivo: "No hay micrófono"
        encendido: !!(c.entrada && c.entrada.audio) && !c.entrada.audio.muted
        estado: encendido ? "Escucha" : "Silenciado"
        // por el motor: queda en el registro y se puede deshacer
        onAlternar: c.pedir("microfono", ["sonido", "microfono", encendido ? "sí" : "no"]) } }
    Component { id: mPunto; Mosaico { icono: "wifi"; titulo: "Punto de acceso"; disponible: false; motivo: "Aún no está en Aunori: usa nm-connection-editor" } }
    Component { id: mEcu; Mosaico { icono: "ecualizador"; titulo: "Ecualizador"; disponible: false; motivo: "Aún no está en Aunori" } }
    Component { id: mPerfil; Mosaico {
        icono: "rayo"; titulo: "Energía"; encendido: c.perfilActual !== 1; espera: !!c.esperando.perfil
        disponible: c.leido.perfil !== undefined && c.leido.perfil !== ""; motivo: "Falta power-profiles-daemon"
        estado: ["Ahorro", "Equilibrado", "Rendimiento"][c.perfilActual]
        onAlternar: c.pedir("perfil", ["energia", "siguiente"]) } }
    Component { id: mDesp; Mosaico {
        icono: "sol"; titulo: "No dormir"; encendido: !!c.leido.despierto; espera: !!c.esperando.despierto
        estado: c.leido.despierto ? "Hasta las " + c.leido.despierto : "Apagado"
        onAlternar: c.pedir("despierto", ["energia", "no-dormir", "alternar"]) } }
    Component { id: mDes; Mosaico { icono: "desechable"; titulo: "Desechable"; disponible: false; motivo: "Aún no está en Aunori" } }
    Timer { id: relectura; interval: 1500; onTriggered: lector.running = true }

    property var leido: ({})                  // { luz, avion, perfil, brillo, vpn, vpnon }
    property var esperando: ({})              // mosaicos pedidos sin confirmar
    Process {
        id: lector
        command: ["sh", "-c", "pgrep -x hyprsunset >/dev/null && echo luz=1 || echo luz=0; "
                  + "rfkill -n -o SOFT | grep -qx unblocked && echo avion=0 || echo avion=1; "
                  + "echo perfil=$(powerprofilesctl get 2>/dev/null); "
                  + "systemctl --user -q is-active aunori-no-dormir && echo despierto=$(cat \"$XDG_RUNTIME_DIR/aunori/no-dormir-hasta\" 2>/dev/null || echo sí); "
                  + "brightnessctl -m 2>/dev/null | cut -d, -f4 | tr -d % | sed 's/^/brillo=/'; "
                  + "echo vpn=$(nmcli -t -f NAME,TYPE connection show 2>/dev/null | grep -E ':(vpn|wireguard)$' | head -1 | cut -d: -f1); "
                  + "echo vpnon=$(nmcli -t -f TYPE connection show --active 2>/dev/null | grep -cE '^(vpn|wireguard)$')"]
        stdout: StdioCollector { onStreamFinished: {
            const r = {}
            text.trim().split("\n").forEach(l => { const i = l.indexOf("="); if (i > 0) r[l.slice(0, i)] = l.slice(i + 1) })
            c.leido = r; c.esperando = ({})
        } }
    }
    Component.onCompleted: lector.running = true

    // Una orden al motor; al terminar se vuelve a leer (y si falló, su mensaje se muestra)
    Process {
        id: orden
        property var cola: []
        stderr: StdioCollector { id: err }
        stdout: StdioCollector { id: out }
        onExited: code => {
            if (code !== 0) Avisos.propio((out.text + err.text).trim() || "No se pudo.", "", null, "Centro de control")
            lector.running = true
            if (cola.length) { command = cola[0]; cola = cola.slice(1); running = true }
        }
    }
    function pedir(clave, args) {
        const e = Object.assign({}, esperando); e[clave] = true; esperando = e
        const cmd = ["aunori"].concat(args, ["--origen", "shell"])
        if (orden.running) orden.cola = orden.cola.concat([cmd]); else { orden.command = cmd; orden.running = true }
    }
    readonly property var perfiles: ["ahorro", "equilibrado", "rendimiento"]
    readonly property int perfilActual: ({ "power-saver": 0, "balanced": 1, "performance": 2 })[leido.perfil] ?? 1

    // ── Vista principal ─────────────────────────────────────────────────────────────────
    Column {
        id: todo
        width: parent.width
        spacing: 14
        visible: c.detalle === ""

        // Mosaicos visibles en su orden (09 §3.4). En edición: contorno, (−) (no en el último),
        // flechas para ordenar y, debajo, los ocultos con (+).
        Grid {
            id: rejilla
            columns: 2; columnSpacing: 10; rowSpacing: 10
            width: parent.width
            readonly property real celda: (width - 10) / 2
            Repeater {
                model: c.visibles
                Item {
                    id: hueco
                    required property string modelData
                    required property int index
                    width: rejilla.celda; height: carga.height
                    Loader { id: carga; width: parent.width; sourceComponent: c.mosaico[hueco.modelData] || null
                             enabled: !c.editando }
                    Rectangle {
                        visible: c.editando
                        anchors.fill: parent; radius: 18; color: "transparent"
                        border.width: 1; border.color: Tema.alfa(Tema.acento, 0.75)
                        MouseArea { anchors.fill: parent }
                    }
                    BotonRedondo { visible: c.editando && c.visibles.length > 1; x: -7; y: -7; icono: "menos"; peligro: true
                                   onPulsado: c.guardarMosaicos(c.visibles.filter(x => x !== hueco.modelData)) }
                    Row {
                        visible: c.editando
                        anchors { right: parent.right; top: parent.top; rightMargin: -5; topMargin: -7 }
                        spacing: 4
                        BotonRedondo { visible: hueco.index > 0; icono: "atras"; onPulsado: c.mover(hueco.index, -1) }
                        BotonRedondo { visible: hueco.index < c.visibles.length - 1; icono: "adelante"; onPulsado: c.mover(hueco.index, 1) }
                    }
                }
            }
        }
        Column {
            visible: c.editando && c.ocultos.length > 0
            width: parent.width; spacing: 8
            Texto { text: "Ocultos · clic para agregar"; estilo: "meta"; font.weight: 700; color: Tema.textoSecundario }
            Flow {
                width: parent.width; spacing: 6
                Repeater {
                    model: c.ocultos
                    Chip { required property string modelData; icono: "mas"; texto: c.nombres[modelData]
                           onPulsado: c.guardarMosaicos(c.visibles.concat([modelData])) }
                }
            }
        }

        Deslizador {
            opacity: c.editando ? 0.35 : 1; enabled: !c.editando
            width: parent.width; tipo: "volumen"
            icono: c.salida && c.salida.audio && c.salida.audio.muted ? "silencio" : "volumen"
            valor: c.salida && c.salida.audio ? c.salida.audio.volume * 100 : 0
            onCambiado: v => { if (c.salida && c.salida.audio) c.salida.audio.volume = v / 100 }
        }
        Deslizador {
            opacity: c.editando ? 0.35 : 1; enabled: !c.editando
            width: parent.width; tipo: "brillo"
            visible: c.leido.brillo !== undefined && c.leido.brillo !== ""
            valor: Number(c.leido.brillo || 0)
            onCambiado: v => { Estado.ordenArrastre(["pantalla", "brillo", String(Math.max(1, Math.round(v)))]); c.leido = Object.assign({}, c.leido, { brillo: String(Math.round(v)) }) }
            onSoltado: v => Estado.orden(["pantalla", "brillo", String(Math.max(1, Math.round(v)))])
        }

        Column {
            opacity: c.editando ? 0.35 : 1; enabled: !c.editando
            width: parent.width; spacing: 6
            visible: c.leido.perfil !== undefined && c.leido.perfil !== ""
            Segmentado {
                width: parent.width
                opciones: Estado.energia.perfil === "juego" ? ["Ahorro", "Equilibrado", "Rendimiento", "Juego"] : ["Ahorro", "Equilibrado", "Rendimiento"]
                actual: Estado.energia.perfil === "juego" ? 3 : c.perfilActual
                onElegido: i => { if (i < 3) c.pedir("perfil", ["energia", "perfil", c.perfiles[i]]); else _pedido = -1 }   // «Juego» solo se muestra: lo pone el árbitro
            }
            Row {
                width: parent.width; spacing: 8
                Texto { text: Estado.energia.texto || (["Ahorro", "Equilibrado", "Rendimiento"][c.perfilActual])
                        estilo: "meta"; color: Tema.textoSecundario; leftPadding: 6; width: parent.width - auto.width - 8
                        anchors.verticalCenter: parent.verticalCenter; elide: Text.ElideRight }
                Boton { id: auto; visible: !!Estado.energia.manual; mini: true; tipo: "secundario"; texto: "Automático"
                        onPulsado: c.pedir("perfil", ["energia", "automatico"]) }
            }
        }

        MediosTarjeta { width: parent.width; visible: Medios.hay; opacity: c.editando ? 0.35 : 1; enabled: !c.editando }

        Row {
            visible: !c.editando
            anchors.right: parent.right; spacing: 6
            BotonBarraPanel { icono: "lapiz"; onPulsado: c.editando = true }
            BotonBarraPanel { icono: "ajustes"; onPulsado: Estado.abrirAjustes("") }
        }
        Row {
            visible: c.editando
            width: parent.width; spacing: 8
            Texto { text: "Las flechas ordenan"; estilo: "meta"; color: Tema.textoSecundario; anchors.verticalCenter: parent.verticalCenter
                    width: parent.width - rest.width - listo.width - 16 }
            Boton { id: rest; mini: true; tipo: "secundario"; texto: "Restaurar"; onPulsado: Estado.orden(["apariencia", "mosaicos", "fabrica"]) }
            Boton { id: listo; mini: true; texto: "Listo"; onPulsado: c.editando = false }
        }
    }

    // ── Detalle: redes o dispositivos, con flecha para volver (04 §5.3) ─────────────────
    Detalle {
        id: det
        width: parent.width
        visible: c.detalle !== ""
        tipo: c.detalle
        wifi: c.wifi
        adaptador: c.adaptador
        luzEncendida: c.leido.luz === "1"
        onVolver: c.detalle = ""
        onPedir: (k, a) => c.pedir(k, a)
    }
}
