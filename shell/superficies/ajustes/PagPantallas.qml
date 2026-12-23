// SPDX-License-Identifier: GPL-3.0-or-later
// Ajustes › Pantallas: brillo, luz nocturna, cómo se usan varias pantallas y, por cada pantalla,
// resolución, frecuencia, escala y (la otra) de qué lado está, con un mapa. La externa
// cambia al momento con 15 s para confirmar; la interna se guarda y se aplica al volver a entrar, con
// una fila «Por aplicar» que lo dice y deja cerrar sesión o descartar. La escala de
// la interna cambia al momento, con el mismo modo y 15 s para confirmar.
import QtQuick
import Quickshell
import Quickshell.Io
import qs.comun
import qs.controles

Pagina {
    id: p
    titulo: Idioma.t("Pantallas")
    explica: Idioma.t("Brillo, luz nocturna, y la resolución, frecuencia, escala y lugar de cada pantalla.")
    readonly property var lista: p.est.pantallas || []
    readonly property var encendidas: lista.filter(x => !x.disabled && x.mirrorOf === "none")
    readonly property var noche: Object.assign({ intensidad: 53, horario: "manual", desde: "21:00", hasta: "07:00", apagar: "" },
                                               (Estado.ajustes.pantalla || {}).noche || {})
    function kelvin(i) { return Math.round((6020 - 32.2 * Math.max(10, Math.min(100, i))) / 10) * 10 }
    readonly property var modos: Monitores.modos.map(x => x.m)
    // Hyprland solo acepta escalas que dejan un tamaño lógico entero (en pasos de 1/120): en 2560 × 1600,
    // 150 % y 175 % no existen. Por pantalla: la válida más cercana a cada meta, sin repetir
    function escalasDe(m) {
        const metas = [1, 1.25, 1.33, 1.5, 1.6, 1.75, 2], l = []
        const mw = m.width || 0, mh = m.height || 0
        const w = (m.transform || 0) % 2 ? mh : mw, h = (m.transform || 0) % 2 ? mw : mh
        if (w <= 0 || h <= 0) return [1]
        const validas = []
        for (let k = 120; k <= 240; k++) if ((w * 120) % k === 0 && (h * 120) % k === 0) validas.push(k / 120)
        if (!validas.length) return [1]
        for (const t of metas) {
            const c = validas.reduce((b, x) => Math.abs(x - t) < Math.abs(b - t) ? x : b, validas[0])
            if (Math.abs(c - t) < 0.09 && !l.some(x => Math.abs(x - c) < 0.001)) l.push(c)
        }
        return l.length ? l : [1]
    }
    function textoEscala(x) { return String(Math.round(x * 1e6) / 1e6) }
    function esInterna(m) { return /^(eDP|LVDS|DSI)/.test((m && m.name) || "") }
    readonly property var aqui: lista.find(m => esInterna(m)) || lista.find(m => m.name === Monitores.base) || null     // la de referencia
    // lo guardado (para la interna: lo que se aplicará al volver a entrar)
    FileView { id: fGuardado; path: (Quickshell.env("XDG_CONFIG_HOME") || Quickshell.env("HOME") + "/.config") + "/aunori/pantallas.json"
               watchChanges: true; onFileChanged: reload(); printErrors: false }
    readonly property var guardado: { try { return JSON.parse(fGuardado.text() || "{}").pantallas || [] } catch (e) { return [] } }
    function guardadoDe(n) { return p.guardado.find(x => x.nombre === n) || {} }

    Component.onCompleted: Brillo.releer(true)      // quizá lo movieron con los botones del monitor, o ya obedece
    Connections {
        target: Estado
        function onPantallasConfirmarChanged() {
            if (!Estado.pantallasConfirmar) releeConfirmar.restart()
        }
    }
    Timer { id: releeConfirmar; interval: 800; onTriggered: if (p.aj) p.aj.leer() }

    Grupo {
        Fila { aj: p.aj; clave: "brillo"; titulo: Idioma.t("Brillo"); visible: Brillo.lista.length === 0 && Brillo.tercos.length === 0; disponible: false
               motivo: Idioma.t("esta pantalla no deja cambiar el brillo desde el equipo") }
        // una por pantalla que se deja: la de la laptop y los monitores que contestan por su cable
        Repeater {
            model: Brillo.lista
            Fila {
                id: fb
                required property string modelData
                required property int index
                aj: p.aj; clave: index ? "brillo-" + modelData : "brillo"
                titulo: Brillo.lista.length > 1 ? Idioma.t("Brillo · {pantalla}", { pantalla: Monitores.nombre(modelData) }) : Idioma.t("Brillo")
                Deslizador { width: 260; tipo: "brillo"; minimo: 1; maximo: 100; paso: 1; conRueda: false
                             valor: Brillo.de(fb.modelData)
                             onCambiado: v => { Estado.deslizando(); Brillo.poner(v, fb.modelData) }
                             onSoltado: (v, a) => p.hacer(["pantalla", "brillo", fb.modelData, String(Math.round(v)), "--antes=" + Math.round(a)], fb.clave) }
            }
        }
        Repeater {
            model: Brillo.tercos
            Fila { required property string modelData
                   aj: p.aj; clave: "brillo-" + modelData; titulo: Idioma.t("Brillo · {pantalla}", { pantalla: Monitores.nombre(modelData) }); disponible: false
                   motivo: Idioma.t("contesta, pero no deja cambiarlo: revisa en su menú si DDC/CI está encendido y si el modo de imagen lo bloquea") }
        }
        Fila { aj: p.aj; clave: "luz"; titulo: Idioma.t("Luz nocturna")
               detalle: p.noche.apagar && p.est.luz ? Idioma.t("Se apaga sola a las {hora}", { hora: Tema.horaDe(p.noche.apagar.slice(11, 16)) }) : Idioma.t("Colores más cálidos que cansan menos la vista")
            Interruptor { encendido: !!p.est.luz; onCambiado: x => p.hacer(["pantalla", "luz-nocturna", x ? "sí" : "no"], "luz") } }
        // qué tan cálida, cuándo sola y «apagar en…»
        Fila { aj: p.aj; clave: "luz-intensidad"; titulo: Idioma.t("Intensidad"); detalle: Idioma.t("Más a la derecha, más cálida ({k} K)", { k: p.kelvin(slNoche.visto) })
            Deslizador { id: slNoche; width: 260; tipo: "brillo"; icono: "sol"; minimo: 10; maximo: 100; paso: 1; conRueda: false
                         valor: p.noche.intensidad
                         onCambiado: v => Estado.ordenArrastre(["pantalla", "luz-intensidad", String(Math.round(v))])
                         onSoltado: (v, a) => p.hacer(["pantalla", "luz-intensidad", String(Math.round(v)), "--antes=" + Math.round(a)], "luz-intensidad") } }
        Fila { aj: p.aj; clave: "luz-horario"; titulo: Idioma.t("Encender sola")
               detalle: p.noche.horario === "sol" ? Idioma.t("Al ponerse el sol, y se apaga al salir") : p.noche.horario === "fijo" ? Idioma.t("Cada día de {desde} a {hasta}", { desde: Tema.horaDe(p.noche.desde), hasta: Tema.horaDe(p.noche.hasta) }) : Idioma.t("Solo cuando la enciendas")
            Segmentado { opciones: [Idioma.t("A mano"), Idioma.t("Con el sol"), Idioma.t("Horario")]; actual: Math.max(0, ["manual", "sol", "fijo"].indexOf(p.noche.horario))
                         onElegido: i => p.hacer(["pantalla", "luz-horario", ["manual", "sol", p.noche.desde + "-" + p.noche.hasta][i]], "luz-horario") } }
        Fila { aj: p.aj; clave: "luz-horas"; titulo: Idioma.t("Horas"); visible: p.noche.horario === "fijo"
            DeHoraAHora { desde: p.noche.desde; hasta: p.noche.hasta
                          onElegidas: (d, h) => p.hacer(["pantalla", "luz-horario", d + "-" + h], "luz-horas") } }
        Fila { aj: p.aj; clave: "luz-hasta"; titulo: Idioma.t("Encender un rato"); detalle: Idioma.t("Se apaga sola al terminar")
            Fluye { maximo: Math.min(520, p.width - 60)
                Repeater { model: [["30min", Idioma.t("30 min")], ["1h", Idioma.t("1 hora")], ["2h", Idioma.t("2 horas")], ["mañana", Idioma.t("Hasta mañana")]]
                    Chip { required property var modelData; texto: modelData[1]; icono: "luna"
                           onPulsado: p.hacer(["pantalla", "luz-nocturna", "hasta", modelData[0]], "luz-hasta") } } } }
    }
    Grupo {
        Fila { aj: p.aj; clave: "modo"; titulo: Idioma.t("Varias pantallas"); disponible: p.lista.length > 1
               motivo: Idioma.t("conecta una segunda pantalla para elegir cómo se usa")
               detalle: Idioma.t("Si algo sale mal, vuelve solo en 15 s")
            Segmentado { opciones: Monitores.modos.map(x => x.t)
                         actual: Math.max(0, p.modos.indexOf(p.est.modo_pantallas || "interna"))
                         onElegido: i => p.hacer(["pantalla", "modo", p.modos[i]], "modo") } }
        // dónde empieza la sesión y a dónde van las ventanas de una que se desconecta
        Fila { aj: p.aj; clave: "principal"; titulo: Idioma.t("Pantalla principal"); visible: p.encendidas.length > 1
               detalle: Idioma.t("Ahí empieza tu sesión. Si desconectas otra, sus ventanas pasan a esta y regresan cuando vuelva")
            Segmentado { opciones: p.encendidas.map(x => Monitores.nombre(x.name))
                         actual: p.encendidas.findIndex(x => Estado.pantalla(x.name).principal === true)
                         onElegido: i => p.hacer(["pantalla", "principal", p.encendidas[i].name], "principal") } }
    }

    // ── Cada pantalla ──
    Repeater {
        model: p.lista
        Grupo {
            id: g
            required property var modelData
            readonly property var m: modelData
            readonly property bool interna: p.esInterna(m)
            readonly property bool apagada: !!m.disabled
            readonly property var sv: p.guardadoDe(m.name || "")
            readonly property string _nombrePan: Monitores.nombre(m.name) === m.name && m.model ? m.model : Monitores.nombre(m.name)     // apagada, solo la conoce Hyprland
            titulo: apagada ? Idioma.t("{nombre} · Apagada", { nombre: _nombrePan }) : _nombrePan
            // modos: «1920x1080@60.00Hz» → resoluciones y sus frecuencias
            readonly property var todos: (m.availableModes || []).map(x => { const r = /^(\d+)x(\d+)@([\d.]+)Hz$/.exec(x); return r ? { w: +r[1], h: +r[2], hz: +r[3] } : null }).filter(x => x)
            readonly property var resoluciones: {
                const vistas = {}, l = []
                g.todos.forEach(x => { const k = x.w + "x" + x.h; if (!vistas[k]) { vistas[k] = true; l.push(x) } })
                return l.sort((a, b) => b.w * b.h - a.w * a.h).slice(0, 8)
            }
            // lo que está puesto (o, en la interna, lo guardado para la próxima entrada)
            readonly property string modoGuardado: String(sv.modo || "")
            readonly property var elegido: {
                const r = /^(\d+)x(\d+)@([\d.]+)$/.exec(g.interna ? g.modoGuardado : "")
                return r ? { w: +r[1], h: +r[2], hz: +r[3] } : { w: m.width || 0, h: m.height || 0, hz: m.refreshRate || 60 }
            }
            property var resVista: null           // la resolución tocada, para ver sus frecuencias
            onMChanged: resVista = null
            Connections {
                target: p.aj
                ignoreUnknownSignals: true
                function onHecha(clave, ok) {
                    if (!ok && (clave === "pan-" + g.m.name + "-modo" || clave === "pan-" + g.m.name + "-hz")) g.resVista = null
                }
            }
            readonly property var res: resVista || { w: elegido.w, h: elegido.h }
            readonly property var frecuencias: g.todos.filter(x => x.w === g.res.w && x.h === g.res.h).map(x => x.hz)
                .filter((x, i, a) => a.findIndex(y => Math.abs(y - x) < 0.05) === i).sort((a, b) => b - a)
            function modo(w, h, hz) { return w + "x" + h + "@" + Number(hz || 60).toFixed(2) }
            function pedir(que, valor, clave) { p.hacer(["pantalla", "ajustar", m.name, que, valor], clave || ("pan-" + m.name + "-" + que)) }
            // la interna: lo guardado que aún no está puesto
            readonly property bool cambiaModo: g.interna && g.modoGuardado !== ""
                && (g.elegido.w !== (g.m.width || 0) || g.elegido.h !== (g.m.height || 0) || Math.abs(g.elegido.hz - (g.m.refreshRate || 60)) > 0.5)
            readonly property string pendiente: g.cambiaModo ? Idioma.t("{w} × {h} a {hz} Hz", { w: g.elegido.w, h: g.elegido.h, hz: Math.round(g.elegido.hz) }) : ""
            property bool seguro: false          // «Cerrar sesión y aplicar» pide un segundo toque
            Timer { id: olvidaSeguro; interval: 6000; onTriggered: g.seguro = false }
            function descartar() {
                if (g.cambiaModo) g.pedir("modo", g.modo(g.m.width || 0, g.m.height || 0, g.m.refreshRate || 60))
                g.resVista = null
            }

            Fila { aj: p.aj; clave: "pan-" + g.m.name
                   titulo: Idioma.t("Ahora"); Texto { text: g.m.name || ""; estilo: "meta"; color: Tema.textoTenue }
                   detalle: g.apagada
                       ? Idioma.t("Apagada en el modo actual («{modo}»)", { modo: (Monitores.modos.find(x => x.m === p.est.modo_pantallas) || Monitores.modos[0]).t })
                       : Idioma.t("{w} × {h} · {hz} Hz · escala {escala} %", { w: g.m.width || 0, h: g.m.height || 0, hz: Math.round(g.m.refreshRate || 60), escala: Math.round((g.m.scale || 1) * 100) }) }
            Fila { aj: p.aj; clave: "pan-" + g.m.name + "-modo"; titulo: Idioma.t("Resolución"); visible: !g.apagada && g.resoluciones.length > 0
                   detalle: g.interna ? Idioma.t("En esta pantalla se aplica al volver a entrar") : Idioma.t("Si no se ve bien, vuelve sola en 15 s")
                Flow {
                    width: Math.min(520, p.width - 60); spacing: 6
                    Repeater {
                        model: g.resoluciones
                        Chip { required property var modelData
                               texto: modelData.w + " × " + modelData.h
                               elegido: modelData.w === g.res.w && modelData.h === g.res.h
                               onPulsado: {
                                   g.resVista = { w: modelData.w, h: modelData.h }
                                   const hz = g.todos.filter(x => x.w === modelData.w && x.h === modelData.h).map(x => x.hz).sort((a, b) => b - a)[0] || g.m.refreshRate || 60
                                   g.pedir("modo", g.modo(modelData.w, modelData.h, hz))
                               } }
                    }
                }
            }
            Fila { aj: p.aj; clave: "pan-" + g.m.name + "-hz"; titulo: Idioma.t("Frecuencia"); visible: !g.apagada
                   disponible: g.frecuencias.length > 1; motivo: Idioma.t("esta resolución solo tiene una frecuencia")
                   detalle: Idioma.t("Más hercios: movimiento más suave")
                Flow {
                    width: Math.min(520, p.width - 60); spacing: 6
                    Repeater {
                        model: g.frecuencias
                        Chip { required property var modelData
                               texto: (Math.abs(modelData - Math.round(modelData)) < 0.05 ? Math.round(modelData) : Idioma.num(modelData, 2)) + " Hz"
                               elegido: g.res.w === g.elegido.w && g.res.h === g.elegido.h && Math.abs(modelData - g.elegido.hz) < 0.5
                               onPulsado: g.pedir("modo", g.modo(g.res.w, g.res.h, modelData), "pan-" + g.m.name + "-hz") }
                    }
                }
            }
            Fila { aj: p.aj; clave: "pan-" + g.m.name + "-escala"; titulo: Idioma.t("Escala"); visible: !g.apagada
                   detalle: Idioma.t("Tamaño de textos y ventanas. Si no se ve bien, vuelve sola en 15 s")
                Segmentado {
                    readonly property var lista: p.escalasDe(g.m)
                    opciones: lista.map(x => Idioma.pct(Math.round(x * 100)))
                    actual: lista.findIndex(x => Math.abs(x - (g.m.scale || 1)) < 0.01)
                    onElegido: i => g.pedir("escala", p.textoEscala(lista[i]))
                }
            }
            Fila { aj: p.aj; clave: "pan-" + g.m.name + "-giro"; titulo: Idioma.t("Orientación"); visible: !g.apagada && g.m.mirrorOf === "none"
                   detalle: Idioma.t("Para un monitor girado sobre su base. Si no se ve bien, vuelve sola en 15 s")
                Fluye { maximo: Math.min(520, p.width - 60); spacing: 6
                    Repeater {
                        model: [["0", Idioma.t("Horizontal")], ["90", Idioma.t("Vertical")], ["270", Idioma.t("Vertical al revés")], ["180", Idioma.t("Horizontal al revés")]]
                        Chip { required property var modelData
                               texto: modelData[1]; elegido: String((g.m.transform || 0) % 4 * 90) === modelData[0]
                               onPulsado: if (!elegido) g.pedir("giro", modelData[0]) }
                    }
                }
            }
            // ── lo pendiente de la interna: en NVIDIA no se cambia su modo en caliente, así que
            //    se aplica al volver a entrar; este botón cierra la sesión (con cuidado, como el menú de apagado) ──
            Fila { aj: p.aj; clave: "pan-" + g.m.name + "-pendiente"; visible: g.pendiente !== ""
                   titulo: Idioma.t("Por aplicar: {modo}", { modo: g.pendiente })
                   detalle: g.seguro ? Idioma.t("Se cierran tus apps con cuidado; si alguna pide guardar, la sesión no se cierra")
                                     : Idioma.t("Esta pantalla cambia al volver a entrar")
                Row { spacing: 8
                    Boton { mini: true; tipo: "secundario"; texto: Idioma.t("Descartar"); onPulsado: { g.seguro = false; g.descartar() } }
                    Boton { mini: true; tipo: g.seguro ? "peligro" : "principal"; texto: g.seguro ? Idioma.t("Sí, cerrar sesión") : Idioma.t("Cerrar sesión y aplicar")
                            onPulsado: if (g.seguro) { g.seguro = false; p.hacer(["sesion", "salir", "--confirmado"], "pan-" + g.m.name + "-pendiente") }
                                       else { g.seguro = true; olvidaSeguro.restart() } }
                }
            }
            // ── de qué lado de la de aquí está (oculto si duplicado o una sola) ──
            Fila { aj: p.aj; clave: "pan-" + g.m.name + "-lado"; titulo: Idioma.t("Dónde está")
                   visible: !!p.aqui && g.m.name !== p.aqui.name && !g.apagada && !p.aqui.disabled && g.m.mirrorOf === "none" && p.aqui.mirrorOf === "none"
                   detalle: Idioma.t("Toca su lugar respecto a «{nombre}»: el puntero pasa por ese borde", { nombre: Monitores.nombre(p.aqui ? p.aqui.name : "") })
                Item {
                    id: mapa
                    width: 260; height: 150
                    readonly property string lado: {
                        const i = p.aqui; if (!i) return ""
                        const iw = ((i.transform || 0) % 2 ? (i.height || 0) : (i.width || 0)) / (i.scale || 1)
                        const gw = ((g.m.transform || 0) % 2 ? (g.m.height || 0) : (g.m.width || 0)) / (g.m.scale || 1)
                        if ((g.m.x || 0) >= (i.x || 0) + iw - 1) return "derecha"
                        if ((g.m.x || 0) + gw <= (i.x || 0) + 1) return "izquierda"
                        return (g.m.y || 0) > (i.y || 0) ? "abajo" : "arriba"
                    }
                    // la de aquí, al centro
                    Rectangle {
                        id: laptop
                        width: 74; height: 46; radius: 8; anchors.centerIn: parent
                        gradient: Gradient { GradientStop { position: 0; color: Tema.alfa(Tema.acento, 0.55) } GradientStop { position: 1; color: Tema.alfa(Tema.acento2, 0.45) } }
                        border.width: 1; border.color: Tema.alfa(Tema.tinte, 0.4)
                        Texto { anchors.centerIn: parent; width: parent.width - 8; horizontalAlignment: Text.AlignHCenter; elide: Text.ElideRight
                                text: Monitores.nombre(p.aqui ? p.aqui.name : ""); estilo: "meta"; font.weight: 700; color: Tema.sobreAcento }
                    }
                    Repeater {
                        model: [{ l: "izquierda", x: 0, y: 52 }, { l: "derecha", x: 186, y: 52 }, { l: "arriba", x: 93, y: 0 }, { l: "abajo", x: 93, y: 104 }]
                        Rectangle {
                            id: cuadroLado
                            required property var modelData
                            readonly property bool aqui: mapa.lado === modelData.l
                            x: modelData.x; y: modelData.y; width: 74; height: 46; radius: 8
                            activeFocusOnTab: true
                            Keys.onSpacePressed: if (!aqui) g.pedir("lado", modelData.l)
                            Keys.onReturnPressed: if (!aqui) g.pedir("lado", modelData.l)
                            Keys.onEnterPressed: if (!aqui) g.pedir("lado", modelData.l)
                            color: aqui ? Tema.alfa(Tema.acento2, 0.35) : Tema.alfa(Tema.tinte, z.containsMouse ? 0.14 : 0.05)
                            border.width: 1; border.color: aqui ? Tema.acento2 : Tema.alfa(Tema.tinte, 0.25)
                            Behavior on color { MovColor { clave: "hover" } }
                            AnilloFoco { radio: 8; mostrar: cuadroLado.activeFocus }
                            Texto { anchors.centerIn: parent; text: cuadroLado.aqui ? Idioma.t("Aquí") : ""; estilo: "meta"; font.weight: 700; color: Tema.textoFuerte }
                            MouseArea { id: z; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                        onClicked: if (!cuadroLado.aqui) g.pedir("lado", cuadroLado.modelData.l) }
                        }
                    }
                }
            }
        }
    }
}
