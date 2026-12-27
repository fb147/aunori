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
    titulo: Idioma.t("Cuentas")
    explica: Idioma.t("Google como herramienta de sincronización: la agenda, los pendientes, las carpetas y el correo importante, igual en el teléfono. Todo funciona también sin cuenta.")
    property var c: ({})
    readonly property var g: c.google || ({})
    readonly property var serv: g.servicios || ({})
    readonly property var faltan: c.faltan_permisos || g.faltan_permisos || ({})
    readonly property var res: c.sincronizacion || ({})
    readonly property var conflictos: c.conflictos || []
    readonly property var conCarpeta: (Estado.elementos || []).filter(e => !!e.carpeta)
    readonly property var otros: (p.g.lista || []).filter(x => !x.destino)
    readonly property var web: c.enlace || ({})
    // la guía: 0 cerrada, o el paso (los de plantillas/guias/google.json). Si la lleva el asistente, van juntos
    property int paso: 0
    FileView { id: fGuia; path: Quickshell.shellDir + "/../plantillas/guias/google.json"; printErrors: false }
    readonly property var pasos: { try { return JSON.parse(fGuia.text()).caminos.find(x => x.id === "completo").pasos } catch (e) { return [] } }
    readonly property var esteP: pasos[paso - 1] || null
    readonly property int pasoAsistente: Asistente.guia.id === "google" && Asistente.guia.camino === "completo" ? Asistente.guia.paso : 0
    onPasoAsistenteChanged: if (pasoAsistente > 0) paso = pasoAsistente
    property bool esperando: false       // conectar o sincronizar en curso
    property string aviso: ""
    property bool avisoMalo: false
    property bool confirmarDesconectar: false
    property bool quitarLocales: false
    Timer { id: olvidaDesconectar; interval: 6000; onTriggered: p.confirmarDesconectar = false }

    Connections {
        target: p.aj; ignoreUnknownSignals: true
        function onEstChanged() { p.releer() }
        function onHecha(clave, ok) {
            p.releer()
            if (clave === "google" && ok && p.esteP && p.esteP.espera === "cliente") { csec.texto = ""; p.paso++ }
            else if (clave === "ical" && ok) ical.texto = ""
            else if (clave === "enlace" && ok) enlace.texto = ""
        }
    }

    Pedido {
        id: leer
        onRespuesta: (ok, mensaje, datos) => { if (ok) p.c = datos; if (p._relee) { p._relee = false; p.releer() } }
    }
    property bool _relee: false
    function releer() { if (!leer.pedir(["cuentas", "estado"])) _relee = true }
    Component.onCompleted: { releer(); if (pasoAsistente > 0) paso = pasoAsistente }
    // lo que cambia solo (una sincronización, un conflicto) llega al cambiar sus archivos: nada se pregunta cada rato
    FileView { path: Estado._config + "/cuentas.json"; watchChanges: true; printErrors: false; onFileChanged: { reload(); p.releer() } }
    FileView { path: (Quickshell.env("XDG_STATE_HOME") || Quickshell.env("HOME") + "/.local/state") + "/aunori/sincronizar.json"; watchChanges: true; printErrors: false
               onFileChanged: { reload(); p.releer() } }
    FileView { path: (Quickshell.env("XDG_STATE_HOME") || Quickshell.env("HOME") + "/.local/state") + "/aunori/enlace.json"; watchChanges: true; printErrors: false
               onFileChanged: { reload(); p.releer() } }
    FileView { path: (Quickshell.env("XDG_STATE_HOME") || Quickshell.env("HOME") + "/.local/state") + "/aunori/carpetas.json"; watchChanges: true; printErrors: false
               onFileChanged: { reload(); p.releer() } }
    readonly property var carpetas: (p.web || {}).carpetas || {}
    readonly property var _copias: Object.keys(carpetas.carpetas || {}).map(k => Object.assign({ id: k }, carpetas.carpetas[k]))
    // conectar (espera al navegador) y sincronizar, sin trabar la cola
    Pedido { id: largo; onRespuesta: (ok, mensaje) => { p.esperando = false; p.avisoMalo = !ok; p.aviso = mensaje; p.releer() } }
    function correrLargo(args) { aviso = ""; avisoMalo = false; esperando = largo.pedir(args) }
    function abrir(url) { Abrir.cosa(url) }
    component ServicioGoogle: Fila {
        required property string sid
        required property string desc
        readonly property string fallo: (p.g.errores || {})[sid] || ""
        readonly property bool faltaPermiso: !!p.serv[sid] && !!p.faltan[sid]
        readonly property bool _conConteo: !!p.serv[sid] && !!p.res[sid] && typeof p.res[sid] === "object"
        readonly property bool _conCorreo: sid === "gmail" && !!p.serv.gmail && p.res.correo !== undefined
        aj: p.aj; clave: "g-" + sid
        disponible: sid !== "drive" || c.rclone !== false
        preparar: "drive"; motivo: Idioma.t("falta rclone")
        detalle: faltaPermiso
            ? Idioma.t("Falta permiso de Google para {servicio} · pulsa Reconectar para autorizarlo", { servicio: titulo })
            : fallo
                ? Idioma.t("Falló: {fallo} · «Sincronizar ahora» lo reintenta; si el permiso caducó, reconecta", { fallo: fallo })
                : (_conConteo && _conCorreo
                    ? Idioma.t("{desc} · ↑{sub} ↓{baj} · {n} sin leer", { desc: desc, sub: p.res[sid].subidas || 0, baj: p.res[sid].bajadas || 0, n: p.res.correo })
                    : _conCorreo
                        ? Idioma.t("{desc} · {n} sin leer", { desc: desc, n: p.res.correo })
                        : _conConteo
                            ? Idioma.t("{desc} · ↑{sub} ↓{baj}", { desc: desc, sub: p.res[sid].subidas || 0, baj: p.res[sid].bajadas || 0 })
                            : desc)
        Row { spacing: 8
            Boton { mini: true; tipo: "secundario"; visible: faltaPermiso && !p.esperando; texto: Idioma.t("Reconectar")
                    onPulsado: p.correrLargo(["cuentas", "conectar"]) }
            Interruptor { encendido: !!p.serv[sid]
                          onCambiado: x => p.hacer(["cuentas", "servicio", sid, x ? "sí" : "no"], "g-" + sid) }
        }
    }

    // ── Google ───────────────────────────────────────────────────────────────────────────
    Grupo {
        FilaLlavero { pag: p; cerrado: !!p.c.llavero_cerrado }
        titulo: "Google"
        Fila {
            aj: p.aj; clave: "google"; titulo: Idioma.t("Cuenta de Google")
            disponible: c.llavero !== false; motivo: Idioma.t("falta el llavero (secret-tool, de libsecret)")
            detalle: p.g.conectada ? Idioma.t("Conectada · sincronizado {cuando}", { cuando: p.hace(p.g.ultima) })
                   : c.cliente ? Idioma.t("El cliente está listo: falta conectar") : Idioma.t("Sin conectar. Hace falta registrar tu propio cliente (unos 10 minutos, una sola vez).")
            Row {
                spacing: 6
                Boton { mini: true; tipo: "secundario"; visible: !p.g.conectada; texto: p.paso ? Idioma.t("Cerrar guía") : Idioma.t("Guía paso a paso")
                        onPulsado: p.paso = p.paso ? 0 : 1 }
                Boton { mini: true; tipo: "secundario"; visible: !p.g.conectada && Asistente.estado !== "apagado" && !Asistente.enGuia
                        texto: Idioma.t("Que me guíe {nombre}", { nombre: Asistente.nombre }); onPulsado: Asistente.enviar("conecta google") }
                Boton { mini: true; visible: !p.g.conectada && !!c.cliente; enabled: !p.esperando
                        texto: p.esperando ? Idioma.t("Esperando al navegador…") : Idioma.t("Conectar"); onPulsado: p.correrLargo(["cuentas", "conectar"]) }
                Boton { mini: true; visible: !!p.g.conectada || (p.c.ical || []).length > 0; enabled: !p.esperando; tipo: "secundario"
                        texto: p.esperando ? Idioma.t("Sincronizando…") : Idioma.t("Sincronizar ahora"); onPulsado: p.correrLargo(["cuentas", "sincronizar"]) }
            }
        }
        Texto { visible: p.aviso !== ""; x: 14; width: parent.width - 28; wrapMode: Text.WordWrap; text: p.aviso
                estilo: "meta"; color: p.avisoMalo ? Tema.error : Tema.textoSecundario; bottomPadding: 8 }

        // La guía (12 §2.2), la misma que enseña el asistente (13 §5.12): sus pasos vienen de plantillas/guias/google.json
        Column {
            visible: p.paso > 0 && !p.g.conectada && !!p.esteP
            x: 14; width: parent.width - 28; spacing: 10; bottomPadding: 12
            Row {
                spacing: 6
                Repeater { model: p.pasos.length
                    Rectangle { required property int index; width: 26; height: 6; radius: 3
                                color: index < p.paso ? Tema.acento : Tema.mezcla(Tema.textoSecundario, Tema.fondo, 0.7) } }
            }
            Texto {
                width: parent.width; wrapMode: Text.Wrap; estilo: "base"; color: Tema.textoFuerte
                text: p.esteP ? p.paso + " · " + Idioma.t(p.esteP.texto) : ""
            }
            Flow {   // lo que se abre y lo que se copia en este paso
                visible: p.esteP && ((p.esteP.enlaces || []).length + (p.esteP.copiar || []).length) > 0
                width: parent.width; spacing: 6
                Repeater { model: p.esteP ? p.esteP.enlaces || [] : []
                    Chip { required property var modelData; filtro: true; icono: "enlace"; texto: modelData.texto; onPulsado: p.abrir(modelData.url) } }
                Repeater { model: p.esteP ? p.esteP.copiar || [] : []
                    Chip { required property string modelData; filtro: true; icono: "copiar"; texto: modelData.replace("https://", "")
                           onPulsado: { Abrir.app(["wl-copy", modelData]); Estado.pildora(Idioma.t("Copiado")) } } }
            }
            Flow {   // en una ventana angosta, baja a otra línea en vez de cortarse
                visible: !!p.esteP && p.esteP.espera === "cliente"
                width: parent.width; spacing: 8
                Campo { id: cid; width: Math.min(300, parent.width); pista: Idioma.t("ID del cliente (…apps.googleusercontent.com)") }
                Campo { id: csec; width: Math.min(200, parent.width); secreto: true; pista: Idioma.t("Secreto del cliente")
                        onAceptado: if (cid.texto.trim() !== "" && csec.texto.trim() !== "") p.hacer(["cuentas", "cliente", cid.texto.trim(), csec.texto.trim()], "google") }
                JuntoACampo {
                    Boton { mini: true; texto: Idioma.t("Guardar"); enabled: cid.texto.trim() !== "" && csec.texto.trim() !== ""
                            onPulsado: p.hacer(["cuentas", "cliente", cid.texto.trim(), csec.texto.trim()], "google") }
                }
            }
            Row {
                spacing: 8
                Boton { mini: true; tipo: "secundario"; texto: Idioma.t("Atrás"); visible: p.paso > 1; onPulsado: p.paso-- }
                Boton { mini: true; tipo: "secundario"; texto: Idioma.t("Abrir la página"); visible: !!p.esteP && String(p.esteP.abre || "").indexOf("https://") === 0
                        onPulsado: p.abrir(p.esteP.abre) }
                Boton { mini: true; texto: Idioma.t("Siguiente"); visible: p.paso < p.pasos.length && !(p.esteP && p.esteP.espera); onPulsado: p.paso++ }
                Boton { mini: true; texto: Idioma.t("Conectar"); visible: p.paso === p.pasos.length; enabled: !!c.cliente && !p.esperando
                        onPulsado: p.correrLargo(["cuentas", "conectar"]) }
            }
        }

        ServicioGoogle { sid: "calendar"; titulo: "Calendar"; desc: Idioma.t("Eventos en las dos direcciones") }
        ServicioGoogle { sid: "tasks"; titulo: "Tasks"; desc: Idioma.t("Pendientes y entregas, una lista por elemento") }
        ServicioGoogle { sid: "drive"; titulo: "Drive"; desc: Idioma.t("Una carpeta por elemento, en las dos direcciones") }
        ServicioGoogle { sid: "gmail"; titulo: "Gmail"; desc: Idioma.t("Solo avisos de correo importante: nunca se lee un correo") }
        Fila {
            visible: (p.res.pendientes_subir || 0) > 0
            aj: p.aj; clave: "subir"; titulo: Idioma.n(p.res.pendientes_subir || 0, "Hay 1 cosa solo en Aunori", "Hay {n} cosas solo en Aunori")
            detalle: Idioma.t("Pendientes y eventos que aún no están en Google. ¿Subirlos?")
            Boton { mini: true; texto: Idioma.t("Subir"); enabled: !p.esperando; onPulsado: p.correrLargo(["cuentas", "sincronizar", "--subir"]) }
        }
        Fila {
            visible: !!p.g.conectada
            aj: p.aj; clave: "desconectar"; titulo: Idioma.t("Desconectar Google")
            detalle: p.quitarLocales ? Idioma.t("Borra la llave del llavero y mueve a la papelera lo que solo vino de Google.") : Idioma.t("Borra la llave del llavero. Lo local se queda y en Google no se borra nada.")
            Boton { mini: true; tipo: "peligro"; texto: p.confirmarDesconectar ? Idioma.t("¿Seguro? Toca otra vez") : Idioma.t("Desconectar")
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
            Casilla { marcada: p.quitarLocales; texto: Idioma.t("Quitar también lo que solo vino de Google"); onCambiada: v => p.quitarLocales = v }
        }
    }

    // ── Los otros calendarios de su cuenta (12 §3): se ven con su color y no se tocan ──
    Grupo {
        titulo: Idioma.t("Otros calendarios de tu cuenta")
        visible: !!p.g.conectada && !!p.serv.calendar && p.otros.length > 0
        Repeater {
            model: p.otros
            Fila {
                required property var modelData
                aj: p.aj; clave: "cal-" + modelData.id; titulo: modelData.nombre; detalle: Idioma.t("Solo lectura: se cambia en Google")
                Row {
                    spacing: 10
                    Rectangle { width: 10; height: 10; radius: 5; anchors.verticalCenter: parent.verticalCenter; color: Tema.elemento(modelData.color) }
                    Interruptor { encendido: (p.g.calendarios || []).indexOf(modelData.id) >= 0
                                  onCambiado: x => p.hacer(["cuentas", "calendario", modelData.id, x ? "sí" : "no"], "cal-" + modelData.id) }
                }
            }
        }
    }

    // ── Aunori web: la página de cada quien, en su servidor (12 §11) ──────────────────────
    Grupo {
        titulo: Idioma.t("Aunori web")
        Fila {
            aj: p.aj; clave: "enlace"; titulo: Idioma.t("Tu página de Aunori")
            detalle: !p.web.direccion ? Idioma.t("Si la tienes en tu propio servidor, tus materias, pendientes y exámenes se ven igual en el teléfono y la tablet. Aunori no la necesita para funcionar.")
                   : p.web.estado === "aprobado" && !p.web.error && !Object.keys(p.web.rechazos || {}).length ? Idioma.t("Conectada · sincronizado {cuando}", { cuando: p.hace(p.web.ultima) })
                   : p.web.mensaje || ""
            Row {
                spacing: 6
                visible: !!p.web.direccion
                Boton { mini: true; tipo: "secundario"; texto: Idioma.t("Abrir"); onPulsado: p.abrir(p.web.direccion) }
                Boton { mini: true; tipo: "secundario"; texto: Idioma.t("Desconectar"); onPulsado: p.hacer(["enlace", "desconectar"], "enlace") }
            }
        }
        Row {
            visible: !p.web.direccion
            x: 14; spacing: 8; bottomPadding: 10
            width: parent.width - 28
            Campo { id: enlace; width: Math.min(420, parent.width - conectaEnlace.width - 8); pista: "https://aunori.….ts.net"
                    onAceptado: if (conectaEnlace.enabled) conectaEnlace.pulsado() }
            JuntoACampo {
                Boton { id: conectaEnlace; mini: true; texto: Idioma.t("Conectar"); enabled: /^(https:\/\/)?\S+\.\S+/.test(enlace.texto.trim())
                        onPulsado: p.hacer(["enlace", "conectar", enlace.texto.trim()], "enlace") }
            }
        }
        Fila {
            visible: !!p.web.direccion && p.web.estado === "aprobado"
            aj: p.aj; clave: "carpetas-web"; titulo: Idioma.t("También tus carpetas")
            detalle: !p.carpetas.activas ? Idioma.t("Tus proyectos quedan iguales aquí y allá. De tus materias sube lo que tengas aquí; lo de allá no se baja. Y lo que le encargues desde el teléfono se hace aquí, y tú lo apruebas.")
                   : p.carpetas.error || (p._copias.find(x => x.error) || {}).error
                     || (p.carpetas.ultima ? Idioma.n(p._copias.reduce((s, x) => s + (x.archivos || 0), 0), "1 archivo al día · {cuando}", "{n} archivos al día · {cuando}", { cuando: p.hace(p.carpetas.ultima) }) : Idioma.t("Copiando…"))
            Interruptor { encendido: !!p.carpetas.activas; onCambiado: x => p.hacer(["enlace", "carpetas", x ? "sí" : "no"], "carpetas-web") }
        }
        // falta mucho de golpe: no se quita nada hasta que la persona diga
        Repeater {
            model: p._copias.filter(x => x.faltan > 0)
            Fila {
                required property var modelData
                aj: p.aj; clave: "faltan-" + modelData.id; titulo: Idioma.t("Faltan {n} archivos en «{nombre}»", { n: modelData.faltan, nombre: modelData.nombre })
                detalle: Idioma.t("Están en un lado y en el otro ya no. ¿Los quitaste o se perdieron?")
                Row {
                    spacing: 6
                    Boton { mini: true; tipo: "secundario"; texto: Idioma.t("Los quité"); onPulsado: p.hacer(["enlace", "faltantes", modelData.id, "quitar"], "faltan-" + modelData.id) }
                    Boton { mini: true; texto: Idioma.t("Que regresen"); onPulsado: p.hacer(["enlace", "faltantes", modelData.id, "regresar"], "faltan-" + modelData.id) }
                }
            }
        }
    }

    // ── Conflictos ───────────────────────────────────────────────────────────────────────
    Grupo {
        titulo: Idioma.t("Conflictos")
        visible: p.conflictos.length > 0
        Fila {
            aj: p.aj; clave: "conflictos"; titulo: Idioma.t("Conflictos")
            detalle: Idioma.n(p.conflictos.length, "1 archivo por revisar", "{n} archivos por revisar")
            Boton { mini: true; tipo: "secundario"; texto: Idioma.t("Descartar todos")
                    onPulsado: p.hacer(["cuentas", "conflicto-descartar", "todos"], "conflictos") }
        }
        Repeater {
            model: p.conflictos
            Fila {
                required property var modelData
                aj: p.aj; clave: "conf-" + modelData.archivo
                titulo: "· " + (modelData.tipo || Idioma.t("Conflicto")) + (modelData.resumen ? ": " + modelData.resumen : "")
                detalle: (modelData.hora || "").slice(0, 16).replace("T", " ")
                Row { spacing: 6
                    Boton { mini: true; tipo: "secundario"; texto: Idioma.t("Abrir")
                            onPulsado: if (modelData.ruta) Abrir.cosa(modelData.ruta) }
                    Boton { mini: true; tipo: "secundario"; texto: Idioma.t("Descartar")
                            onPulsado: p.hacer(["cuentas", "conflicto-descartar", modelData.archivo], "conf-" + modelData.archivo) }
                }
            }
        }
    }

    // ── Drive: carpetas por elemento ─────────────────────────────────────────────────────
    Grupo {
        titulo: Idioma.t("Carpetas en Drive")
        visible: !!p.g.conectada && !!p.serv.drive
        Texto { visible: p.conCarpeta.length === 0; x: 14; width: parent.width - 28; wrapMode: Text.WordWrap
                estilo: "meta"; color: Tema.textoSecundario; topPadding: 8; bottomPadding: 10
                text: Idioma.t("Ningún elemento tiene una carpeta todavía. Agrégale una en Ajustes › Entornos para vincularla con Drive.") }
        Repeater {
            model: p.conCarpeta
            Fila {
                required property var modelData
                readonly property string remota: ((p.g.drive || {})[modelData.carpeta]) || ""
                aj: p.aj; clave: "d-" + modelData.id; titulo: modelData.nombre
                detalle: remota ? Idioma.t("↔ Drive: {carpeta}", { carpeta: remota }) : Idioma.t("Sin vincular")
                Boton { mini: true; tipo: remota ? "secundario" : "principal"; texto: remota ? Idioma.t("Quitar") : Idioma.t("Vincular")
                        onPulsado: p.hacer(["cuentas", "vincular", modelData.id].concat(remota ? ["quitar"] : []), "d-" + modelData.id) }
            }
        }
    }

    // ── Sin cliente: iCal de solo lectura (12 §2.4) ───────────────────────────────────────
    Grupo {
        titulo: Idioma.t("Calendarios de solo lectura")
        Fila {
            aj: p.aj; clave: "ical"; titulo: Idioma.t("Dirección iCal secreta")
            detalle: (c.ical || []).length ? Idioma.n(c.ical.length, "1 calendario · se ve, nada se crea en Google", "{n} calendarios · se ven, nada se crea en Google")
                     : Idioma.t("Pega la «dirección secreta en formato iCal» de un calendario de Google, o cualquier enlace .ics")
        }
        Repeater {
            model: p.c.ical || []
            Fila {
                required property int index
                aj: p.aj; clave: "ical-" + index; titulo: Idioma.t("Calendario {n}", { n: index + 1 }); detalle: Idioma.t("Solo lectura")
                Boton { mini: true; tipo: "secundario"; texto: Idioma.t("Quitar"); onPulsado: p.hacer(["cuentas", "ical", "quitar", String(index + 1)], "ical-" + index) }
            }
        }
        Row {
            x: 14; spacing: 8; bottomPadding: 10
            width: parent.width - 28
            Campo { id: ical; width: Math.min(420, parent.width - agregarIcal.width - 8); pista: "https://calendar.google.com/…/basic.ics"
                    onAceptado: if (agregarIcal.enabled) agregarIcal.pulsado() }
            JuntoACampo {
                Boton { id: agregarIcal; mini: true; texto: Idioma.t("Agregar")
                        enabled: /^(https|webcal):\/\/\S+\.\S+/.test(ical.texto.trim())
                        onPulsado: p.hacer(["cuentas", "ical", ical.texto.trim()], "ical") }
            }
        }
    }
}
