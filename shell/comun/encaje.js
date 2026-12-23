// SPDX-License-Identifier: GPL-3.0-or-later
// El sitio de cada tarjeta para que no queden huecos (09 §2.4): en orden, cada una va en lo más alto donde quepa y, si
// empata, a la izquierda. Con anchos distintos también: mira dónde empieza y dónde termina lo que ya está puesto.
.pragma library

// cajas: [{ w, h }] → { sitios: [{ x, y }], alto }
function encajar(cajas, ancho, hueco) {
    const puestas = [], sitios = []
    let alto = 0
    cajas.forEach(c => {
        const w = Math.min(c.w, ancho), columnas = [0]
        puestas.forEach(p => { if (columnas.indexOf(p.x + p.w + hueco) < 0) columnas.push(p.x + p.w + hueco) })
        let mejor = null
        columnas.forEach(x => {
            if (x + w > ancho + 0.5) return
            let y = 0
            puestas.forEach(p => { if (p.x < x + w + hueco - 0.5 && p.x + p.w + hueco > x + 0.5) y = Math.max(y, p.y + p.h + hueco) })
            if (!mejor || y < mejor.y - 0.5 || (Math.abs(y - mejor.y) <= 0.5 && x < mejor.x)) mejor = { x: x, y: y }
        })
        puestas.push({ x: mejor.x, y: mejor.y, w: w, h: c.h })
        sitios.push(mejor)
        alto = Math.max(alto, mejor.y + c.h)
    })
    return { sitios: sitios, alto: alto }
}

// Los anchos de los tres tamaños sobre una misma rejilla: en lo que ocupan 3 medianas caben justo 4 chicas o 2 grandes.
// disponible: lo que hay; columna: lo que mide una mediana (crece con el texto); tamanos: ["m", "g", …]. Caben 3 columnas
// en un portátil; en una pantalla ancha hay más, si las tarjetas las llenan. Con dos (un monitor en vertical), chica es media
// fila y grande, entera: si no, siempre sobraría un pedazo. → { ancho, columnas, p, m, g }
function rejilla(disponible, columna, hueco, tamanos) {
    const partes = { p: 3, m: 4, g: 6 }
    const llenan = Math.ceil(tamanos.reduce((s, t) => s + (partes[t] || 4), 0) / 4)
    const columnas = Math.max(1, Math.min(5, Math.max(3, llenan), Math.floor((disponible + hueco) / (columna + hueco))))
    const ancho = columnas === 1 ? Math.min(disponible, columna * 1.25) : columnas * (columna + hueco) - hueco
    const de = n => Math.min(ancho, Math.floor((ancho + hueco) * n / (columnas * 4)) - hueco)
    return { ancho: ancho, columnas: columnas, p: columnas === 1 ? ancho : de(columnas === 2 ? 4 : 3), m: de(4), g: columnas === 2 ? ancho : de(6) }
}
