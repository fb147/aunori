// SPDX-License-Identifier: GPL-3.0-or-later
// Hacia dónde va cada proyecto y qué se debe (12 §11.3): lo último que dijo «Aunori web». Lo deja aunori-sincronizar en
// ~/.local/state/aunori/rumbo.json; sin servidor no hay archivo y nada de esto aparece. Las fechas se comparan con hoy
// aquí, así que «mañana» sigue bien aunque el servidor lleve días apagado.
pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io
import "rumbo.js" as Calculo

Singleton {
    id: r
    FileView { id: archivo; path: (Quickshell.env("XDG_STATE_HOME") || Quickshell.env("HOME") + "/.local/state") + "/aunori/rumbo.json"
               watchChanges: true; onFileChanged: reload(); printErrors: false; onLoadFailed: r._d = ({}); onLoaded: { try { r._d = JSON.parse(text()) || ({}) } catch (x) { r._d = ({}) } } }
    property var _d: ({})
    readonly property var cosas: _d.cosas || []
    readonly property var porId: { const m = {}; for (const x of cosas) m[x.id] = x; return m }

    function deProyecto(el) { return el ? (_d.proyectos || {})[el.id] || null : null }
    // Las metas llegan también como pendientes: en su proyecto se ven en «Hacia dónde va», y fuera de él solo la de ahora
    function sobra(id, dentro) {
        const x = porId[id]
        if (!x || x.clase !== "meta") return false
        const p = (_d.proyectos || {})[x.elemento]
        return !!p && (dentro || !p.meta || p.meta.id !== id)
    }
    // Lo que Nori vio al revisar una tarea antes de entregarla
    function nota(id) {
        const x = porId[id]
        return !x ? "" : x.falta ? Idioma.t("Nori vio que falta: {que}", { que: x.falta }) : x.lista ? Idioma.t("Lista. Falta entregarla.") : ""
    }

    function dias(f) { return Calculo.dias(f, Semana.fecha) }
    function cuando(f) {
        if (!f) return ""
        const d = dias(f)
        return d < -1 ? Idioma.t("era para el {fecha}", { fecha: Idioma.fechaCorta(f) }) : d === -1 ? Idioma.t("era para ayer") : d === 0 ? Idioma.t("hoy") : d === 1 ? Idioma.t("mañana")
             : d < 7 ? Idioma.n(d, "en 1 día", "en {n} días") : Idioma.fechaCorta(f)
    }
    function nivel(x) { return Calculo.nivel(x, Semana.fecha) }
    readonly property var urge: {
        const hechas = {}
        for (const t of Estado.tareas) if (t.hecha) hechas[t.id] = true
        return Calculo.urge(cosas, hechas, Semana.fecha)
    }
    function abrir(tipo, id) { Estado.orden(["enlace", "abrir", "#/" + tipo + "/" + id]) }
}
