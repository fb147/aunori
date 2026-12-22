// SPDX-License-Identifier: GPL-3.0-or-later
// Las ventanas abiertas: las de cada app y dónde está cada una, dicho con el nombre que le puso la persona. Lo usan el
// muelle (los puntos bajo cada ícono) y la vista previa de una app (05 §8).
// Quickshell anota la clase, el sitio y el tamaño de una ventana solo cuando se le pide la lista: aquí se pide cada vez
// que algo cambia, y las vistas en miniatura la piden también al abrirse (redimensionar con el ratón no avisa). Sin esto,
// a una ventana recién abierta le faltaba su punto en el muelle o su lugar en Super + Tab.
pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Hyprland

Singleton {
    function alDia() { Hyprland.refreshToplevels() }
    Component.onCompleted: alDia()
    Timer { id: pedir; interval: 80; onTriggered: Hyprland.refreshToplevels() }
    Connections {
        target: Hyprland
        function onRawEvent(ev) { if (/^(openwindow|closewindow|movewindowv2|changefloatingmode|fullscreen|configreloaded)$/.test(ev.name)) pedir.restart() }
    }
    function claseDe(app) { return String(app || "").split(" ")[0].toLowerCase() }
    function de(app) {
        const clase = claseDe(app)
        if (!clase) return []
        const e = Estado.entrada(app), arranque = e ? (e.startupClass || "").toLowerCase() : ""
        return Hyprland.toplevels.values.filter(t => {
            const c = ((t.lastIpcObject || {}).class || "").toLowerCase()
            return c !== "" && (c.indexOf(clase) >= 0 || c === arranque)
        })
    }
    // «Matemáticas 2», «Libre», «Inicio»: el número del escritorio, leído (06 §4.2)
    function lugar(ventana) {
        const id = ventana && ventana.workspace ? ventana.workspace.id : 0
        if (id < 1000) return ""
        const ent = Math.floor(id % 200000 / 1000), r = id % 1000
        if (id > 1800000) return Idioma.t("Libre") + (r - 990 > 1 ? " " + (r - 990) : "")
        const el = r >= 10 ? Estado.elementoEn(ent, Math.floor(r / 10)) : null
        return el ? el.nombre + (r % 10 > 1 ? " " + r % 10 : "") : r === 1 ? Idioma.t("Inicio") : ventana.workspace.name
    }
}
