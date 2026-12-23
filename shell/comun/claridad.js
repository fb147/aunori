// SPDX-License-Identifier: GPL-3.0-or-later
// Las cuentas de lo claro que hay detrás de un vidrio (03 §5.1); las prueba pruebas/f10-personalizacion/prueba_inicio.py.
.pragma library

// Una muestra en PPM: tres líneas de cabecera y tres bytes por punto. Manda lo más claro (el 80 %): basta media página
// en blanco para que la letra se pierda
function leer(b) {
    let i = 0
    for (let l = 0; l < 3 && i < b.length; i++) if (b[i] === 10) l++
    const v = []
    for (; i + 2 < b.length; i += 3) v.push((0.2126 * b[i] + 0.7152 * b[i + 1] + 0.0722 * b[i + 2]) / 255)
    return v.length ? v.sort((x, y) => x - y)[Math.floor(v.length * 0.8)] : 0
}

// El relleno que hace falta para que lo de detrás, ya mezclado con el vidrio («propio», su luminancia), no pase de
// 0.22: ahí la letra secundaria conserva 3:1. Sobre lo oscuro, ninguno
function cuerpo(claro, propio) { return claro > 0.4 ? Math.max(0, Math.min(0.92, 1 - (0.22 - propio) / (claro - propio))) : 0 }
