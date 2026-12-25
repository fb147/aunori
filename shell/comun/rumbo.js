// SPDX-License-Identifier: GPL-3.0-or-later
// Cuánto urge algo, con la misma regla de Aunori web: 3 es hoy o mañana, 2 es en estos días, 0 puede esperar. (12 §11.3)
.pragma library

function dias(f, hoy) { return Math.round((Date.parse(f + "T12:00:00") - Date.parse(hoy + "T12:00:00")) / 86400000) }

function nivel(x, hoy) {
    if (!x || !x.fecha) return 0
    const d = dias(x.fecha, hoy)
    if (x.clase === "examen") return d < 0 ? 0 : d <= 1 ? 3 : d <= 4 ? 2 : 0
    const n = d < -2 ? 0 : d <= 1 ? 3 : d <= 3 ? 2 : 0      // lo que ya pasó hace días no se reclama
    return x.lista && d > 0 ? Math.min(n, 2) : n            // ya está hecha: solo falta llevarla
}

// Lo más urgente de todo, o nada. Lo que aquí ya se marcó hecho deja de contar sin esperar al servidor
function urge(cosas, hechas, hoy) {
    return cosas.filter(x => !hechas[x.id] && nivel(x, hoy) >= 2)
        .sort((a, b) => nivel(b, hoy) - nivel(a, hoy) || (a.fecha < b.fecha ? -1 : a.fecha > b.fecha ? 1 : 0))[0] || null
}
