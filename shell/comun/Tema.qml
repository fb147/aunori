pragma Singleton
// SPDX-License-Identifier: GPL-3.0-or-later
// Tema de Aunori (03 §3, 04 §2–3). La única pieza del shell que conoce colores y tiempos.
// Colores: ~/.cache/aunori/paletas/<paisaje>-<variante>.json (tema/generar_paletas.py --tablas),
// un paso por cada 0.5° de altura del sol. Tiempos y curvas: tema/tema.json.
// Hay una propiedad por cada token de tema/paletas/fuente.json (lo revisa pruebas/f03-tema).
import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Hyprland
import "claridad.js" as Claridad

Singleton {
    id: raiz

    // ── Qué se muestra: ajustes.json → apariencia (solo el motor lo escribe; la galería lo pisa) ──
    readonly property var ajustes: _json(archivoAjustes) || ({})
    readonly property var _ap: ajustes.apariencia || ({})
    property string paisaje: _ap.paisaje || "tierra"
    readonly property bool modoSereno: true
    property int variante: _ap.variante || 0
    property string estiloFondo: _ap.estilo_fondo || "seda"
    property string fondoImagen: _ap.fondo_imagen || ""
    property bool imagenPaleta: _ap.imagen_paleta !== false
    property bool atmosferaEntorno: _ap.atmosfera_entorno !== false
    readonly property string ritmo: _ap.ritmo || "manual"
    readonly property string tramoDia: {
        const h = Math.floor(minuto / 60)
        if (h >= 6 && h < 11) return Idioma.t("Mañana fría")
        if (h >= 11 && h < 15) return Idioma.t("Día verde")
        if (h >= 15 && h < 18) return Idioma.t("Tarde calurosa")
        if (h >= 18 && h < 21) return Idioma.t("Atardecer rosa")
        return Idioma.t("Noche oscura")
    }
    readonly property bool usaPaletaImagen: estiloFondo === "imagen" && imagenPaleta && fondoImagen !== ""
    property bool sigueHora: _ap.sigue_hora !== false
    property int minutoFijo: -1          // minutos desde las 0:00; −1 = la hora real
    // Modo lite (03 §6.6): lo mínimo para la gráfica, para cualquier equipo modesto. Todo tiempo vale 0 y el
    // fondo está quieto; lo que se abre llega en pocos cuadros contados (Pasos.qml) y el vidrio ya viene hecho.
    // Lo pide Ajustes o el árbitro (batería al 20 % o menos, perfil Ahorro de batería: 08 §3.3)
    readonly property bool modoLite: _ap.lite === true || Energia.datos.modo_lite === true
    // Modo simple (03 §6.7): menos cosas a la vista. No quita ninguna: esperan en «Más», al acercarse o en «Ver todo»
    readonly property bool simple: _ap.simple === true
    // Con el juego a la vista en la pantalla que se usa, lo que sale encima del juego (avisos, el
    // indicador, los paneles) va al estilo del Modo lite: al instante y sin efectos (08 §3.2). Lo pone
    // shell.qml: el tema no sabe nada del escritorio, así también lo usa la pantalla de bloqueo
    property bool juegoEncima: false
    readonly property bool sinMovimiento: modoLite || juegoEncima
    // esos pocos cuadros, no: con la batería al 20 % o menos, encima de un juego o con movimiento reducido
    readonly property bool conPasos: modoLite && !juegoEncima && !Energia.datos.efectos_bajos && _ap.movimiento_reducido !== true
    readonly property bool vidrioLite: modoLite && !contraste   // con alto contraste, el de capas: casi opaco
    // fuerte · equilibrado · suave · ninguno; con batería al 20 % o menos, ninguno (08 §3.3)
    property string nivel: sinMovimiento || Energia.datos.efectos_bajos ? "ninguno"
                          : simple && _ap.efectos !== "ninguno" ? "suave" : (_ap.efectos || "fuerte")
    property bool reducido: _ap.movimiento_reducido === true || sinMovimiento
    property bool profundidad: _ap.profundidad !== false && !reducido   // 03 §6.5
    // Ajustes › Accesibilidad y Fecha (05 §16)
    readonly property var _acc: ajustes.accesibilidad || ({})
    readonly property real escalaTexto: (_acc.texto || 100) / 100
    readonly property bool contraste: _acc.contraste === true
    readonly property bool reloj24: (ajustes.fecha || {})["24h"] !== false
    function hora(d) { return Qt.formatTime(d, reloj24 ? "HH:mm" : "h:mm ap") }
    // las horas que se guardan como texto («14:05»: eventos, clases, horarios), como la persona lee el reloj
    function horaDe(t) { const m = reloj24 ? null : /^(\d{1,2}):(\d\d)/.exec(t || ""); return m ? hora(new Date(2000, 0, 1, +m[1], +m[2])) : t || "" }
    function horas(desde, hasta) { return horaDe(desde) + (hasta ? " – " + horaDe(hasta) : "") }

    // ── El sol (sin ubicación: sale a las 7:00 y se pone a las 19:00; 03 §3.2.2) ──
    property int _minuto: 0
    function _ahora() { const d = new Date(); _minuto = d.getHours() * 60 + d.getMinutes() }
    readonly property int minuto: minutoFijo >= 0 ? minutoFijo : _minuto
    // Con aunori-sesion en marcha, el sol real (con la ubicación) y el clima salen de sesion.json
    FileView {
        id: archivoSesion
        path: (Quickshell.env("XDG_RUNTIME_DIR") || "/tmp") + "/aunori/sesion.json"
        watchChanges: true; onFileChanged: reload(); printErrors: false
    }
    readonly property var sesion: _json(archivoSesion) || ({})
    readonly property string climaFondo: _ap.clima_fondo || "auto"
    readonly property string clima: climaFondo === "ninguno" ? "ninguno" : (climaFondo !== "auto" ? climaFondo : (sesion.clima || ""))   // ninguno · "" · despejado · nublado · lluvia · tormenta
    readonly property string temporada: sesion.temporada || ""
    readonly property real sol: !sigueHora ? 60 : (minutoFijo < 0 && typeof sesion.sol === "number" ? sesion.sol
                                : 60 * Math.sin(2 * Math.PI * (minuto / 60 - 7) / 24))
    Timer {   // cada 15 min, alineado al reloj (04: entre pasos nada se mueve)
        running: raiz.minutoFijo < 0
        repeat: true
        triggeredOnStart: true
        interval: 60000
        onTriggered: { const m = new Date().getMinutes(); if (m % 15 === 0 || raiz._minuto === 0) raiz._ahora() }
    }
    Component.onCompleted: _ahora()

    function _suave(x) { x = Math.max(0, Math.min(1, x)); return x * x * (3 - 2 * x) }
    readonly property real crepusculo: _suave(1 - Math.abs(sol) / 6)
    readonly property real noche: _suave((6 - sol) / 12)
    readonly property bool manana: minuto < 12 * 60

    // ── Archivos ──
    readonly property string _cache: (Quickshell.env("XDG_CACHE_HOME") || Quickshell.env("HOME") + "/.cache") + "/aunori/paletas"
    FileView {
        id: archivoAjustes
        path: (Quickshell.env("XDG_CONFIG_HOME") || Quickshell.env("HOME") + "/.config") + "/aunori/ajustes.json"
        watchChanges: true
        onFileChanged: reload()
        blockLoading: true
        printErrors: false
    }
    FileView {
        id: archivoTema
        path: Quickshell.shellDir + "/../tema/tema.json"
        watchChanges: true
        onFileChanged: reload()
        blockLoading: true
    }
    FileView {
        id: archivoIndice
        path: raiz._cache + "/indice.json"
        watchChanges: true
        onFileChanged: reload()
        blockLoading: true
    }
    FileView {
        id: archivoPaleta
        path: raiz._cache + "/" + (raiz.usaPaletaImagen ? "imagen-0" : (raiz.paisaje + "-" + raiz.variante)) + ".json"
        watchChanges: true
        onFileChanged: reload()
        blockLoading: true
        printErrors: false
    }
    function _json(f) { try { return JSON.parse(f.text()) } catch (e) { return null } }
    readonly property var datos: _json(archivoTema) || ({})
    readonly property var svgs: ({})   // texto de los SVG de un color ya leídos (Icono), uno por nombre
    readonly property var indice: _json(archivoIndice) || ({ orden: [], paisajes: {}, elementos: {} })
    readonly property var _tabla: _json(archivoPaleta)
    readonly property bool listo: _tabla !== null && datos.tiempos_ms !== undefined
    // Si alguien vació ~/.cache, Estado rehace las paletas y los íconos y aquí se vuelven a leer
    property int vez: 0
    function recargar() { vez++; archivoIndice.reload(); archivoPaleta.reload() }

    readonly property int _paso: {
        const s = indice.sol || { min: -7, max: 7, paso: 0.5 }
        const a = Math.max(s.min, Math.min(s.max, sol))
        return Math.round((a - s.min) / s.paso)
    }
    readonly property var colores: _tabla ? _tabla.pasos[Math.min(_paso, _tabla.pasos.length - 1)] : ({})
    function _c(t) { return colores[t] || "transparent" }

    // ── Tokens (03 §3.1) ──
    property color fondo: _c("fondo")
    property color ventana: _c("ventana")
    property color boton: _c("boton")
    property color botonHover: _c("boton_hover")
    property color encabezado: _c("encabezado")
    property color bordeSutil: _c("borde_sutil")
    property color vidrio: _c("vidrio")
    property color vidrioElevado: _c("vidrio_elevado")
    property color velo: _c("velo")
    property color sombra: _c("sombra")
    property color tinte: _c("tinte")
    property color textoVivo: _c("texto_vivo")
    property color textoFuerte: _c("texto_fuerte")
    property color texto: _c("texto")
    property color textoSecundario: _c("texto_secundario")
    property color textoTenue: _c("texto_tenue")
    property color acento: _c("acento")
    property color acentoHover: _c("acento_hover")
    property color acentoPulsado: _c("acento_pulsado")
    property color acento2: _c("acento2")
    property color sobreAcento: _c("sobre_acento")
    property color enlace: _c("enlace")
    property color visitado: _c("visitado")
    property color exito: _c("exito")
    property color aviso: _c("aviso")
    property color error: _c("error")
    property color brilloFin: _c("brillo_fin")
    property color osdInicio: _c("osd_inicio")
    property color osdFin: _c("osd_fin")
    property color especular: _c("especular")
    property color bordeVidrio: _c("borde_vidrio")
    property color isla: _c("isla")
    property color chipTablero: _c("chip_tablero")

    Behavior on fondo { ColorAnimation { duration: raiz.tiempo("tema"); easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.curva("calma") } }
    Behavior on ventana { ColorAnimation { duration: raiz.tiempo("tema"); easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.curva("calma") } }
    Behavior on boton { ColorAnimation { duration: raiz.tiempo("tema"); easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.curva("calma") } }
    Behavior on botonHover { ColorAnimation { duration: raiz.tiempo("tema"); easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.curva("calma") } }
    Behavior on encabezado { ColorAnimation { duration: raiz.tiempo("tema"); easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.curva("calma") } }
    Behavior on bordeSutil { ColorAnimation { duration: raiz.tiempo("tema"); easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.curva("calma") } }
    Behavior on vidrio { ColorAnimation { duration: raiz.tiempo("tema"); easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.curva("calma") } }
    Behavior on vidrioElevado { ColorAnimation { duration: raiz.tiempo("tema"); easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.curva("calma") } }
    Behavior on velo { ColorAnimation { duration: raiz.tiempo("tema"); easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.curva("calma") } }
    Behavior on sombra { ColorAnimation { duration: raiz.tiempo("tema"); easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.curva("calma") } }
    Behavior on tinte { ColorAnimation { duration: raiz.tiempo("tema"); easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.curva("calma") } }
    Behavior on textoVivo { ColorAnimation { duration: raiz.tiempo("tema"); easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.curva("calma") } }
    Behavior on textoFuerte { ColorAnimation { duration: raiz.tiempo("tema"); easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.curva("calma") } }
    Behavior on texto { ColorAnimation { duration: raiz.tiempo("tema"); easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.curva("calma") } }
    Behavior on textoSecundario { ColorAnimation { duration: raiz.tiempo("tema"); easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.curva("calma") } }
    Behavior on textoTenue { ColorAnimation { duration: raiz.tiempo("tema"); easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.curva("calma") } }
    Behavior on acento { ColorAnimation { duration: raiz.tiempo("tema"); easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.curva("calma") } }
    Behavior on acentoHover { ColorAnimation { duration: raiz.tiempo("tema"); easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.curva("calma") } }
    Behavior on acentoPulsado { ColorAnimation { duration: raiz.tiempo("tema"); easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.curva("calma") } }
    Behavior on acento2 { ColorAnimation { duration: raiz.tiempo("tema"); easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.curva("calma") } }
    Behavior on sobreAcento { ColorAnimation { duration: raiz.tiempo("tema"); easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.curva("calma") } }
    Behavior on enlace { ColorAnimation { duration: raiz.tiempo("tema"); easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.curva("calma") } }
    Behavior on visitado { ColorAnimation { duration: raiz.tiempo("tema"); easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.curva("calma") } }
    Behavior on exito { ColorAnimation { duration: raiz.tiempo("tema"); easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.curva("calma") } }
    Behavior on aviso { ColorAnimation { duration: raiz.tiempo("tema"); easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.curva("calma") } }
    Behavior on error { ColorAnimation { duration: raiz.tiempo("tema"); easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.curva("calma") } }
    Behavior on brilloFin { ColorAnimation { duration: raiz.tiempo("tema"); easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.curva("calma") } }
    Behavior on osdInicio { ColorAnimation { duration: raiz.tiempo("tema"); easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.curva("calma") } }
    Behavior on osdFin { ColorAnimation { duration: raiz.tiempo("tema"); easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.curva("calma") } }
    Behavior on especular { ColorAnimation { duration: raiz.tiempo("tema"); easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.curva("calma") } }
    Behavior on bordeVidrio { ColorAnimation { duration: raiz.tiempo("tema"); easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.curva("calma") } }
    Behavior on isla { ColorAnimation { duration: raiz.tiempo("tema"); easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.curva("calma") } }
    Behavior on chipTablero { ColorAnimation { duration: raiz.tiempo("tema"); easing.type: Easing.BezierSpline; easing.bezierCurve: raiz.curva("calma") } }

    // ── Efectos (03 §5.2): con movimiento reducido o batería ≤ 20 % pasa a «ninguno» ──
    readonly property var efectos: (datos.efectos || {})[reducido ? "ninguno" : nivel] || ({ alfaVidrio: 0.96, alfaElevado: 0.97, halo: 0, brillo: 0, bordeVidrio: 0.12, luz: 0 })
    // ── Transparencia (03 §5.2): una para todo. Cada papel tiene la suya de fábrica (tabla de 03) y el
    // control de Ajustes › Apariencia (0–40, el número de las ventanas inactivas) las mueve juntas, en
    // proporción. El nivel de efectos pone el piso: nunca más transparente que su alfa («ninguno», opaco).
    readonly property var papeles: datos.transparencia || ({ activa: 5, inactiva: 32, flotante: 8, lateral: 62, barra: 62 })
    readonly property real transparencia: Math.max(0, Math.min(40, Number(_ap.transparencia ?? papeles.inactiva)))
    readonly property real _proporcion: transparencia / papeles.inactiva
    function transparenciaDe(papel) { return papeles[papel] * _proporcion }
    // el vidrio del Modo lite trae su propio esmerilado: tapa lo mismo que con el nivel elegido en Ajustes
    readonly property var efVidrio: vidrioLite ? (datos.efectos || {})[_ap.efectos || "fuerte"] || efectos : efectos
    readonly property bool esmerilado: vidrioLite || desenfoque
    readonly property real alfaElevado: Math.max(efVidrio.alfaElevado, 1 - transparenciaDe("flotante") / 100)
    // sin esmerilado, la barra, la lateral y los widgets toman algo de cuerpo
    readonly property real alfaVidrio: Math.max(efVidrio.alfaVidrio, 1 - transparenciaDe("lateral") / 100, esmerilado ? 0 : 0.62)
    readonly property real alfaBarra: Math.max(efVidrio.alfaVidrio - 0.08, 1 - transparenciaDe("barra") / 100, esmerilado ? 0 : 0.62)
    // vidrio esmerilado (03 §5.1), el de todo lo que flota: algo más de la mitad de relleno, con Hyprland
    // desenfocando detrás y un velo lechoso encima; el control de transparencia lo mueve (0.75 → 0.65) y
    // el nivel de efectos pone el piso (con «ninguno», opaco)
    // sin desenfoque detrás se vería como vidrio claro: toma el cuerpo del vidrio flotante
    readonly property real alfaTraslucido: esmerilado ? Math.min(0.97, Math.max(efVidrio.alfaElevado, alfaElevado - 0.25)) : alfaElevado

    // con algo claro detrás (una página en blanco), el esmerilado toma el cuerpo justo para que se lea (Detras.qml)
    function cuerpoSobre(claro) { return Claridad.cuerpo(claro, 0.2126 * vidrioElevado.r + 0.7152 * vidrioElevado.g + 0.0722 * vidrioElevado.b) }

    // ¿Hyprland desenfoca detrás? (03 §5.1) Lo dice él al presentarse la interfaz y cada vez que cambia
    // (hypr/lua/00-base.lua, di_desenfoque); si alguien lo apaga, el vidrio toma cuerpo
    property bool desenfoque: true
    readonly property real luz: efectos.luz
    readonly property bool conEfectos: luz > 0

    // ── Tiempos y curvas (04 §2–3): ningún archivo escribe un tiempo a mano ──
    readonly property var _tiemposSereno: ({
        hover: 240, pulsar: 140, lupa: 250, halo_seguir: 210, halo_aparecer: 520, halo_volver: 340,
        estela: 360, paneles: 400, lateral: 400, entorno: 390, interruptor: 360,
        contenido: 240, desvanecer: 280, brillo_ficha: 850, tema: 800
    })
    function tiempo(clave) {
        const t = datos.tiempos_ms || {}
        if (clave === "deslizador_envio") return t[clave] || 30   // no es una animación, es su ritmo: el mismo siempre
        if (sinMovimiento) return 0   // en Modo lite (o encima del juego) nada se anima
        if (reducido && clave !== "fondo") return t.reducido || 150
        if (modoSereno && _tiemposSereno[clave] !== undefined) return _tiemposSereno[clave]
        if (t[clave] !== undefined) return t[clave]
        const d = datos.detalles_ms || {}
        return d[clave] !== undefined ? d[clave] : 0
    }
    // Tamaño de letra de un estilo de la escala (03 §4), para lo que no es un Texto (TextEdit, emoji, reloj)
    function px(estilo) { return ((letra || {})[estilo] || { px: 14.7 }).px }
    function puntos(estilo) { return px(estilo) * 0.75 * escalaTexto }
    // El ancho de una caja pensada para el texto al 100 %: crece con el tamaño del texto de Accesibilidad,
    // para que lo de dentro no se corte («No mole…») ni se salga. Nunca se achica.
    function ancho(px) { return Math.round(px * Math.max(1, escalaTexto)) }
    function espera(clave) { return (datos.esperas_ms || {})[clave] || 0 }
    function curva(nombre) {   // para easing.bezierCurve
        if (nombre === "rebote" && !reducido) {   // un solo sobrepaso medido, nunca oscila (04 §1.5)
            const r = (datos.curvas || {}).rebote || [0.32, 1.45, 0.60, 1.0]
            return [r[0], r[1], r[2], r[3], 1, 1]
        }
        if (modoSereno && !reducido) {   // entra, sale y calma con y ∈ [0, 1]
            if (nombre === "entra") return [0.14, 1.0, 0.28, 1.0, 1, 1]
            if (nombre === "sale") return [0.30, 0.0, 0.70, 1.0, 1, 1]
            return [0.16, 1.0, 0.30, 1.0, 1, 1]
        }
        const c = (datos.curvas || {})[reducido ? "calma" : nombre] || [0.4, 0, 0.2, 1]
        return [c[0], c[1], c[2], c[3], 1, 1]
    }
    readonly property var letra: datos.letra || ({})
    readonly property var radios: modoSereno ? ({ panel: 28, editor: 32, ventana: 24 }) : (datos.radios || ({ panel: 22, editor: 26, ventana: 18 }))

    // ── Ayudas de color ──
    function alfa(c, a) { return Qt.rgba(c.r, c.g, c.b, c.a * a) }
    function mezcla(a, b, t) { return Qt.rgba(a.r + (b.r - a.r) * t, a.g + (b.g - a.g) * t, a.b + (b.b - a.b) * t, a.a + (b.a - a.a) * t) }
    readonly property color blanco: Qt.rgba(1, 1, 1, 1)
    function elemento(nombre) { const c = (indice.elementos || {})[nombre]; return c ? Qt.color(c) : acento }   // un color, no texto: se puede mezclar
}
