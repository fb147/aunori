// SPDX-License-Identifier: GPL-3.0-or-later
// Lo del calendario que comparten el panel (05 §9) y el widget Mes (09 §2.4): cómo empieza la semana, las celdas de un mes
// y qué hay cada día: eventos (también los de varios días y los de calendarios de solo lectura), clases y pendientes con
// fecha. Se ordenan una sola vez por cambio, no en cada celda.
pragma Singleton
import QtQuick
import Quickshell
import "horas.js" as Horas

Singleton {
    id: f
    property var abrir: null       // el día (Date) que el calendario enseña al abrirse; él lo toma y lo borra
    property string editar: ""     // y el evento que abre ahí para cambiarlo (se pone antes que el día)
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
    function leerHora(t) { return Horas.leer(t) }     // «8 pm» → «20:00»; "" si no es una hora
    // cuándo es, en palabras: «10:00 – 11:30», «Todo el día · hasta el 4 ene», «Hasta las 09:00»
    function cuando(x) {
        const sigue = x.sigue ? Idioma.t("hasta el {fecha}", { fecha: Idioma.fechaCorta(x.sigue) }) : ""
        if (!x.hora && x.fin) return Idioma.t("Hasta las {hora}", { hora: Tema.horaDe(x.fin) })
        const h = x.hora ? Tema.horas(x.hora, x.fin) : Idioma.t("Todo el día")
        return sigue ? h + " · " + sigue : h
    }
    // ¿le queda algo hoy? Lo que termina al día siguiente (22:00 a 02:00) sigue
    function queda(x, ahora) { return !x.fin || x.fin > ahora || (!!x.hora && x.fin < x.hora) }
    readonly property var enUso: { const a = {}; Estado.activos.forEach(e => a[e.id] = true); return Estado.elementos.filter(x => a[x.entorno]) }
    function _calendario(g) {                  // de qué calendario de solo lectura es: { nombre, color }
        if (g.indexOf("ro:") === 0) return Estado.calendarios[g.slice(3, g.lastIndexOf(":"))] || { nombre: "Google", color: "" }
        return g.indexOf("ical:") === 0 ? { nombre: "iCal", color: "" } : null
    }
    readonly property var _indice: {
        const porFecha = {}, porDia = { 1: [], 2: [], 3: [], 4: [], 5: [], 6: [], 7: [] }, color = {}
        const poner = (f, x) => { if (!porFecha[f]) porFecha[f] = []; porFecha[f].push(x) }
        Estado.elementos.forEach(el => color[el.id] = el.color || "")
        enUso.forEach(el => {
            (el.horario || []).forEach(h => {
                if (porDia[h.dia]) porDia[h.dia].push({ tipo: "clase", id: el.id, elemento: el.id, titulo: el.nombre, hora: h.inicio, fin: h.fin, color: el.color || "", entorno: el.entorno })
            })
        })
        Estado.eventos.forEach(ev => {
            const cal = _calendario(ev.google || "")
            const x = { tipo: "evento", id: ev.id, elemento: ev.elemento || "", titulo: ev.titulo, hora: ev.hora || "", fin: ev.fin || "", sigue: "", evento: ev,
                        ajeno: cal ? cal.nombre : "", color: cal ? cal.color : ev.elemento ? (color[ev.elemento] || "") : "" }
            if (!ev.hasta || ev.hasta <= ev.fecha) { poner(ev.fecha, x); return }
            const d = new Date(ev.fecha + "T12:00:00")
            for (let i = 0, k = ev.fecha; i < 400 && k <= ev.hasta; i++) {      // uno por cada día que dura
                const ultimo = k === ev.hasta
                poner(k, Object.assign({}, x, { hora: i === 0 ? x.hora : "", fin: ultimo ? x.fin : "", sigue: ultimo ? "" : ev.hasta }))
                d.setDate(d.getDate() + 1); k = Qt.formatDate(d, "yyyy-MM-dd")
            }
        })
        Estado.tareas.forEach(t => { if (t.fecha && !t.hecha) poner(t.fecha, { tipo: "tarea", id: t.id, elemento: t.elemento || "", titulo: t.texto, hora: "", fin: "", sigue: "",
                                                                               ajeno: "", color: color[t.elemento] || "" }) })
        return { porFecha: porFecha, porDia: porDia }
    }
    function cosasDe(d) {
        const f = Qt.formatDate(d, "yyyy-MM-dd")
        return (_indice.porFecha[f] || []).concat((_indice.porDia[(d.getDay() + 6) % 7 + 1] || []).filter(x => !Semana.descansa(x.entorno, f)))
            .sort((a, b) => (a.hora || "") < (b.hora || "") ? -1 : ((a.hora || "") > (b.hora || "") ? 1 : 0))
    }
    // lo que se marca con un punto: la rutina diaria (Cena, Dormir…) llenaría todas las celdas de puntos iguales. Las
    // clases van al final: se repiten cada semana, y lo de ese día no se queda sin punto por ellas
    function marcadas(d) { const l = cosasDe(d).filter(x => !Rutinas.es(x)); return l.filter(x => x.tipo !== "clase").concat(l.filter(x => x.tipo === "clase")) }
}
