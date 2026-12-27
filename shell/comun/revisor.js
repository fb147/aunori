// SPDX-License-Identifier: GPL-3.0-or-later
// Revisor de diseño: recorre las ventanas visibles del shell y reporta los textos que
// se salen de su caja, que se cortan sin «…» o que se enciman con otro texto. Lo usa la prueba F3
// («qs -c aunori ipc call revisor todo») y sirve a mano para revisar una pantalla.
.pragma library

function _esTexto(o) { return o && o.contentWidth !== undefined && o.elide !== undefined && o.wrapMode !== undefined && o.text !== undefined }
function _esCaja(o) {   // lo que delimita: recorta, o es un rectángulo con fondo o redondeado
    if (!o || o.width === undefined) return false
    if (o.clip) return true
    return o.radius !== undefined && (o.radius > 0 || (o.color && o.color.a > 0.05)) && o.width > 8 && o.height > 8
}
function _visible(o) { let p = o; while (p) { if (p.visible === false || p.opacity < 0.05 || p.velado === true) return false; p = p.parent } return !(o.color && o.color.a < 0.05) }
// lo que se alcanza a ver del texto: recortado por cada ancestro que recorta (el scroll); null si nada
function _aLaVista(t, raiz, w, h) {
    let r = { x: 0, y: 0, w: w, h: h, cortado: false }
    let p = t.parent
    while (p && p !== raiz) {
        if (p.clip) {
            const o = t.mapToItem(p, 0, 0)
            const x0 = Math.max(o.x + r.x, 0), y0 = Math.max(o.y + r.y, 0)
            const x1 = Math.min(o.x + r.x + r.w, p.width), y1 = Math.min(o.y + r.y + r.h, p.height)
            if (x1 - x0 <= 1 || y1 - y0 <= 1) return null
            // lo corta una caja que no es una lista con scroll (ahí, cortar en el borde es lo normal)
            const scroll = p.contentY !== undefined || (p.parent && p.parent.contentY !== undefined)
            const corta = !scroll && (x1 - x0 < r.w - 1.5 || y1 - y0 < r.h - 1.5)
            r = { x: x0 - o.x, y: y0 - o.y, w: x1 - x0, h: y1 - y0, cortado: r.cortado || corta }
        }
        p = p.parent
    }
    const o = t.mapToItem(raiz, 0, 0)                        // y lo que cae dentro de la ventana
    const x0 = Math.max(o.x + r.x, 0), y0 = Math.max(o.y + r.y, 0)
    const x1 = Math.min(o.x + r.x + r.w, raiz.width), y1 = Math.min(o.y + r.y + r.h, raiz.height)
    if (x1 - x0 <= 1 || y1 - y0 <= 1) return null
    return { x: x0 - o.x, y: y0 - o.y, w: x1 - x0, h: y1 - y0, cortado: r.cortado }
}
function _nombre(o) { const s = String(o); return s.split("(")[0] }
function _ruta(o) { const r = []; let p = o; for (let i = 0; p && i < 6; i++) { r.unshift(_nombre(p)); p = p.parent } return r.join(">") }

function _textos(item, out, vistos) {
    if (!item || vistos.indexOf(item) >= 0) return
    vistos.push(item)
    if (_esTexto(item)) out.push(item)
    const hijos = item.data || item.children || []
    for (let i = 0; i < hijos.length; i++) {
        const h = hijos[i]
        if (h && h.contentItem && h.contentItem !== item && h.visible) _textos(h.contentItem, out, vistos)   // PopupWindow
        else if (h && h.width !== undefined) _textos(h, out, vistos)
    }
}

// ── Sombras cortadas ──
// La sombra de un vidrio que flota (Vidrio.qml, capa 8) necesita sitio dentro de su ventana; si la orilla queda cerca,
// se ve un rectángulo recto alrededor. Se calcula cuánta queda justo en el corte. En la orilla de la pantalla no cuenta.
function _vidrios(item, out) {
    if (!item || item.width === undefined) return
    if (item.flotante === true && item.sombraCorta !== undefined && _visible(item)) out.push(item)
    const hijos = item.children || []
    for (let i = 0; i < hijos.length; i++) _vidrios(hijos[i], out)
}
function _queda(d, difumina, fuerza) {   // la sombra a «d» px del vidrio: la cola de una campana de Gauss
    const z = d / (difumina / 2) / Math.SQRT2, t = 1 / (1 + 0.3275911 * Math.abs(z))
    const e = t * (0.254829592 + t * (-0.284496736 + t * (1.421413741 + t * (-1.453152027 + t * 1.061405429)))) * Math.exp(-z * z)
    return fuerza * (z >= 0 ? e / 2 : 1 - e / 2)
}
// La del Modo lite (VidrioLite.qml y vidrio.frag) se apaga sola a «aire» px: con ese sitio no se corta
function _quedaLite(d, aire, caida, fuerza) {
    const a = Math.max(0, Math.min(1, 1 - (d + 10) / (10 + aire - caida)))
    return fuerza * a * a * (3 - 2 * a)
}
function _sombras(v, hallazgos, lite) {
    const vs = [], raiz = v.contentItem, a = v.anchors || {}, m = v.margins || {}
    // una colgada (Colgadas.qml) no tiene anclas: toca la orilla de la pantalla si su caja llega hasta ella
    const c = v.caja, p = c && !v.anchors ? v.modelData : null
    const toca = { izquierda: p && c.x <= 0, derecha: p && c.x + c.width >= p.width, arriba: p && c.y <= 0, abajo: p && c.y + c.height >= p.height }
    _vidrios(raiz, vs)
    for (const o of vs) {
        const g = o.mapToItem(raiz, 0, 0), g2 = o.mapToItem(raiz, o.width, o.height)
        const b = o.sombraCorta ? 12 : 30, baja = o.sombraCorta ? 3 : lite ? 8 : 10, k = o.sombraCorta ? 0.30 : 0.40, aire = o.sombraCorta ? 14 : 24
        const orillas = { izquierda: [g.x, 0, a.left && !m.left], derecha: [raiz.width - g2.x, 0, a.right && !m.right],
                          arriba: [g.y, -baja, a.top && !m.top], abajo: [raiz.height - g2.y, baja, a.bottom && !m.bottom] }
        for (const lado in orillas) {
            const [d, corre, enLaOrilla] = orillas[lado]
            if (enLaOrilla || toca[lado] || d < -1) continue               // pegada a la orilla de la pantalla, o asomando a medias
            const q = lite ? _quedaLite(d - corre, aire, baja, k) : _queda(d - corre, b, k)
            if (q > 0.02) hallazgos.push({ tipo: "sombra cortada", texto: lado + ", a " + Math.round(d) + " px", donde: _ruta(o), sobra: Math.round(q * 100) })
        }
    }
}

// ventanas: lista de QsWindow; devuelve hallazgos {tipo, texto, donde, sobra}
function revisar(ventanas, lite) {
    const hallazgos = []
    for (const v of ventanas) {
        if (!v || !v.visible || !v.contentItem) continue
        _sombras(v, hallazgos, lite)
        const ts = []
        _textos(v.contentItem, ts, [])
        const cajas = []
        for (const t of ts) {
            if (!t.text || !_visible(t) || t.width <= 0) continue
            if (t.objectName === "calco") continue              // copia de otro texto en otro color (ya se revisa el original)
            const txt = String(t.text).replace(/<[^>]*>/g, "").slice(0, 60)
            const sinCorte = t.elide === 0 && t.wrapMode === 0
            const anchoReal = sinCorte ? Math.max(t.width, t.contentWidth) : t.width
            const altoReal = Math.max(t.height, t.contentHeight)
            const vis = _aLaVista(t, v.contentItem, anchoReal, altoReal)
            if (!vis) continue                                  // fuera de la vista (scroll): no cuenta
            if (vis.cortado) hallazgos.push({ tipo: "recortado por su caja", texto: txt, donde: _ruta(t) })
            if (t.truncated && t.elide === 0) hallazgos.push({ tipo: "cortado", texto: txt, donde: _ruta(t) })
            else if (t.truncated) hallazgos.push({ tipo: "con…", texto: txt, donde: _ruta(t) })
            if (sinCorte && t.contentWidth > t.width + 1.5 && t.width > 0 && !t.parent.clip)
                hallazgos.push({ tipo: "más ancho que su lugar", texto: txt, donde: _ruta(t), sobra: Math.round(t.contentWidth - t.width) })
            // ¿se sale de la caja que lo contiene?
            let c = t.parent
            while (c && !_esCaja(c)) c = c.parent
            if (c && !c.clip) {
                const r = t.mapToItem(c, 0, 0)
                const fuera = Math.max(-r.x, -r.y, r.x + anchoReal - c.width, r.y + altoReal - c.height)
                if (fuera > 1.5) hallazgos.push({ tipo: "fuera de su caja", texto: txt, donde: _ruta(t), sobra: Math.round(fuera) })
            }
            // las dos esquinas, ya en la ventana: así cuenta la escala de lo que se achica para caber (Inicio al 85 %)
            const hh = Math.min(vis.h, t.height || vis.h)
            const g = t.mapToItem(v.contentItem, vis.x, vis.y), g2 = t.mapToItem(v.contentItem, vis.x + vis.w, vis.y + hh)
            let raiz = t; while (raiz.parent) raiz = raiz.parent   // cada ventana emergente es su propia superficie
            cajas.push({ t: t, txt: txt, raiz: raiz, x: Math.min(g.x, g2.x), y: Math.min(g.y, g2.y), w: Math.abs(g2.x - g.x), h: Math.abs(g2.y - g.y) })
        }
        for (let i = 0; i < cajas.length; i++) for (let j = i + 1; j < cajas.length; j++) {
            const a = cajas[i], b = cajas[j]
            if (a.t.parent === b.t || b.t.parent === a.t || a.raiz !== b.raiz) continue
            const ix = Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x), iy = Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y)
            if (ix > 2 && iy > 2) hallazgos.push({ tipo: "encimados", texto: a.txt + " ⟷ " + b.txt, donde: _ruta(a.t) })
        }
    }
    return hallazgos
}
