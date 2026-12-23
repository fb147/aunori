// SPDX-License-Identifier: GPL-3.0-or-later
// Lo del calendario que comparten el panel (05 §9) y el widget Mes (09 §2.4): cómo empieza la semana, las celdas de un mes
// y qué hay cada día. Los eventos y las clases se ordenan una sola vez por cambio, no en cada celda.
pragma Singleton
import QtQuick
import Quickshell

Singleton {
    id: f
    property var abrir: null       // el día (Date) que el calendario enseña al abrirse; él lo toma y lo borra
    readonly property bool empiezaDomingo: ((Estado.ajustes.fecha || {}).semana || "lunes") === "domingo"
    readonly property var iniciales: { const d = Idioma.meta("dias_inicial"); return empiezaDomingo ? [d[6]].concat(d.slice(0, 6)) : d }
    function mismo(a, b) { return a.getFullYear() === b.getFullYear() && a.getMonth() === b.getMonth() && a.getDate() === b.getDate() }
    function inicioSemana(d) { const x = new Date(d); x.setDate(x.getDate() - (empiezaDomingo ? x.getDay() : (x.getDay() + 6) % 7)); return x }
    function seguidos(desde, n) { const l = []; for (let i = 0; i < n; i++) { const d = new Date(desde); d.setDate(desde.getDate() + i); l.push(d) } return l }
    // las celdas de un mes: 42 siempre, o solo las semanas que toca
    function delMes(base, justas) {
        const ini = inicioSemana(base), faltan = Math.round((new Date(base.getFullYear(), base.getMonth() + 1, 1) - ini) / 864e5)
        return seguidos(ini, justas ? Math.ceil(faltan / 7) * 7 : 42)
    }
    // «hace 5 min», «hace 3 h», «ayer», «hace 4 días»; de día en día por el calendario, no cada 24 horas
    function hace(segundos) {
        const d = new Date(segundos * 1000), hoy = new Date(), m = Math.max(0, Math.round((hoy - d) / 60000))
        const dias = Math.round((new Date(hoy.getFullYear(), hoy.getMonth(), hoy.getDate()) - new Date(d.getFullYear(), d.getMonth(), d.getDate())) / 864e5)
        if (m < 1) return Idioma.t("hace un momento")
        if (m < 60) return Idioma.t("hace {n} min", { n: m })
        if (dias < 1 || m < 360) return Idioma.n(Math.round(m / 60), "hace 1 h", "hace {n} h")
        return dias < 2 ? Idioma.t("ayer") : Idioma.n(dias, "hace 1 día", "hace {n} días")
    }
    readonly property var _indice: {
        const porFecha = {}, porDia = { 1: [], 2: [], 3: [], 4: [], 5: [], 6: [], 7: [] }, color = {}
        Estado.elementos.forEach(el => {
            color[el.id] = el.color || ""
            ;(el.horario || []).forEach(h => {
                if (porDia[h.dia]) porDia[h.dia].push({ tipo: "clase", id: el.id, elemento: el.id, titulo: el.nombre, hora: h.inicio, fin: h.fin, color: el.color || "" })
            })
        })
        Estado.eventos.forEach(ev => {
            if (!porFecha[ev.fecha]) porFecha[ev.fecha] = []
            porFecha[ev.fecha].push({ tipo: "evento", id: ev.id, elemento: ev.elemento || "", titulo: ev.titulo, hora: ev.hora || "", fin: ev.fin || "",
                                      color: ev.elemento ? (color[ev.elemento] || "") : "" })
        })
        return { porFecha: porFecha, porDia: porDia }
    }
    function cosasDe(d) {
        return (_indice.porFecha[Qt.formatDate(d, "yyyy-MM-dd")] || []).concat(_indice.porDia[(d.getDay() + 6) % 7 + 1] || [])
            .sort((a, b) => (a.hora || "") < (b.hora || "") ? -1 : ((a.hora || "") > (b.hora || "") ? 1 : 0))
    }
    // lo que se marca con un punto: la rutina diaria (Cena, Dormir…) llenaría todas las celdas de puntos iguales
    function marcadas(d) { return cosasDe(d).filter(x => !Rutinas.es(x)) }
}
