// SPDX-License-Identifier: GPL-3.0-or-later
// Centro de control (05 §4): mosaicos en dos columnas, deslizadores de volumen y brillo, perfil de
// energía con su motivo, tarjeta del reproductor y pie (lápiz y engrane). Los cambios van al motor
// (aunori <área> …) y el mosaico cambia cuando el sistema lo confirma: Wi-Fi, Bluetooth, perfil y brillo por
// eventos; luz nocturna, modo avión y VPN se vuelven a leer al terminar cada orden.
import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Networking
import Quickshell.Services.UPower
import qs.comun
import qs.controles

Item {
    id: c
    property string pantalla
    property string detalle: ""               // "" · red · bt · luz · nm · microfono · sonido
    onDetalleChanged: if (detalle) det.active = true
    implicitHeight: detalle ? det.implicitHeight : todo.implicitHeight

    // ── Estado del sistema ──────────────────────────────────────────────────────────────
    readonly property var wifi: (Networking.devices ? Networking.devices.values : []).find(d => d.type === DeviceType.Wifi) || null
    readonly property var red: wifi && wifi.networks ? wifi.networks.values.find(n => n.connected) || null : null
    readonly property var adaptador: Vinculos.adaptador
    readonly property var conectados: Vinculos.conectados

    property bool editando: false
    readonly property var visibles: ((Estado.ajustes.apariencia || {}).mosaicos || ["wifi", "bt", "nm", "luz"]).filter(x => catalogo.indexOf(x) >= 0)
    readonly property var catalogo: ["wifi", "bt", "nm", "luz", "avion", "vpn", "microfono", "perfil", "despierto", "lite"]
    readonly property var ocultos: catalogo.filter(x => visibles.indexOf(x) < 0)
    readonly property var nombres: ({ wifi: "Wi-Fi", bt: "Bluetooth", nm: Idioma.t("No molestar"), luz: Idioma.t("Luz nocturna"), avion: Idioma.t("Modo avión"),
        vpn: "VPN", microfono: Idioma.t("Micrófono"), perfil: Idioma.t("Perfil"), despierto: Idioma.t("No dormir"),
        lite: Idioma.t("Modo lite") })
    function guardarMosaicos(l) { Estado.orden(["apariencia", "mosaicos", l.join(",")]) }
    function mover(i, d) { const l = visibles.slice(); l.splice(i + d, 0, l.splice(i, 1)[0]); guardarMosaicos(l) }
    readonly property var mosaico: ({ wifi: mWifi, bt: mBt, nm: mNm, luz: mLuz, avion: mAvion, vpn: mVpn, microfono: mMic,
        perfil: mPerfil, despierto: mDesp, lite: mLite })

    Component { id: mWifi; Mosaico {
        icono: "wifi"; titulo: "Wi-Fi"; conDetalle: true
        disponible: !!c.wifi || Estado.hayWifi; motivo: Idioma.t("Sin tarjeta")
        encendido: Networking.wifiEnabled; espera: !!c.esperando.wifi && Networking.wifiEnabled !== !!c.esperando.wifiQuiere
        estado: !Networking.wifiEnabled ? Idioma.t("Apagado") : (c.red ? c.red.name : Idioma.t("Sin conectar"))
        onAlternar: { c.esperando = Object.assign({}, c.esperando, { wifiQuiere: !Networking.wifiEnabled }); c.pedir("wifi", ["red", "wifi", Networking.wifiEnabled ? "no" : "sí"]) }
        onDetalle: c.detalle = "red" } }
    Component { id: mBt; Mosaico {
        icono: "bluetooth"; titulo: "Bluetooth"; conDetalle: true
        disponible: !!c.adaptador; motivo: Idioma.t("Sin adaptador")
        encendido: !!c.adaptador && c.adaptador.enabled
        espera: !!c.esperando.bt
        estado: !encendido ? Idioma.t("Apagado") : Vinculos.pedido ? Idioma.t("Te pregunta algo") : (c.conectados.length ? (c.conectados.length === 1 ? c.conectados[0].name : Idioma.n(c.conectados.length, "1 conectado", "{n} conectados")) : Idioma.t("Ninguno"))
        onAlternar: c.pedir("bt", ["bt", "encendido", encendido ? "no" : "sí"])
        onDetalle: c.detalle = "bt" } }
    Component { id: mNm; Mosaico {
        icono: "luna"; titulo: Idioma.t("No molestar"); encendido: Avisos.noMolestar; conDetalle: true; onDetalle: c.detalle = "nm"
        estado: Avisos.noMolestar ? (Avisos.noMolestarHasta ? Idioma.t("Hasta las {hora}", { hora: Avisos.noMolestarHasta }) : Idioma.t("Activado")) : Idioma.t("Desactivado")
        onAlternar: c.pedir("nm", ["avisos", "no-molestar", Avisos.noMolestar ? "no" : "sí"]) } }
    Component { id: mLuz; Mosaico {
        icono: "sol"; titulo: Idioma.t("Luz nocturna"); encendido: c.leido.luz === "1"; espera: !!c.esperando.luz; conDetalle: true; onDetalle: c.detalle = "luz"
        readonly property string apagar: ((Estado.ajustes.pantalla || {}).noche || {}).apagar || ""
        estado: encendido ? (apagar ? Idioma.t("Hasta las {hora}", { hora: Tema.horaDe(apagar.slice(11, 16)) }) : Idioma.t("Más cálida")) : Idioma.t("Apagada")
        onAlternar: c.pedir("luz", ["pantalla", "luz-nocturna", encendido ? "no" : "sí"]) } }
    Component { id: mAvion; Mosaico {
        icono: "avion"; titulo: Idioma.t("Modo avión"); encendido: c.leido.avion === "1"; espera: !!c.esperando.avion
        estado: encendido ? Idioma.t("Sin radios") : Idioma.t("Desactivado")
        onAlternar: c.pedir("avion", ["red", "avion", encendido ? "no" : "sí"]) } }
    Component { id: mVpn; Mosaico {
        icono: "escudo"; titulo: "VPN"; encendido: Number(c.leido.vpnon || 0) > 0
        disponible: (c.leido.vpn || "") !== ""; motivo: Idioma.t("Sin configurar")
        estado: encendido ? c.leido.vpn : Idioma.t("Desconectada")
        onAlternar: c.pedir("vpn", ["red", "vpn", encendido ? "no" : "sí"]) } }
    Component { id: mMic; Mosaico {
        icono: Microfono.mudo ? "microfono-mudo" : "microfono"; titulo: Idioma.t("Micrófono"); conDetalle: true; onDetalle: c.detalle = "microfono"
        disponible: Microfono.hay; motivo: Idioma.t("Sin micrófono")
        encendido: Microfono.hay && !Microfono.mudo; espera: !!c.esperando.microfono
        // quién lo usa, si alguien; que esté encendido no quiere decir que alguien escuche
        estado: !encendido ? Idioma.t("Silenciado") : Microfono.grabando.length ? Microfono.grabando.map(x => x.nombre).join(", ") : Idioma.t("Nadie lo usa")
        // por el motor: queda en el registro y se puede deshacer
        onAlternar: c.pedir("microfono", ["sonido", "microfono", encendido ? "sí" : "no"]) } }
    Component { id: mPerfil; Mosaico {
        icono: "rayo"; titulo: Idioma.t("Energía"); encendido: PowerProfiles.profile !== PowerProfile.Balanced; espera: !!c.esperando.perfil
        disponible: c.leido.perfil !== "0"; motivo: Idioma.t("Falta un servicio")
        estado: PowerProfiles.profile === PowerProfile.PowerSaver ? Idioma.t("Ahorro de batería") : encendido ? Idioma.t("Máximo rendimiento") : Idioma.t("Normal")
        onAlternar: c.pedir("perfil", ["energia", "siguiente"]) } }
    Component { id: mDesp; Mosaico {
        icono: "sol"; titulo: Idioma.t("No dormir"); encendido: !!c.leido.despierto; espera: !!c.esperando.despierto
        estado: c.leido.despierto ? (c.leido.despierto === "sí" ? Idioma.t("Activado") : Idioma.t("Hasta las {hora}", { hora: c.leido.despierto })) : Idioma.t("Apagado")
        onAlternar: c.pedir("despierto", ["energia", "no-dormir", "alternar"]) } }
    Component { id: mLite; Mosaico {   // Modo lite (03 §6.6): el de Ajustes; el automático se anota
        readonly property bool pedido: (Estado.ajustes.apariencia || {}).lite === true
        icono: "velocidad"; titulo: Idioma.t("Modo lite"); encendido: Tema.modoLite
        estado: pedido ? Idioma.t("Activado") : !Tema.modoLite ? Idioma.t("Apagado")
              : Estado.energia.efectos_bajos ? Idioma.t("Por la batería") : Idioma.t("Por Ahorro de batería")
        onAlternar: c.pedir("lite", ["apariencia", "lite", pedido ? "no" : "sí"]) } }
    Timer { id: relectura; interval: 1500; onTriggered: lector.running = true }

    property var leido: ({})                  // { luz, avion, perfil (1: hay servicio), vpn, vpnon }
    property var esperando: ({})              // mosaicos pedidos sin confirmar
    Process {
        id: lector
        command: ["sh", "-c", "pgrep -x hyprsunset >/dev/null && echo luz=1 || echo luz=0; "
                  + "rfkill -n -o SOFT | grep -qx unblocked && echo avion=0 || echo avion=1; "
                  + "command -v powerprofilesctl >/dev/null && echo perfil=1 || echo perfil=0; "
                  + "systemctl --user -q is-active aunori-no-dormir && echo despierto=$(cat \"$XDG_RUNTIME_DIR/aunori/no-dormir-hasta\" 2>/dev/null || echo sí); "
                  + "nmcli -t -f TYPE,STATE,NAME connection show 2>/dev/null | sed -nE 's/^(vpn|wireguard):/vpn=/p'"]
        stdout: StdioCollector { onStreamFinished: {
            const r = {}
            text.trim().split("\n").forEach(l => {
                const i = l.indexOf("="), k = l.slice(0, i), v = l.slice(i + 1)
                if (k !== "vpn") { if (i > 0) r[k] = v; return }
                const j = v.indexOf(":")          // «estado:nombre»; sin estado, desconectada
                if (r.vpn === undefined) r.vpn = v.slice(j + 1).replace(/\\(.)/g, "$1")
                if (j > 0) r.vpnon = "1"
            })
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
            if (code !== 0) Avisos.propio((out.text + err.text).trim() || Idioma.t("No se pudo."), "", null, Idioma.t("Centro de control"))
            lector.running = true
            if (cola.length) { command = cola[0]; cola = cola.slice(1); running = true }
        }
    }
    function pedir(clave, args) {
        const e = Object.assign({}, esperando); e[clave] = true; esperando = e
        const cmd = ["aunori"].concat(args, ["--origen", "shell"])
        if (orden.running) orden.cola = orden.cola.concat([cmd]); else { orden.command = cmd; orden.running = true }
    }

    // ── Vista principal ─────────────────────────────────────────────────────────────────
    Column {
        id: todo
        width: parent.width
        spacing: 14; topPadding: c.editando ? 8 : 0      // que los botones de la primera fila quepan enteros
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
                    Loader {
                        active: c.editando; anchors.fill: parent
                        sourceComponent: Rectangle {
                            radius: 18; color: "transparent"
                            border.width: 1; border.color: Tema.alfa(Tema.acento, 0.75)
                            MouseArea { anchors.fill: parent }
                            BotonRedondo { visible: c.visibles.length > 1; x: -7; y: -7; icono: "menos"; peligro: true
                                           onPulsado: c.guardarMosaicos(c.visibles.filter(x => x !== hueco.modelData)) }
                            Row {
                                anchors { right: parent.right; top: parent.top; rightMargin: -5; topMargin: -7 }
                                spacing: 4
                                BotonRedondo { visible: hueco.index > 0; icono: "atras"; onPulsado: c.mover(hueco.index, -1) }
                                BotonRedondo { visible: hueco.index < c.visibles.length - 1; icono: "adelante"; onPulsado: c.mover(hueco.index, 1) }
                            }
                        }
                    }
                }
            }
        }
        Column {
            visible: c.editando && c.ocultos.length > 0
            width: parent.width; spacing: 8
            Texto { text: Idioma.t("Ocultos · clic para agregar"); estilo: "meta"; font.weight: 700; color: Tema.textoSecundario }
            Flow {
                width: parent.width; spacing: 6
                Repeater {
                    model: c.editando ? c.ocultos : []
                    Chip { required property string modelData; icono: "mas"; texto: c.nombres[modelData]
                           onPulsado: c.guardarMosaicos(c.visibles.concat([modelData])) }
                }
            }
        }

        // al lado de cada uno, lo que sigue: por dónde suena y cada app; los modos de pantalla
        Row {
            opacity: c.editando ? 0.35 : 1; enabled: !c.editando
            width: parent.width; spacing: 8
            Deslizador {
                width: parent.width - 42; tipo: "volumen"
                conBoton: true; icono: Sonido.mudo ? "silencio" : "volumen"
                valor: Math.min(100, Sonido.volumen)
                onBotonPulsado: Sonido.alternar()
                onCambiado: v => { if (Sonido.audio) Sonido.audio.volume = v / 100 }
                onSoltado: (v, a) => Estado.orden(["sonido", "vol", String(Math.round(v)), "--antes=" + Math.round(a)])
            }
            BotonBarraPanel { anchors.verticalCenter: parent.verticalCenter; icono: "adelante"; onPulsado: c.detalle = "sonido" }
        }
        Row {
            opacity: c.editando ? 0.35 : 1; enabled: !c.editando
            width: parent.width; spacing: 8
            visible: Brillo.hay(c.pantalla)
            Component.onCompleted: Brillo.alAbrir()
            Deslizador {   // la pantalla donde se abrió
                readonly property string suya: Brillo.cual(c.pantalla)
                width: parent.width - 42; tipo: "brillo"
                valor: Brillo.de(suya)
                onCambiado: v => { Estado.deslizando(); Brillo.poner(v, suya) }
                onSoltado: (v, a) => Estado.orden(["pantalla", "brillo", suya, String(Math.max(1, Math.round(v))), "--antes=" + Math.round(a)])
            }
            BotonBarraPanel { anchors.verticalCenter: parent.verticalCenter; icono: "pantalla"; onPulsado: Estado.alternarPanel("pantallas") }
        }

        Column {
            opacity: c.editando ? 0.35 : 1; enabled: !c.editando
            width: parent.width; spacing: 6
            visible: c.leido.perfil === "1"
            PerfilEnergia { width: parent.width; onPedir: o => c.pedir("perfil", o) }
            Row {   // el motivo del perfil (sin él no se repite el nombre que ya marca el segmentado)
                visible: !!Estado.energia.texto || auto.visible
                width: parent.width; spacing: 8
                Texto { text: Estado.energia.texto || ""
                        estilo: "meta"; color: Tema.textoSecundario; leftPadding: 6; width: parent.width - auto.width - 8
                        anchors.verticalCenter: parent.verticalCenter; elide: Text.ElideRight }
                Boton { id: auto; visible: !!Estado.energia.manual; mini: true; tipo: "secundario"; texto: Idioma.t("Automático")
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
            Texto { text: Idioma.t("Las flechas ordenan"); estilo: "meta"; color: Tema.textoSecundario; anchors.verticalCenter: parent.verticalCenter
                    width: parent.width - rest.width - listo.width - 16 }
            Boton { id: rest; mini: true; tipo: "secundario"; texto: Idioma.t("Restaurar"); onPulsado: Estado.orden(["apariencia", "mosaicos", "fabrica"]) }
            Boton { id: listo; mini: true; texto: Idioma.t("Listo"); onPulsado: c.editando = false }
        }
    }

    // ── Detalle: redes o dispositivos, con flecha para volver (04 §5.3) ─────────────────
    Loader {
        id: det
        active: false; visible: c.detalle !== ""; width: parent.width      // desde que se pide una hasta cerrar el panel
        sourceComponent: Detalle {
            // nace sin página: la que llega se entera de que está a la vista y, al volver, de que ya no (y deja de buscar)
            Component.onCompleted: tipo = Qt.binding(() => c.detalle)
            wifi: c.wifi
            luzEncendida: c.leido.luz === "1"
            onVolver: c.detalle = ""
            onPedir: (k, a) => c.pedir(k, a)
        }
    }
}
