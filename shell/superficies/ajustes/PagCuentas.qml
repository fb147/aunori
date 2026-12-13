// SPDX-License-Identifier: GPL-3.0-or-later
// Ajustes › Cuentas (12 §2, §8, §9): asistente para Google, servicios con estado de permisos,
// sincronización, Drive por elemento, conflictos, iCal de solo lectura y desconexión segura.
import QtQuick
import Quickshell
import Quickshell.Io
import qs.comun
import qs.controles

Pagina {
    id: p
    titulo: "Cuentas"
    explica: "Google como herramienta de sincronización: la agenda, los pendientes, las carpetas y el correo importante, igual en el teléfono. Todo funciona también sin cuenta."
    property var c: ({})
    readonly property var g: c.google || ({})
    readonly property var serv: g.servicios || ({})
    readonly property var faltan: c.faltan_permisos || g.faltan_permisos || ({})
    readonly property var res: c.sincronizacion || ({})
    readonly property var conflictos: c.conflictos || []
    readonly property var conCarpeta: (Estado.elementos || []).filter(e => !!e.carpeta)
    property int paso: 0                 // asistente: 0 cerrado, 1…6
    property bool esperando: false       // conectar o sincronizar en curso
    property string aviso: ""
    property bool avisoMalo: false
    property bool confirmarDesconectar: false
    property bool quitarLocales: false
    Timer { id: olvidaDesconectar; interval: 6000; onTriggered: p.confirmarDesconectar = false }

    Connections {
        target: p.aj; ignoreUnknownSignals: true
        function onHecha(clave, ok) {
            if (!leer.running) leer.running = true
            if (clave === "google" && ok && p.paso === 5) { csec.texto = ""; p.paso = 6 }
            else if (clave === "ical" && ok) ical.texto = ""
        }
    }

    Process {
        id: leer; command: ["aunori", "cuentas", "estado", "--json"]
        stdout: StdioCollector { onStreamFinished: { try { p.c = JSON.parse(text).datos || {} } catch (e) {} } }
    }
    Process {
        id: largo                        // conectar (espera al navegador) y sincronizar, sin trabar la cola
        property string _out: ""
        property string _err: ""
        property int _streams: 0
        property bool _salio: false
        function _fin() {
            if (!_salio || _streams < 2) return
            p.esperando = false
            try {
                const r = JSON.parse(_out)
                p.avisoMalo = !r.ok
                p.aviso = r.mensaje || ""
            } catch (e) {
                p.avisoMalo = true
                p.aviso = (_err || _out).trim().split("\n").pop() || "No se pudo completar."
            }
            if (!leer.running) leer.running = true
        }
        stdout: StdioCollector { onStreamFinished: { largo._out = text; largo._streams++; largo._fin() } }
        stderr: StdioCollector { onStreamFinished: { largo._err = text; largo._streams++; largo._fin() } }
        onRunningChanged: if (running) { _streams = 0; _salio = false; _out = ""; _err = "" }
        onExited: { _salio = true; _fin() }
    }
    function correrLargo(args) {
        aviso = ""; avisoMalo = false; esperando = true
        largo.command = ["aunori"].concat(args).concat(["--json", "--origen", "shell"]); largo.running = true
    }
    Timer { interval: 3000; repeat: true; running: p.visible; triggeredOnStart: true; onTriggered: if (!leer.running) leer.running = true }
    function abrir(url) { Quickshell.execDetached(["xdg-open", url]) }
    function hace(iso) {
        if (!iso) return "nunca"
        const d = new Date(iso)
        if (isNaN(d.getTime())) return iso
        const m = Math.round((Date.now() - d.getTime()) / 60000)
        if (m < 1) return "hace un momento"
        if (m < 60) return "hace " + m + " min"
        const hoy = new Date()
        if (d.toDateString() === hoy.toDateString()) return "hoy a las " + Tema.hora(d)
        return Qt.formatDate(d, "d MMM yyyy") + " · " + Tema.hora(d)
    }

    component ServicioGoogle: Fila {
        required property string sid
        required property string desc
        readonly property string fallo: (p.g.errores || {})[sid] || ""
        readonly property bool faltaPermiso: !!p.serv[sid] && !!p.faltan[sid]
        aj: p.aj; clave: "g-" + sid
        disponible: sid !== "drive" || c.rclone !== false
        motivo: "Drive necesita rclone (sudo pacman -S rclone)"
        detalle: faltaPermiso
            ? "Falta permiso de Google para " + titulo + " · pulsa Reconectar para autorizarlo"
            : fallo
                ? "Falló: " + fallo + " · «Sincronizar ahora» lo reintenta; si el permiso caducó, reconecta"
                : desc + (p.serv[sid] && p.res[sid] && typeof p.res[sid] === "object"
                          ? " · ↑" + (p.res[sid].subidas || 0) + " ↓" + (p.res[sid].bajadas || 0) : "")
                  + (sid === "gmail" && p.serv.gmail && p.res.correo !== undefined ? " · " + p.res.correo + " sin leer" : "")
        Row { spacing: 8
            Boton { mini: true; tipo: "secundario"; visible: faltaPermiso && !p.esperando; texto: "Reconectar"
                    onPulsado: p.correrLargo(["cuentas", "conectar"]) }
            Interruptor { encendido: !!p.serv[sid]
                          onCambiado: x => p.hacer(["cuentas", "servicio", sid, x ? "sí" : "no"], "g-" + sid) }
        }
    }

    // ── Google ───────────────────────────────────────────────────────────────────────────
    Grupo {
        titulo: "Google"
        Fila {
            aj: p.aj; clave: "google"; titulo: "Cuenta de Google"
            disponible: c.llavero !== false; motivo: "falta el llavero (secret-tool, de libsecret)"
            detalle: p.g.conectada ? "Conectada · sincronizado " + p.hace(p.g.ultima)
                   : c.cliente ? "El cliente está listo: falta conectar" : "Sin conectar. Hace falta registrar tu propio cliente (unos 10 minutos, una sola vez)."
            Row {
                spacing: 6
                Boton { mini: true; tipo: "secundario"; visible: !p.g.conectada; texto: p.paso ? "Cerrar guía" : "Guía paso a paso"
                        onPulsado: p.paso = p.paso ? 0 : 1 }
                Boton { mini: true; visible: !p.g.conectada && !!c.cliente; enabled: !p.esperando
                        texto: p.esperando ? "Esperando al navegador…" : "Conectar"; onPulsado: p.correrLargo(["cuentas", "conectar"]) }
                Boton { mini: true; visible: !!p.g.conectada || (p.c.ical || []).length > 0; enabled: !p.esperando; tipo: "secundario"
                        texto: p.esperando ? "Sincronizando…" : "Sincronizar ahora"; onPulsado: p.correrLargo(["cuentas", "sincronizar"]) }
            }
        }
        Texto { visible: p.aviso !== ""; x: 14; width: parent.width - 28; wrapMode: Text.WordWrap; text: p.aviso
                estilo: "meta"; color: p.avisoMalo ? Tema.error : Tema.textoSecundario; bottomPadding: 8 }

        // El asistente (12 §2.2)
        Column {
            visible: p.paso > 0 && !p.g.conectada
            x: 14; width: parent.width - 28; spacing: 10; bottomPadding: 12
            Row {
                spacing: 6
                Repeater { model: 6
                    Rectangle { required property int index; width: 26; height: 6; radius: 3
                                color: index < p.paso ? Tema.acento : Tema.mezcla(Tema.textoSecundario, Tema.fondo, 0.7) } }
            }
            Texto {
                width: parent.width; wrapMode: Text.WordWrap; estilo: "base"; color: Tema.textoFuerte
                text: [
                    "",
                    "1 · Entra a la consola de Google Cloud y crea un proyecto llamado «Aunori».",
                    "2 · En «API y servicios › Biblioteca», activa Google Calendar API, Google Tasks API, Google Drive API y Gmail API (solo las que vayas a usar).",
                    "3 · En «Google Auth Platform», elige «Externa». En «Información de la marca» llena el nombre, el correo de asistencia y el de contacto del desarrollador (sin logotipo: con logotipo Google pide verificarla). Luego, en «Público», pulsa «Publicar app». Si se queda «En pruebas», Google dice «Acceso bloqueado… Error 403: access_denied» salvo que agregues tu correo en «Usuarios de prueba», y corta el permiso a los 7 días.",
                    "4 · En «Credenciales › Crear credenciales › ID de cliente de OAuth», elige el tipo «App de escritorio».",
                    "5 · Copia el ID del cliente y el secreto, y pégalos aquí. Se guardan en el llavero del sistema, nunca en un archivo.",
                    "6 · Pulsa «Conectar». Google dirá que la app «no está verificada»: es la tuya. Elige «Avanzado › Ir a Aunori» y da los permisos."
                ][p.paso]
            }
            Flow {   // en una ventana angosta, baja a otra línea en vez de cortarse
                visible: p.paso === 5
                width: parent.width; spacing: 8
                Campo { id: cid; width: Math.min(300, parent.width); pista: "ID del cliente (…apps.googleusercontent.com)" }
                Campo { id: csec; width: Math.min(200, parent.width); secreto: true; pista: "Secreto del cliente"
                        onAceptado: if (cid.texto.trim() !== "" && csec.texto.trim() !== "") p.hacer(["cuentas", "cliente", cid.texto.trim(), csec.texto.trim()], "google") }
                Boton { mini: true; texto: "Guardar"; enabled: cid.texto.trim() !== "" && csec.texto.trim() !== ""
                        onPulsado: p.hacer(["cuentas", "cliente", cid.texto.trim(), csec.texto.trim()], "google") }
            }
            Row {
                spacing: 8
                Boton { mini: true; tipo: "secundario"; texto: "Atrás"; visible: p.paso > 1; onPulsado: p.paso-- }
                Boton { mini: true; tipo: "secundario"; texto: "Abrir la consola"; visible: p.paso <= 4
                        onPulsado: p.abrir(["", "https://console.cloud.google.com/projectcreate", "https://console.cloud.google.com/apis/library",
                                            "https://console.cloud.google.com/auth/audience", "https://console.cloud.google.com/apis/credentials"][p.paso]) }
                Boton { mini: true; texto: "Siguiente"; visible: p.paso < 5; onPulsado: p.paso++ }
                Boton { mini: true; texto: "Conectar"; visible: p.paso === 6; enabled: !!c.cliente && !p.esperando
                        onPulsado: p.correrLargo(["cuentas", "conectar"]) }
            }
        }

        ServicioGoogle { sid: "calendar"; titulo: "Calendar"; desc: "Eventos en las dos direcciones" }
        ServicioGoogle { sid: "tasks"; titulo: "Tasks"; desc: "Pendientes y entregas, una lista por elemento" }
        ServicioGoogle { sid: "drive"; titulo: "Drive"; desc: "Una carpeta por elemento, en las dos direcciones" }
        ServicioGoogle { sid: "gmail"; titulo: "Gmail"; desc: "Solo avisos de correo importante: nunca se lee un correo" }
        Fila {
            visible: (p.res.pendientes_subir || 0) > 0
            aj: p.aj; clave: "subir"; titulo: "Hay " + p.res.pendientes_subir + " cosas solo en Aunori"
            detalle: "Pendientes y eventos que aún no están en Google. ¿Subirlos?"
            Boton { mini: true; texto: "Subir"; enabled: !p.esperando; onPulsado: p.correrLargo(["cuentas", "sincronizar", "--subir"]) }
        }
        Fila {
            visible: !!p.g.conectada
            aj: p.aj; clave: "desconectar"; titulo: "Desconectar Google"
            detalle: p.quitarLocales ? "Borra la llave del llavero y mueve a la papelera lo que solo vino de Google." : "Borra la llave del llavero. Lo local se queda y en Google no se borra nada."
            Boton { mini: true; tipo: "peligro"; texto: p.confirmarDesconectar ? "¿Seguro? Toca otra vez" : "Desconectar"
                    onPulsado: {
                        if (p.confirmarDesconectar) {
                            p.confirmarDesconectar = false
                            olvidaDesconectar.stop()
                            p.hacer(["cuentas", "desconectar"].concat(p.quitarLocales ? ["--locales"] : []), "desconectar")
                        } else {
                            p.confirmarDesconectar = true
                            olvidaDesconectar.restart()
                        }
                    } }
        }
        Column {
            visible: !!p.g.conectada; x: 14; width: parent.width - 28; bottomPadding: 8
            Casilla { marcada: p.quitarLocales; texto: "Quitar también lo que solo vino de Google"; onCambiada: v => p.quitarLocales = v }
        }
    }

    // ── Conflictos ───────────────────────────────────────────────────────────────────────
    Grupo {
        titulo: "Conflictos"
        visible: p.conflictos.length > 0
        Fila {
            aj: p.aj; clave: "conflictos"; titulo: "Conflictos"
            detalle: p.conflictos.length + (p.conflictos.length === 1 ? " archivo por revisar" : " archivos por revisar")
            Boton { mini: true; tipo: "secundario"; texto: "Descartar todos"
                    onPulsado: p.hacer(["cuentas", "conflicto-descartar", "todos"], "conflictos") }
        }
        Repeater {
            model: p.conflictos
            Fila {
                required property var modelData
                aj: p.aj; clave: "conf-" + modelData.archivo
                titulo: "· " + (modelData.tipo || "Conflicto") + (modelData.resumen ? ": " + modelData.resumen : "")
                detalle: (modelData.hora || "").slice(0, 16).replace("T", " ")
                Row { spacing: 6
                    Boton { mini: true; tipo: "secundario"; texto: "Abrir"
                            onPulsado: if (modelData.ruta) Quickshell.execDetached(["xdg-open", modelData.ruta]) }
                    Boton { mini: true; tipo: "secundario"; texto: "Descartar"
                            onPulsado: p.hacer(["cuentas", "conflicto-descartar", modelData.archivo], "conf-" + modelData.archivo) }
                }
            }
        }
    }

    // ── Drive: carpetas por elemento ─────────────────────────────────────────────────────
    Grupo {
        titulo: "Carpetas en Drive"
        visible: !!p.g.conectada && !!p.serv.drive
        Texto { visible: p.conCarpeta.length === 0; x: 14; width: parent.width - 28; wrapMode: Text.WordWrap
                estilo: "meta"; color: Tema.textoSecundario; topPadding: 8; bottomPadding: 10
                text: "Ningún elemento tiene una carpeta todavía. Agrégale una en Ajustes › Entornos para vincularla con Drive." }
        Repeater {
            model: p.conCarpeta
            Fila {
                required property var modelData
                readonly property string remota: ((p.g.drive || {})[modelData.carpeta]) || ""
                aj: p.aj; clave: "d-" + modelData.id; titulo: modelData.nombre
                detalle: remota ? "↔ Drive: " + remota : "Sin vincular"
                Boton { mini: true; tipo: remota ? "secundario" : "principal"; texto: remota ? "Quitar" : "Vincular"
                        onPulsado: p.hacer(["cuentas", "vincular", modelData.id].concat(remota ? ["quitar"] : []), "d-" + modelData.id) }
            }
        }
    }

    // ── Sin cliente: iCal de solo lectura (12 §2.4) ───────────────────────────────────────
    Grupo {
        titulo: "Calendarios de solo lectura"
        Fila {
            aj: p.aj; clave: "ical"; titulo: "Dirección iCal secreta"
            detalle: (c.ical || []).length ? (c.ical.length + " calendario" + (c.ical.length > 1 ? "s" : "") + " · se ven, nada se crea en Google")
                     : "Sin cliente: pega la «dirección secreta en formato iCal» de un calendario de Google"
        }
        Repeater {
            model: p.c.ical || []
            Fila {
                required property int index
                aj: p.aj; clave: "ical-" + index; titulo: "Calendario " + (index + 1); detalle: "Solo lectura"
                Boton { mini: true; tipo: "secundario"; texto: "Quitar"; onPulsado: p.hacer(["cuentas", "ical", "quitar", String(index + 1)], "ical-" + index) }
            }
        }
        Row {
            x: 14; spacing: 8; bottomPadding: 10
            width: parent.width - 28
            Campo { id: ical; width: Math.min(420, parent.width - agregarIcal.width - 8); pista: "https://calendar.google.com/…/basic.ics"
                    onAceptado: if (agregarIcal.enabled) agregarIcal.pulsado() }
            Boton { id: agregarIcal; mini: true; texto: "Agregar"
                    enabled: ical.texto.trim().indexOf("https://") === 0 && ical.texto.trim().indexOf(".ics") >= 0
                    onPulsado: p.hacer(["cuentas", "ical", ical.texto.trim()], "ical") }
        }
    }
}
