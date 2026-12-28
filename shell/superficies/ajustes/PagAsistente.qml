// SPDX-License-Identifier: GPL-3.0-or-later
// Ajustes › Asistente (05 §20, 13 §13): nombre, voz (escuchar antes de elegir), velocidad, qué IA usa
// primero, el oído, el dictado y la bitácora. Cada control es una acción «aunori asistente …», con
// registro y Deshacer. «Escuchar» no cambia nada: hace sonar la muestra (y baja la voz si hace falta).
import QtQuick
import Quickshell.Io
import qs.comun
import qs.controles

Pagina {
    id: p
    titulo: Idioma.t("Asistente")
    // De qué IA depende va siempre arriba, no solo cuando falta (13 §13.1); es el mismo mensaje del instalador y del README
    explica: Idioma.t("Nori no trae una IA propia ni usa una en tu computadora: responde con la que tú ya tengas (Claude Code, Antigravity con Gemini, u opencode), con tu cuenta y por internet. Tu voz se convierte en texto aquí. A esa IA le llega texto, y una imagen de la pantalla solo si preguntas por algo que ves. Lo de todos los días, como subir el volumen, funciona sin IA.") + "\n\n"
             + (listo ? Idioma.t("Para peticiones rápidas del equipo y para pensar tus proyectos; no para platicar. Háblale con Super + Espacio, escríbele con Super + Alt + Espacio y dicta con Super + Shift + Espacio.")
                      : Idioma.t("Sirve para peticiones rápidas del equipo (ajustes, abrir, instalar), para pensar tus proyectos y para dictar. No es para platicar. Es opcional."))
    readonly property var a: (p.est || {}).asistente || ({})
    readonly property var cfg: a.ajustes || ({})
    readonly property var voz: cfg.voz || ({})
    readonly property var oido: cfg.oido || ({})
    readonly property var bit: cfg.bitacora || ({})
    readonly property var ias: a.cerebros || []
    readonly property bool hayIa: ias.some(c => c.instalado)
    readonly property string vozActual: voz.motor === "piper" || voz.motor === "natural" ? (voz.voz || "") : ""
    readonly property var instaladas: (a.voces || []).map(v => v.voz)
    function nombreIa(c) { return ({ claude: "Claude Code", agy: "Antigravity", opencode: "opencode" })[c] || c }
    // «natural-F2» → «Mujer 2»; «es_MX-claude-high» → «es-MX · claude, alta»
    function nombreVoz(v) {
        const h = String(v).match(/^natural-([FM])(\d)$/)
        if (h) return h[1] === "F" ? Idioma.t("Mujer {n}", { n: h[2] }) : Idioma.t("Hombre {n}", { n: h[2] })
        const m = String(v).match(/^([a-z]{2})_([A-Z]{2})-(.+?)-(x_low|low|medium|high)$/)
        if (!m) return String(v)
        const cal = ({ high: Idioma.t("alta"), medium: Idioma.t("media"), low: Idioma.t("baja"), x_low: Idioma.t("muy baja") })[m[4]]
        return Idioma.t("{idioma} · {voz}, {calidad}", { idioma: m[1] + "-" + m[2], voz: m[3], calidad: cal })
    }

    // sin su módulo solo se ofrece ponerlo; apagado (13 §13.1), solo encenderlo o quitarlo: nada de lo demás haría algo
    readonly property bool puesto: falta("asistente") === ""
    readonly property bool listo: puesto && a.apagado !== true
    Grupo {
        visible: !p.puesto
        Fila { aj: p.aj; clave: "ast-instalar"; titulo: Idioma.t("Aún no está instalado")
               detalle: Idioma.t("Se bajan unos 500 MB. Después, en esta página, eliges su voz y con qué IA responde")
            Boton { mini: true; texto: Idioma.t("Instalar…"); onPulsado: p.hacer(["sis", "modulo", "asistente"], "ast-instalar") } }
    }
    Grupo {
        visible: p.puesto
        Fila { aj: p.aj; clave: "ast-encendido"; titulo: Idioma.t("Usar el asistente")
               detalle: p.listo ? Idioma.t("Al apagarlo deja de escuchar, suelta la memoria y se va de la barra y de los atajos")
                                : Idioma.t("Apagado: no escucha, no usa memoria y no está en la barra ni en los atajos. Sigue así al reiniciar")
            Interruptor { encendido: p.listo
                          onCambiado: x => p.hacer(["asistente", "encendido", x ? "sí" : "no"], "ast-encendido") } }
    }
    Grupo {
        visible: p.listo && p.a.encendido === false
        Fila { aj: p.aj; clave: "ast-parado"; titulo: Idioma.t("El asistente está detenido"); detalle: Idioma.t("No escucha ni contesta hasta que lo enciendas")
            Boton { mini: true; texto: Idioma.t("Encender"); onPulsado: p.hacer(["sis", "encender", "asistente"], "ast-parado") } }
    }

    // «Escuchar»: suena la muestra con esa voz (la baja antes si no está)
    property string sonando: ""
    property string errorVoz: ""
    Process {
        id: muestra
        stderr: StdioCollector { onStreamFinished: p.errorVoz = text.trim().split("\n").pop() || "" }
        onExited: code => { if (code === 0) p.errorVoz = ""; p.sonando = ""; if (p.aj) p.aj.leer() }
    }
    // Bajar Parakeet (13 §10.1): dice por dónde va y, al terminar, lo pone
    property string dicenOido: ""
    Process {
        id: bajaOido
        command: ["aunori-asistente", "oido", "bajar"]
        stderr: SplitParser { onRead: t => p.dicenOido = t.trim() }
        onExited: code => { if (code === 0) { p.dicenOido = ""; p.hacer(["asistente", "oido-motor", "parakeet"], "ast-oido") } else if (p.aj) p.aj.leer() }
    }
    function escuchar(v) {
        if (muestra.running) return
        errorVoz = ""; sonando = v
        muestra.command = ["aunori-asistente", "voces", "probar", v]
        muestra.running = true
    }

    Grupo {
        visible: p.listo
        Fila { aj: p.aj; clave: "ast-nombre"; titulo: Idioma.t("Nombre")
               detalle: Idioma.t("Cómo se presenta. Escribe y pulsa Intro.")
            Campo { id: nombre; width: Math.min(220, p.width - 40); texto: p.cfg.nombre || ""; pista: Idioma.t("Asistente")
                    onAceptado: if (nombre.texto.trim() && nombre.texto.trim() !== p.cfg.nombre) p.hacer(["asistente", "nombre", nombre.texto.trim()], "ast-nombre") } }
        Fila { id: teclas; aj: p.aj; clave: "ast-teclas"; titulo: Idioma.t("Teclas")
               // si un atajo propio tomó esa tecla mientras estaba apagado, manda ese (13 §13.1)
               readonly property var tomada: Estado.atajos.find(x => x.id === "asistente" && x.activo === false) || null
               detalle: tomada ? Idioma.t("Super + Espacio la usa tu atajo «{nombre}». Cámbiala en Atajos (Super + F8) para hablarle con ella.", { nombre: Idioma.t(tomada.detalle || "") })
                               : Idioma.t("Un toque escucha hasta que haces una pausa; mantenerla, mientras la tengas pulsada. Esc cancela.")
            Texto { visible: !teclas.tomada; text: "Super + " + Idioma.t("Espacio"); estilo: "tecla"; color: Tema.textoFuerte } }
    }

    // «Enseñarle mi voz»: la tarjeta guía; aquí solo se arranca (y se baja lo que falte)
    property string dicenVoz: ""
    Process {
        id: aprende
        stdout: StdioCollector { onStreamFinished: if (text.trim()) p.dicenVoz = text.trim().split("\n").pop() }
        stderr: StdioCollector { onStreamFinished: if (text.trim()) p.dicenVoz = text.trim().split("\n").pop() }
        onExited: if (p.aj) p.aj.leer()
    }
    function ensenar(args) { if (!aprende.running) { dicenVoz = ""; aprende.command = ["aunori-asistente", "aprender"].concat(args); aprende.running = true } }
    Connections { target: Asistente; function onEstadoChanged() { if (Asistente.estado === "respuesta" && p.aj) p.aj.leer() } }

    Grupo {
        visible: p.listo
        titulo: Idioma.t("Voz")
        Fila { aj: p.aj; clave: "ast-voz"; titulo: Idioma.t("Voz")
               detalle: p.vozActual ? Idioma.t("Responde en voz alta con {voz}", { voz: p.nombreVoz(p.vozActual) })
                                    : Idioma.t("Sin voz: responde solo con la tarjeta")
            Fluye { maximo: Math.min(440, p.width - 60)
                Chip { texto: Idioma.t("Ninguna"); elegido: p.vozActual === ""; icono: elegido ? "hecho" : "silencio"
                       onPulsado: if (p.vozActual !== "") p.hacer(["asistente", "voz", "ninguna"], "ast-voz") }
                Repeater { model: p.instaladas
                    Chip { required property string modelData; texto: p.nombreVoz(modelData); elegido: modelData === p.vozActual
                           icono: elegido ? "hecho" : "volumen"
                           onPulsado: if (!elegido) p.hacer(["asistente", "voz", modelData], "ast-voz") } } } }
        Fila { aj: p.aj; clave: "ast-escuchar"; titulo: Idioma.t("Escuchar las voces")
               detalle: p.errorVoz ? p.errorVoz
                        : p.sonando ? (p.instaladas.indexOf(p.sonando) < 0 ? Idioma.t("Bajando {voz}…", { voz: p.nombreVoz(p.sonando) }) : Idioma.t("Sonando…"))
                        : Idioma.t("Oye cada una antes de elegirla. Las que tienen flecha se bajan primero: Mujer y Hombre, todas juntas, unos 550 MB; las demás, de 60 a 110 MB cada una.")
            Fluye { maximo: Math.min(440, p.width - 60)
                Repeater { model: p.instaladas.concat(p.a.descargables || [])
                    Chip { required property string modelData; texto: p.nombreVoz(modelData)
                           icono: p.sonando === modelData ? "musica" : (p.instaladas.indexOf(modelData) < 0 ? "descargar" : "reproducir")
                           elegido: p.sonando === modelData
                           onPulsado: p.escuchar(modelData) } } } }
        Fila { aj: p.aj; clave: "ast-velocidad"; titulo: Idioma.t("Velocidad de la voz"); visible: p.vozActual !== ""
            Segmentado { readonly property var v: [0.8, 1, 1.25]
                         opciones: [Idioma.t("Lenta"), Idioma.t("Normal"), Idioma.t("Rápida")]
                         actual: v.indexOf(Number(p.voz.velocidad || 1))
                         onElegido: i => p.hacer(["asistente", "velocidad", String(v[i])], "ast-velocidad") } }
        Fila { aj: p.aj; clave: "ast-ordenes"; titulo: Idioma.t("Al cumplir una orden"); visible: p.vozActual !== ""
               detalle: Idioma.t("Lo que hizo se nota solo; si falla o le preguntas algo, lo dice. Con un juego enfrente, nunca suena")
            Segmentado { readonly property var v: ["tono", "voz", "nada"]
                         opciones: [Idioma.t("Un tono"), Idioma.t("Decirlo"), Idioma.t("Nada")]
                         actual: Math.max(0, v.indexOf(String(p.voz.ordenes || "tono")))
                         onElegido: i => p.hacer(["asistente", "ordenes", v[i]], "ast-ordenes") } }
        Fila { aj: p.aj; clave: "ast-escritas"; titulo: Idioma.t("Al contestar lo que le escribes"); visible: p.vozActual !== ""
               detalle: Idioma.t("Super + Alt + Espacio abre un cuadro para escribirle. Escribiendo, el micrófono no se abre")
            Segmentado { readonly property var v: ["nada", "voz"]
                         opciones: [Idioma.t("Solo por escrito"), Idioma.t("También decirlo")]
                         actual: Math.max(0, v.indexOf(String(p.voz.escritas || "nada")))
                         onElegido: i => p.hacer(["asistente", "escritas", v[i]], "ast-escritas") } }
        Fila { aj: p.aj; clave: "ast-interrumpir"; titulo: Idioma.t("Hablarle encima lo calla"); visible: p.vozActual !== ""
               detalle: Idioma.t("Si hablas mientras contesta, se calla y te escucha. Con audífonos Bluetooth, su voz suena como de teléfono: con «Sin Bluetooth», ahí solo lo calla la tecla")
            Segmentado { readonly property var v: ["sí", "sin-bluetooth", "no"]
                         opciones: [Idioma.t("Sí"), Idioma.t("Sin Bluetooth"), Idioma.t("No")]
                         actual: Math.max(0, v.indexOf(String(p.oido.interrumpir ?? "sí")))
                         onElegido: i => p.hacer(["asistente", "interrumpir", v[i]], "ast-interrumpir") } }
        Fila { aj: p.aj; clave: "ast-en-vivo"; titulo: Idioma.t("Ver lo que digo mientras hablo")
               detalle: Idioma.t("«Automático» lo muestra si tu equipo alcanza; si no, sale en tu primera pausa")
            Segmentado { readonly property var v: ["auto", "sí", "no"]
                         opciones: [Idioma.t("Automático"), Idioma.t("Sí"), Idioma.t("No")]
                         actual: Math.max(0, v.indexOf(String(p.oido.en_vivo ?? "auto")))
                         onElegido: i => p.hacer(["asistente", "en-vivo", v[i]], "ast-en-vivo") } }
        Fila { aj: p.aj; clave: "ast-senales"; titulo: Idioma.t("Sonidos al escuchar")
               detalle: Idioma.t("Una nota cuando empieza a escucharte y otra cuando termina")
            Segmentado { readonly property var v: ["todas", "escucha", "no"]
                         opciones: [Idioma.t("Los dos"), Idioma.t("Al empezar"), Idioma.t("Ninguno")]
                         actual: Math.max(0, v.indexOf(String(p.voz.senales || "todas")))
                         onElegido: i => p.hacer(["asistente", "senales", v[i]], "ast-senales") } }
        Fila { aj: p.aj; clave: "ast-luz"; titulo: Idioma.t("Luz arriba de la pantalla")
               detalle: Idioma.t("Un color al escuchar, otro al contestar y una luz que corre mientras piensa")
            Interruptor { encendido: p.cfg.luz !== false
                          onCambiado: x => p.hacer(["asistente", "luz", x ? "sí" : "no"], "ast-luz") } }
        // 13 §10.6: solo si Claude Code está instalado; sin voz, atenuado y diciendo por qué
        Fila { aj: p.aj; clave: "ast-claude-code"; titulo: Idioma.t("Claude Code en voz alta")
               visible: (p.ias || []).some(x => x.nombre === "claude" && x.instalado)
               detalle: p.vozActual !== "" ? Idioma.t("Dice lo que responde Claude Code en la terminal, sin el código ni las tablas")
                                           : Idioma.t("Primero elige una voz")
            Segmentado { readonly property var v: ["no", "siempre", "sin_verla"]
                         enabled: p.vozActual !== ""; opacity: enabled ? 1 : 0.45
                         opciones: [Idioma.t("No"), Idioma.t("Siempre"), Idioma.t("Si no la veo")]
                         actual: Math.max(0, v.indexOf(String(p.voz.claude_code || "no")))
                         onElegido: i => p.hacer(["asistente", "claude-code", v[i]], "ast-claude-code") } }
    }

    Grupo {
        visible: p.listo
        titulo: Idioma.t("Inteligencia")
        Fila { aj: p.aj; clave: "ast-ia"; titulo: Idioma.t("IA preferida")
               detalle: {
                   if (!p.hayIa) return Idioma.t("La voz y el dictado ya funcionan en tu equipo, pero aún no hay ninguna IA instalada.")
                   const no = p.ias.filter(c => !c.instalado).map(c => p.nombreIa(c.nombre))
                   return Idioma.t("Recibe como texto, con tu cuenta, lo que le pides; tu voz no sale del equipo.") + " "
                        + (no.length ? Idioma.t("Si no responde, prueba la siguiente. No instaladas: {lista}.", { lista: no.join(", ") })
                                     : Idioma.t("Si no responde, prueba la siguiente."))
               }
            Fluye { maximo: Math.min(440, p.width - 60)
                Repeater { model: p.ias      // las que no están instaladas, atenuadas y sin elegir
                    Chip { required property var modelData
                           texto: p.nombreIa(modelData.nombre); elegido: modelData.nombre === (p.cfg.cerebros || [])[0]
                           icono: elegido ? "hecho" : ""
                           enabled: modelData.instalado; opacity: enabled ? 1 : 0.45
                           onPulsado: if (!elegido) p.hacer(["asistente", "cerebros", modelData.nombre], "ast-ia") } } } }
        Fila { visible: !p.hayIa; aj: p.aj; clave: "ast-conectar"; titulo: Idioma.t("Cómo conectar una IA")
               detalle: Idioma.t("Instala una y entra con tu cuenta; aparecerá activa aquí arriba. opencode trae modelos con cuota gratuita")
            Fluye { maximo: Math.min(440, p.width - 60)
                Repeater { model: ["opencode", "Antigravity", "Claude Code"]
                    Boton { required property var modelData; mini: true; tipo: "secundario"; texto: Idioma.t("Instalar {app}", { app: modelData })
                            onPulsado: p.hacer(["apps", "instalar", modelData], "ast-conectar") } } } }
        Fila { aj: p.aj; clave: "ast-cosas"; titulo: Idioma.t("Conocer tu agenda y tus tareas")
               detalle: Idioma.t("Le da a la IA tus lugares, eventos, tareas y notas, para que pueda cambiarlos cuando se lo pidas")
                        + (Estado.googleConectada ? ". " + Idioma.t("También los que llegan de Google") : "")
            Interruptor { encendido: (p.cfg.datos || {}).aunori !== false
                          onCambiado: x => p.hacer(["asistente", "cosas", x ? "sí" : "no"], "ast-cosas") } }
        Fila { aj: p.aj; clave: "ast-equipo"; titulo: Idioma.t("Conocer tu equipo")
               detalle: Idioma.t("Le da a la IA cómo se llaman y cómo están tus pantallas, redes, audífonos y volumen, para que pueda cambiarlos por su nombre")
            Interruptor { encendido: (p.cfg.datos || {}).equipo !== false
                          onCambiado: x => p.hacer(["asistente", "equipo", x ? "sí" : "no"], "ast-equipo") } }
        Fila { aj: p.aj; clave: "ast-encargos"; titulo: Idioma.t("Guardar lo que escribe")
               detalle: Idioma.t("Antes de escribir un archivo o código siempre pregunta. «Al terminar» lo guarda, con Deshacer; «Lo reviso» te enseña los cambios primero")
            Segmentado { readonly property var v: ["solo", "revisar"]
                         opciones: [Idioma.t("Al terminar"), Idioma.t("Lo reviso")]
                         actual: Math.max(0, v.indexOf(String((p.cfg.encargos || {}).aplicar || "solo")))
                         onElegido: i => p.hacer(["asistente", "encargos", v[i]], "ast-encargos") } }
        Fila { aj: p.aj; clave: "ast-documentos"; titulo: Idioma.t("Documentos nuevos")
               detalle: Idioma.t("Word y Excel los abre cualquiera; OpenDocument es el formato de LibreOffice")
            Segmentado { readonly property var v: ["word", "libre"]
                         opciones: ["Word", "OpenDocument"]
                         actual: v.indexOf(String((p.cfg.documentos || {}).formato || "word"))
                         onElegido: i => p.hacer(["asistente", "documentos", v[i]], "ast-documentos") } }
        Fila { aj: p.aj; clave: "ast-correo"; titulo: Idioma.t("Preparar correos en")
               detalle: Idioma.t("Lo deja escrito para que lo revises. Nunca lo envía")
            Segmentado { readonly property var v: ["auto", "app", "gmail", "outlook"]
                         opciones: [Idioma.t("Automático"), Idioma.t("La app"), "Gmail", "Outlook"]
                         actual: v.indexOf(String(p.cfg.correo || "auto"))
                         onElegido: i => p.hacer(["asistente", "correo", v[i]], "ast-correo") } }
        Fila { aj: p.aj; clave: "ast-ventana"; titulo: Idioma.t("Ver la ventana activa")
               detalle: Idioma.t("Le dice a la IA el nombre y el título de la ventana que tienes enfrente, y lo que está sonando")
            Interruptor { encendido: (p.cfg.datos || {}).ventana_activa !== false
                          onCambiado: x => p.hacer(["asistente", "ventana", x ? "sí" : "no"], "ast-ventana") } }
        Fila { aj: p.aj; clave: "ast-leer"; titulo: Idioma.t("Leer archivos")
               detalle: Idioma.t("Los de la carpeta del lugar, cuando la IA los necesita; nunca los de fuera")
            Segmentado { readonly property var v: ["sí", "preguntar", "no"]
                         readonly property string ahora: {   // como lo entiende el motor (_permiso_leer)
                             const x = String((p.cfg.datos || {}).leer_archivos ?? "preguntar").toLowerCase()
                             return ["sí", "si", "siempre", "true"].includes(x) ? "sí" : ["no", "false"].includes(x) ? "no" : "preguntar" }
                         opciones: [Idioma.t("Sí"), Idioma.t("Preguntar"), Idioma.t("No")]
                         actual: v.indexOf(ahora)
                         onElegido: i => p.hacer(["asistente", "leer", v[i]], "ast-leer") } }
        Fila { aj: p.aj; clave: "ast-capturas"; titulo: Idioma.t("Ver la pantalla")
               detalle: Idioma.t("Cuando le preguntas por lo que ves. No pide permiso, pero siempre avisa; la captura se borra al responder")
            Segmentado { readonly property var v: ["sí", "preguntar", "no"]
                         readonly property string ahora: {
                             const x = String((p.cfg.datos || {}).capturas ?? "sí").toLowerCase()
                             return ["sí", "si", "siempre", "true"].includes(x) ? "sí" : x === "preguntar" ? "preguntar" : "no" }
                         opciones: [Idioma.t("Sí"), Idioma.t("Preguntar"), Idioma.t("No")]
                         actual: v.indexOf(ahora)
                         onElegido: i => p.hacer(["asistente", "capturas", v[i]], "ast-capturas") } }
        Fila { aj: p.aj; clave: "ast-juego"; titulo: Idioma.t("Modo juego")
               detalle: Idioma.t("Con un juego enfrente, responde como compañero de juego: corto y sin spoilers. Nunca toca el juego")
            Interruptor { encendido: (p.cfg.juego || {}).activo === true
                          onCambiado: x => p.hacer(["asistente", "juego", x ? "sí" : "no"], "ast-juego") } }
    }

    Grupo {
        visible: p.listo && p.hayIa
        titulo: Idioma.t("Modelo y esfuerzo")
        Repeater {      // 13 §4.3: el nombre lo busca el motor en la lista del programa («haiku», «deepseek»)
            model: p.ias.filter(c => c.instalado)
            Fila {
                id: mia
                required property var modelData
                readonly property string ia: modelData.nombre
                aj: p.aj; clave: "ast-modelo-" + ia; titulo: p.nombreIa(ia)
                detalle: Idioma.t("Escribe el modelo y pulsa Intro. Más esfuerzo piensa mejor y tarda más.")
                Column { spacing: 8
                    Campo { id: modelo; width: Math.min(300, p.width - 60); texto: (p.cfg.modelos || {})[mia.ia] || ""; pista: Idioma.t("El que trae puesto")
                            onAceptado: p.hacer(["asistente", "modelo", mia.ia, modelo.texto.trim() || "normal"], mia.clave) }
                    Fluye { maximo: Math.min(440, p.width - 60)
                        Repeater { model: [["modo", "", Idioma.t("Según el modo")], ["bajo", "low", Idioma.t("Bajo")], ["medio", "medium", Idioma.t("Medio")],
                                           ["alto", "high", Idioma.t("Alto")], ["muy-alto", "xhigh", Idioma.t("Muy alto")], ["máximo", "max", Idioma.t("Máximo")]]
                            Chip { required property var modelData; filtro: true; texto: modelData[2]
                                   elegido: ((p.cfg.esfuerzo_ia || {})[mia.ia] || "") === modelData[1]
                                   onPulsado: if (!elegido) p.hacer(["asistente", "esfuerzo", mia.ia, modelData[0]], mia.clave) } } } } }
        }
    }

    Grupo {
        visible: p.listo
        titulo: Idioma.t("Oído y dictado")
        // 13 §10.5: apagado de fábrica; encendido, el micrófono queda abierto (lo dice el indicador de la barra)
        Fila { aj: p.aj; clave: "ast-palabra"; titulo: Idioma.t("Despertar con su nombre")
               detalle: (p.cfg.palabra || {}).activa === true && Asistente.motivo !== "" ? Asistente.motivo
                        : Idioma.t("Escucha siempre, en el equipo, hasta oír «{nombre}». El micrófono queda abierto y gasta procesador; se pausa si suena música por la bocina, o en ahorro sin el cargador.", { nombre: p.cfg.nombre || Idioma.t("Asistente") })
            Interruptor { encendido: (p.cfg.palabra || {}).activa === true; enabled: !!p.a.oido
                          onCambiado: x => p.hacer(["asistente", "palabra", x ? "sí" : "no"], "ast-palabra") } }
        Fila { aj: p.aj; clave: "ast-con-musica"; titulo: Idioma.t("Oír su nombre con música"); visible: (p.cfg.palabra || {}).activa === true
               detalle: Idioma.t("Con audífonos el micrófono no oye la música. Por la bocina, una canción puede taparte o decir su nombre")
            Segmentado { readonly property var v: ["audifonos", "siempre", "no"]
                         opciones: [Idioma.t("Con audífonos"), Idioma.t("Siempre"), Idioma.t("No")]
                         actual: Math.max(0, v.indexOf(String(p.a.palabra_musica || "audifonos")))
                         onElegido: i => p.hacer(["asistente", "con-musica", v[i]], "ast-con-musica") } }
        Fila { aj: p.aj; clave: "ast-aprender"; titulo: Idioma.t("Enseñarle mi voz")
               visible: (p.cfg.palabra || {}).activa === true
               detalle: aprende.running && !p.a.nombre_aprendido ? Idioma.t("Preparando…")
                        : p.dicenVoz ? p.dicenVoz
                        : p.a.nombre_aprendido ? Idioma.t("Ya sabe cómo dices «{nombre}»: no hace falta alzar la voz. Guarda los rasgos del sonido, no el audio.", { nombre: p.cfg.nombre || Idioma.t("Asistente") })
                        : Idioma.t("Di su nombre 5 veces y lo reconocerá sin alzar la voz ni repetirlo. Guarda los rasgos del sonido, no el audio.")
            Row { spacing: 8
                Boton { mini: true; texto: p.a.nombre_aprendido ? Idioma.t("Otra vez") : Idioma.t("Enseñarle"); enabled: !aprende.running && !!p.a.oido
                        onPulsado: p.ensenar([]) }
                Boton { mini: true; tipo: "secundario"; visible: !!p.a.nombre_aprendido; texto: Idioma.t("Olvidar"); enabled: !aprende.running
                        onPulsado: p.ensenar(["olvidar"]) } } }
        Fila { aj: p.aj; clave: "ast-sensibilidad"; titulo: Idioma.t("Sensibilidad"); visible: !!p.a.nombre_aprendido && (p.cfg.palabra || {}).activa === true
               detalle: Idioma.t("«Alta» lo despierta con menos parecido, pero también más por error")
            Segmentado { readonly property var v: ["baja", "normal", "alta"]
                         opciones: [Idioma.t("Baja"), Idioma.t("Normal"), Idioma.t("Alta")]
                         actual: Math.max(0, v.indexOf(String((p.cfg.palabra || {}).sensibilidad || "normal")))
                         onElegido: i => p.hacer(["asistente", "sensibilidad", v[i]], "ast-sensibilidad") } }
        Fila { aj: p.aj; clave: "ast-seguir"; titulo: Idioma.t("Seguir la conversación")
               detalle: Idioma.t("Al terminar de responder vuelve a escuchar, sin tecla ni nombre. Di «gracias» para terminar.")
            Segmentado { readonly property var v: [0, 5, 8, 15]
                         opciones: [Idioma.t("No"), "5 s", "8 s", "15 s"]
                         actual: v.indexOf(Number(p.oido.seguir ?? 8))
                         onElegido: i => p.hacer(["asistente", "seguir", String(v[i])], "ast-seguir") } }
        Fila { aj: p.aj; clave: "ast-atencion"; titulo: Idioma.t("A qué le hace caso"); visible: Number(p.oido.seguir ?? 8) > 0
               detalle: Idioma.t("Mientras sigue la conversación. «Lo que es para él»: si platicas con alguien, suena una canción o solo dices «ajá», se queda callado")
            Segmentado { readonly property var v: ["normal", "nombre", "todo"]
                         opciones: [Idioma.t("Lo que es para él"), Idioma.t("Solo su nombre"), Idioma.t("Todo")]
                         actual: Math.max(0, v.indexOf(String(p.oido.atencion || "normal")))
                         onElegido: i => p.hacer(["asistente", "atencion", v[i]], "ast-atencion") } }
        Fila { aj: p.aj; clave: "ast-pausa"; titulo: Idioma.t("Cuánto te espera")
               detalle: Idioma.t("El silencio con que sabe que terminaste. Si la frase quedó a medias, espera más por su cuenta")
            Segmentado { readonly property var v: [0.5, 0.7, 1.2]
                         opciones: [Idioma.t("Poco"), Idioma.t("Normal"), Idioma.t("Con calma")]
                         actual: v.indexOf(Number(p.oido.pausa ?? 0.7))
                         onElegido: i => p.hacer(["asistente", "pausa", String(v[i])], "ast-pausa") } }
        IdiomasAsistente { pag: p }
        Fila { aj: p.aj; clave: "ast-medios"; titulo: Idioma.t("Pausar lo que suena")
               detalle: Idioma.t("Mientras escucha o habla, pausa la música y los videos; al terminar, siguen")
            Interruptor { encendido: p.oido.pausar_medios !== false
                          onCambiado: x => p.hacer(["asistente", "medios", x ? "sí" : "no"], "ast-medios") } }
        Fila { id: oidoFila; aj: p.aj; clave: "ast-oido"; titulo: Idioma.t("Reconocer la voz")
               readonly property var hay: p.a.oidos || []
               readonly property bool bajado: hay.includes("parakeet")
               detalle: p.dicenOido !== "" ? p.dicenOido
                        : Asistente.relevo !== "" ? Asistente.relevo
                        : p.a.oido === "parakeet" ? Idioma.t("En el equipo, con Parakeet: entiende mejor, va igual con batería y no usa la gráfica. Ocupa cerca de 1,5 GB de memoria")
                        : bajado ? Idioma.t("En el equipo, con {motor}. Parakeet entiende mejor y no usa la gráfica", { motor: p.a.oido })
                        : p.a.oido ? Idioma.t("En el equipo, con {motor}. Parakeet entiende mejor y no usa la gráfica; se baja una vez", { motor: p.a.oido })
                        : Idioma.t("Falta con qué reconocer la voz: baja Parakeet")
            Row { spacing: 8
                Boton { mini: true; visible: !oidoFila.bajado; enabled: !bajaOido.running
                        texto: bajaOido.running ? Idioma.t("Bajando…") : Idioma.t("Bajar Parakeet ({mb} MB)", { mb: p.a.parakeet_mb || 671 })
                        onPulsado: { p.dicenOido = Idioma.t("Preparando…"); bajaOido.running = true } }
                Segmentado { visible: oidoFila.bajado && oidoFila.hay.length > 1
                             opciones: ["Parakeet", "Whisper"]; actual: p.a.oido === "parakeet" ? 0 : 1
                             onElegido: i => p.hacer(["asistente", "oido-motor", i === 0 ? "parakeet" : "whisper"], "ast-oido") } } }
        Fila { aj: p.aj; clave: "ast-oido-modelo"; titulo: Idioma.t("Precisión de Whisper"); visible: String(p.a.oido || "").includes("whisper")
               detalle: Idioma.t("«Preciso» entiende mejor; «Ligero» gasta menos")
            Segmentado { readonly property var v: ["base", "small"]
                         opciones: [Idioma.t("Ligero"), Idioma.t("Preciso")]; actual: v.indexOf(p.oido.modelo || "small")
                         onElegido: i => p.hacer(["asistente", "oido-modelo", v[i]], "ast-oido-modelo") } }
        Fila { aj: p.aj; clave: "ast-aceleracion"; titulo: Idioma.t("Con qué reconoce"); visible: p.a.oido === "openai-whisper"
               detalle: Idioma.t("«Automático» usa la gráfica NVIDIA con el equipo conectado y sin un juego enfrente: unas diez veces más rápido")
            Segmentado { readonly property var v: ["auto", "cpu", "cuda"]
                         opciones: [Idioma.t("Automático"), Idioma.t("Procesador"), Idioma.t("Gráfica")]
                         actual: Math.max(0, v.indexOf(String(p.oido.aceleracion || "auto")))
                         onElegido: i => p.hacer(["asistente", "oido-aceleracion", v[i]], "ast-aceleracion") } }
        Fila { aj: p.aj; clave: "ast-cargado"; titulo: Idioma.t("Mantener cargado"); visible: !!p.a.oido
               detalle: p.a.oido === "parakeet" ? Idioma.t("Responde un par de segundos antes, a cambio de cerca de 1,5 GB de memoria")
                                                : Idioma.t("Responde un par de segundos antes, a cambio de unos 500 MB de memoria")
            Interruptor { encendido: p.oido.cargado === "siempre"
                          onCambiado: x => p.hacer(["asistente", "oido-cargado", x ? "siempre" : "al-usar"], "ast-cargado") } }
        Fila { aj: p.aj; clave: "ast-signos"; titulo: Idioma.t("Signos hablados")
               detalle: Idioma.t("Al dictar, «punto», «coma» y «nueva línea» se escriben como signos")
            Interruptor { encendido: (p.cfg.dictado || {}).signos_hablados !== false
                          onCambiado: x => p.hacer(["asistente", "signos", x ? "sí" : "no"], "ast-signos") } }
    }

    Grupo {
        visible: p.listo
        titulo: Idioma.t("Bitácora")
        Fila { aj: p.aj; clave: "ast-bitacora"; titulo: Idioma.t("Guardar las conversaciones")
               detalle: Idioma.t("En Markdown, en la carpeta del lugar o en Documentos › Conversaciones con IA, para revisar qué hizo")
            Interruptor { encendido: p.bit.activa !== false
                          onCambiado: x => p.hacer(["asistente", "bitacora", x ? "sí" : "no"], "ast-bitacora") } }
        Fila { aj: p.aj; clave: "ast-dias"; titulo: Idioma.t("Cuánto tiempo"); visible: p.bit.activa !== false
            Segmentado { readonly property var v: [0, 30, 90]
                         opciones: [Idioma.t("Siempre"), Idioma.t("30 días"), Idioma.t("90 días")]; actual: v.indexOf(Number(p.bit.dias || 0))
                         onElegido: i => p.hacer(["asistente", "bitacora-dias", String(v[i])], "ast-dias") } }
    }

    // 13 §13.1: abre una terminal que dice qué se borra y pregunta
    Grupo {
        visible: p.puesto
        Fila { aj: p.aj; clave: "ast-quitar"; titulo: Idioma.t("Quitar del equipo")
               detalle: (p.a.ocupa || 0) > 1048576 ? Idioma.t("Borra también sus modelos y sus voces: libera {tam}. Tus conversaciones guardadas se quedan", { tam: p.tam(p.a.ocupa) })
                                                   : Idioma.t("Borra también lo que haya bajado. Tus conversaciones guardadas se quedan")
            Boton { mini: true; tipo: "peligro"; texto: Idioma.t("Quitar…"); onPulsado: p.hacer(["sis", "quitar", "asistente"], "ast-quitar") } }
    }
}
