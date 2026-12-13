// SPDX-License-Identifier: GPL-3.0-or-later
// La rutina de la agenda: una serie que se repite casi todos los días (Cena, Baño,
// Dormir…). La serie es el id de Google antes de «_», o el título con su hora. Siete veces o más y en el
// 70 % o más de los días que abarca. El calendario no la marca en la rejilla; los Inicios la juntan en una línea.
pragma Singleton
import QtQuick
import Quickshell

Singleton {
    readonly property var ids: {
        const n = {}, ini = {}, fin = {}, de = {}, r = {}
        Estado.eventos.forEach(e => {
            const k = e.google ? String(e.google).split("_")[0] : e.titulo + "@" + (e.hora || "")
            de[e.id] = k; n[k] = (n[k] || 0) + 1
            if (!ini[k] || e.fecha < ini[k]) ini[k] = e.fecha
            if (!fin[k] || e.fecha > fin[k]) fin[k] = e.fecha
        })
        Object.keys(de).forEach(id => { const k = de[id], dias = (new Date(fin[k]) - new Date(ini[k])) / 864e5 + 1
                                        if (n[k] >= 7 && n[k] / dias >= 0.7) r[id] = true })
        return r
    }
    function es(x) { return !!x && x.tipo === "evento" && !!ids[x.id] }
}
