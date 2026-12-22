// SPDX-License-Identifier: GPL-3.0-or-later
// El reparto de la barra (05 §2.5): qué se quita, y en qué orden, cuando no cabe todo, y cuánto mide cada
// pieza en cada nivel. Son cuentas con la letra y los datos, no medidas de lo dibujado: así la barra
// reparte sin que su propio resultado la haga volver a repartir, y sin esperar a que terminen las
// animaciones de ancho. Las piezas toman de aquí su ancho: lo calculado y lo que se ve no pueden diferir.
pragma Singleton
import QtQuick
import Quickshell
import qs.comun

Singleton {
    id: m
    readonly property real aire: 12           // lo menos que queda entre un lado y la isla
    readonly property real entre: 6           // entre un grupo y otro
    readonly property real casa: 34           // la cápsula de Inicio
    readonly property real punto: 20          // un grupo en su mínima expresión
    readonly property real nombreMaximo: 150  // el del entorno: uno más largo termina en «…»

    // Cada nivel quita una cosa más que el anterior. «costo» es lo que se pierde: la barra elige la
    // combinación de isla, izquierda y derecha que cabe perdiendo lo menos.
    //   apps: qué grupos llevan los íconos de sus ventanas (todos · activo · escritorio: solo el de la vista · ninguno)
    //   letras: de cada sigla · nombre: el del entorno · punto: los grupos inactivos, sin sigla
    //   nuevo: el «+» de escritorio nuevo · resto: lo que aun así no quepa va tras un «+N»
    readonly property var izquierda: [
        { costo: 0, apps: "todos", letras: 9, nombre: true, punto: false, nuevo: true, resto: false },
        { costo: 1, apps: "activo", letras: 9, nombre: true, punto: false, nuevo: true, resto: false },
        { costo: 2, apps: "escritorio", letras: 9, nombre: true, punto: false, nuevo: true, resto: false },
        { costo: 3, apps: "escritorio", letras: 2, nombre: true, punto: false, nuevo: true, resto: false },
        { costo: 4, apps: "escritorio", letras: 2, nombre: false, punto: false, nuevo: true, resto: false },
        { costo: 7, apps: "ninguno", letras: 2, nombre: false, punto: true, nuevo: false, resto: false },
        { costo: 10, apps: "ninguno", letras: 2, nombre: false, punto: true, nuevo: false, resto: true }]
    //   rendimiento: 2 completo · 1 solo la CPU · 0 en el menú «Más» · red y volumen: sus porcentajes
    //   bandeja: cuántas apps a la vista · botones: portapapeles y atajos · apagado: su botón
    readonly property var derecha: [
        { costo: 0, rendimiento: 2, red: true, volumen: true, bandeja: 99, botones: true, apagado: true },
        { costo: 1, rendimiento: 1, red: true, volumen: true, bandeja: 99, botones: true, apagado: true },
        { costo: 2, rendimiento: 1, red: false, volumen: true, bandeja: 3, botones: true, apagado: true },
        { costo: 3, rendimiento: 1, red: false, volumen: true, bandeja: 0, botones: true, apagado: true },
        { costo: 5, rendimiento: 0, red: false, volumen: false, bandeja: 0, botones: true, apagado: true },
        { costo: 8, rendimiento: 0, red: false, volumen: false, bandeja: 0, botones: false, apagado: true },
        { costo: 10, rendimiento: 0, red: false, volumen: false, bandeja: 0, botones: false, apagado: false }]
    //   medios: lo que suena, con su titulo y sus controles (y barritas) · clima
    readonly property var isla: [
        { costo: 0, medios: true, titulo: true, controles: true, clima: true },
        { costo: 1, medios: true, titulo: false, controles: true, clima: true },
        { costo: 4, medios: true, titulo: false, controles: false, clima: true },
        { costo: 7, medios: true, titulo: false, controles: false, clima: false },
        { costo: 9, medios: false, titulo: false, controles: false, clima: false }]

    // el primer nivel que cabe en «lugar», o el último
    function nivel(anchos, lugar) { const i = anchos.findIndex(w => w <= lugar); return i < 0 ? anchos.length - 1 : i }

    // ── La letra ──
    readonly property var _l: Tema.letra || ({})
    function _px(estilo) { return ((_l[estilo] || {}).px || 14) * 0.75 * Tema.escalaTexto }
    FontMetrics { id: fuerte; font.family: m._l.familia || "Nunito"; font.pointSize: m._px("control"); font.weight: 700; font.features: ({ "tnum": 1 }) }
    FontMetrics { id: normal; font.family: m._l.familia || "Nunito"; font.pointSize: m._px("control"); font.weight: 400 }
    FontMetrics { id: chica; font.family: m._l.familia || "Nunito"; font.pointSize: m._px("meta"); font.weight: 600; font.features: ({ "tnum": 1 }) }
    // leer la letra hace que la cuenta se rehaga cuando cambia (la escala de texto de Accesibilidad)
    function fuertes(s) { void fuerte.font; return Math.ceil(fuerte.advanceWidth(String(s))) }
    function normales(s) { void normal.font; return Math.ceil(normal.advanceWidth(String(s))) }
    function chicas(s) { void chica.font; return Math.ceil(chica.advanceWidth(String(s))) }

    // ── Un grupo ── g: { posicion, sigla, escritorios, apps }, como lo escribe Hyprland
    function lista(x) { return Array.isArray(x) ? x : (x && x.length ? Array.from(x) : []) }   // vacío llega como {}
    function iconos(n) { return n > 0 ? 16 * n - 3 * (n - 1) : 0 }
    function appsDe(g, i) { return lista(lista(g.apps)[i]) }
    function appsDeTodo(g) {
        const v = []
        lista(g.apps).forEach(l => lista(l).forEach(c => { if (v.indexOf(c) < 0 && v.length < 3) v.push(c) }))
        return v
    }
    function esActivo(lugar, g) { return !!lugar && lugar.tipo !== "inicio" && lugar.posicion === g.posicion }
    function sigla(g, d) { return (g.posicion === 0 ? "Li" : String(g.sigla || "").toUpperCase()).slice(0, d.letras) }
    function conApps(d, aLaVista) { return d.apps === "todos" || d.apps === "activo" || (d.apps === "escritorio" && aLaVista) }
    function conNuevo(g, d) { return d.nuevo && lista(g.escritorios).filter(n => n > 0).length < 9 }
    function base(g, d, activo) {             // la sigla con su aire; inactivo, también las apps que tiene abiertas
        if (d.punto && !activo) return punto
        const n = !activo && d.apps === "todos" ? appsDeTodo(g).length : 0
        return fuertes(sigla(g, d)) + (n ? 5 + iconos(n) : 0) + 22
    }
    function casilla(g, i, actual, d) {       // un escritorio del grupo activo
        const n = lista(g.escritorios)[i], k = conApps(d, n === actual) ? appsDe(g, i).length : 0
        return Math.max(24, (n === 0 ? 15 : fuertes(n)) + (k ? 4 + iconos(k) : 0) + 14)
    }
    function grupo(g, actual, d, activo) {
        const b = base(g, d, activo)
        if (!activo) return b
        let w = 0
        lista(g.escritorios).forEach((n, i) => { w += casilla(g, i, actual, d) + 2 })
        return b - 6 + w + (conNuevo(g, d) ? 22 : -2) + 8
    }
    function entorno(nombre, d) { return 20 + 16 + 6 + (d.nombre ? Math.min(nombreMaximo, normales(nombre)) + 6 : 0) + chicas("▾") }
    function tras(n) { return fuertes("+" + n) + 18 }

    // Todo el lado izquierdo en un nivel
    function ladoIzquierdo(mapa, nombre, d) {
        const l = mapa.lugar || {}
        let w = entorno(nombre, d) + entre + casa
        lista(mapa.grupos).forEach(g => { const a = esActivo(l, g); w += entre + grupo(g, a ? l.escritorio : 0, d, a) })
        return w
    }
    // Qué se ve en ese nivel. En el último, lo que cabe: el grupo activo siempre (con los escritorios
    // alrededor del que está a la vista), luego los demás en su orden, y el resto tras el «+N»
    function recorte(mapa, nombre, d, lugar) {
        const gs = lista(mapa.grupos), l = mapa.lugar || {}
        const r = { ocultos: [], desde: 0, hasta: 99 }
        if (!d.resto) return r
        const chip = entre + tras(gs.length), ia = gs.findIndex(g => esActivo(l, g))
        let libre = lugar - entorno(nombre, d) - entre - casa
        if (ia >= 0) {
            const g = gs[ia], n = lista(g.escritorios).length, fijo = entre + base(g, d, true) - 6 - 2 + 8
            const c = Math.max(24, fuertes(8) + 14) + 2
            const caben = Math.max(1, Math.min(n, Math.floor((libre - fijo - (gs.length > 1 ? chip : 0)) / c)))
            if (caben < n) {
                const i = Math.max(0, lista(g.escritorios).indexOf(l.escritorio))
                r.desde = Math.max(0, Math.min(n - caben, i - Math.floor(caben / 2))); r.hasta = r.desde + caben
            }
            libre -= fijo + caben * c
        }
        let quedan = Math.floor((libre - chip) / (entre + punto))
        gs.forEach((g, i) => { if (i !== ia && quedan-- <= 0) r.ocultos.push(i) })
        return r
    }
}
