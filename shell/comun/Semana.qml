// SPDX-License-Identifier: GPL-3.0-or-later
// Lo que cada elemento tiene cerca (05 §6 y §7): sus pendientes de la semana, si está en clase ahora y su próxima
// clase. Sale de tareas.json y de los horarios de elementos.json, y se mueve con el minuto de Tema.
pragma Singleton
import QtQuick
import Quickshell

Singleton {
    id: s
    readonly property date _reloj: { const m = Tema.minuto; return new Date() }
    readonly property string hora: Qt.formatTime(_reloj, "HH:mm")
    readonly property int hoy: (_reloj.getDay() + 6) % 7 + 1           // 1 = lunes, como en los horarios
    readonly property string fecha: Qt.formatDate(_reloj, "yyyy-MM-dd")
    readonly property string _tope: { const d = new Date(_reloj); d.setDate(d.getDate() + 7); return Qt.formatDate(d, "yyyy-MM-dd") }
    function _min(h) { return parseInt(h) * 60 + parseInt(h.slice(3)) }

    // sin hacer, de aquí a siete días, vencidos o sin fecha
    function pendientes(id) { return id ? Estado.tareas.filter(x => !x.hecha && x.elemento === id && (!x.fecha || x.fecha <= _tope)) : [] }
    function urgente(id) { return pendientes(id).some(x => x.fecha && x.fecha <= fecha) }   // para hoy, o ya se pasó
    // en «Vacaciones» no hay clases, hasta el día en que se vuelve si se dijo (06 §6.3; en el motor, entornos.con_clases):
    // "" si hay clases; si no, el día del regreso o «9999» si no se sabe
    function descansa(entorno, f) {
        const p = ((Estado.entornos.find(e => e.id === entorno) || {}).epoca || "").split(" ")
        return p[0] !== "vacaciones" || (p[1] && f >= p[1]) ? "" : p[1] || "9999"
    }
    function _horario(x) { return x && x.horario && !descansa(x.entorno, fecha) ? x.horario : [] }
    function vuelven(cuando) { return cuando === "9999" ? Idioma.t("De vacaciones") : Idioma.t("De vacaciones: las clases vuelven el {fecha}", { fecha: Idioma.fechaCorta(cuando) }) }
    // la clase que está pasando: hasta cuándo y cuánto lleva (0 a 1)
    function clase(x) {
        const h = _horario(x).find(c => c.dia === hoy && c.inicio <= hora && c.fin > hora)
        return h ? { fin: h.fin, parte: (_min(hora) - _min(h.inicio)) / Math.max(1, _min(h.fin) - _min(h.inicio)) } : null
    }
    // la que sigue: { dias (0 = hoy), dia, inicio }
    function proxima(x) {
        const l = _horario(x).map(c => ({ dia: c.dia, inicio: c.inicio, dias: c.dia === hoy && c.inicio <= hora ? 7 : (c.dia - hoy + 7) % 7 }))
        return l.sort((a, b) => a.dias - b.dias || (a.inicio < b.inicio ? -1 : 1))[0] || null
    }
    // de varios elementos: la clase en curso o la que sigue, con quién es: { el, dias, dia, inicio, fin, enCurso }
    function siguiente(els) {
        const l = []
        ;(els || []).forEach(x => _horario(x).forEach(c => {
            const enCurso = c.dia === hoy && c.inicio <= hora && c.fin > hora
            l.push({ el: x, dia: c.dia, inicio: c.inicio, fin: c.fin, enCurso: enCurso, dias: enCurso ? 0 : c.dia === hoy && c.inicio <= hora ? 7 : (c.dia - hoy + 7) % 7 })
        }))
        return l.sort((a, b) => a.dias - b.dias || (a.inicio < b.inicio ? -1 : 1))[0] || null
    }
    // cuánto falta: «en 35 min», «en 2 h 10 min», «mañana», «el jueves»; en curso, «termina en 20 min»
    function falta(p) {
        const n = _min(p.enCurso ? p.fin : p.inicio) - _min(hora)
        const t = n < 60 ? Idioma.t("{n} min", { n: n }) : n % 60 ? Idioma.t("{h} h {m} min", { h: Math.floor(n / 60), m: n % 60 }) : Idioma.t("{n} h", { n: n / 60 })
        return p.enCurso ? Idioma.t("Termina en {tiempo}", { tiempo: t }) : p.dias === 0 ? Idioma.t("En {tiempo}", { tiempo: t })
             : p.dias === 1 ? Idioma.t("Mañana") : p.dias === 7 ? Idioma.t("En una semana") : diaDe(p.dia).charAt(0).toUpperCase() + diaDe(p.dia).slice(1)
    }
    function diaDe(n) { const d = Idioma.meta("dias")[n - 1] || ""; return Idioma.codigo === "en" ? d : d.toLowerCase() }
    function textoProxima(x) {
        const c = clase(x), p = proxima(x), v = x && (x.horario || []).length ? descansa(x.entorno, fecha) : ""
        return v ? vuelven(v) : c ? Idioma.t("En clase hasta las {hora}", { hora: Tema.horaDe(c.fin) }) : !p ? ""
             : p.dias === 0 ? Idioma.t("Próxima clase: hoy a las {hora}", { hora: Tema.horaDe(p.inicio) })
             : p.dias === 1 ? Idioma.t("Próxima clase: mañana a las {hora}", { hora: Tema.horaDe(p.inicio) })
             : Idioma.t("Próxima clase: {dia} a las {hora}", { dia: diaDe(p.dia), hora: Tema.horaDe(p.inicio) })
    }
    // en una línea corta, bajo su nombre: «Hoy a las 10:00 · 2 pendientes»
    function resumen(x) {
        const t = Estado.tiendaDe(x), l = []
        if (t) {
            const n = Estado.juegos.filter(j => (j.origen || "").toLowerCase() === t.id).length
            return !t.instalada ? Idioma.t("Sin instalar") : n ? Idioma.n(n, "1 juego", "{n} juegos") : ""
        }
        const c = clase(x), p = proxima(x), n = pendientes((x || {}).id).length
        if (c) l.push(Idioma.t("En clase hasta las {hora}", { hora: Tema.horaDe(c.fin) }))
        else if (p && p.dias === 0) l.push(Idioma.t("Hoy a las {hora}", { hora: Tema.horaDe(p.inicio) }))
        else if (p && p.dias === 1) l.push(Idioma.t("Mañana a las {hora}", { hora: Tema.horaDe(p.inicio) }))
        if (n) l.push(Idioma.n(n, "1 pendiente", "{n} pendientes"))
        return l.join(" · ")
    }
}
