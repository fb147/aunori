// SPDX-License-Identifier: GPL-3.0-or-later
// Una hora escrita como sea: «8», «8:30», «830», «8 pm», «8:30 p. m.», «18h» → «HH:MM»; "" si no lo es. Es lo mismo que
// entiende el motor (agenda._hora); pruebas/f10-personalizacion las compara.
.pragma library

function leer(t) {
    const m = /^(\d{1,2})(?:[:.h]?([0-5]\d))?\s*(?:([ap])\.?\s?m?\.?|h|hrs?)?$/.exec((t || "").trim().toLowerCase())
    let h = m ? +m[1] : 24
    if (m && m[3]) h = h >= 1 && h <= 12 ? h % 12 + (m[3] === "p" ? 12 : 0) : 24
    return h < 24 ? (h < 10 ? "0" : "") + h + ":" + (m[2] || "00") : ""
}
