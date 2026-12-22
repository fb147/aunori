// SPDX-License-Identifier: GPL-3.0-or-later
// El clima que se muestra (05 §2.2, 09 §2.4), igual en la isla, en Inicio y en Ajustes: lo último que trajo
// aunori-sesion (cada hora). Pasadas 6 horas sin red deja de contar como «ahora»; pasado un día, como dato.
pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io

Singleton {
    id: c
    FileView { id: archivo; path: (Quickshell.env("XDG_STATE_HOME") || Quickshell.env("HOME") + "/.local/state") + "/aunori/clima.json"; watchChanges: true; onFileChanged: reload(); printErrors: false }
    readonly property var d: { try { return JSON.parse(archivo.text()) || ({}) } catch (x) { return ({}) } }
    SystemClock { id: reloj; precision: SystemClock.Minutes }
    readonly property real _horas: { void reloj.date; const t = Date.parse(d.hora || ""); return isNaN(t) ? -1 : Math.max(0, (Date.now() - t) / 3600000) }
    readonly property bool hay: _horas >= 0 && _horas < 24 && d.temperatura !== undefined && d.temperatura !== null
    readonly property bool fresco: hay && _horas < 6
    readonly property string deCuando: hay && _horas >= 2 ? Idioma.t("a las {hora}", { hora: Tema.hora(new Date(Date.parse(d.hora))) }) : ""
    readonly property int temperatura: hay ? Math.round(d.temperatura) : 0
    readonly property string cielo: hay ? (d.cielo || d.clima || "despejado") : "despejado"
    readonly property string nombre: nombreDe(cielo)
    readonly property string icono: iconoDe(cielo, Tema.noche > 0.5)
    readonly property bool despejado: cielo === "despejado"

    function nombreDe(cual) {
        return ({ despejado: Idioma.t("Despejado"), parcial: Idioma.t("Algo nublado"), nublado: Idioma.t("Nublado"), niebla: Idioma.t("Niebla"),
                  llovizna: Idioma.t("Llovizna"), lluvia: Idioma.t("Lluvia"), nieve: Idioma.t("Nieve"), tormenta: Idioma.t("Tormenta") })[cual] || ""
    }
    function iconoDe(cual, deNoche) {
        return ({ parcial: deNoche ? "nube" : "sol-nube", nublado: "nube", niebla: "niebla", llovizna: "lluvia", lluvia: "lluvia", nieve: "nieve", tormenta: "tormenta" })[cual]
            || (deNoche ? "luna" : "sol")
    }
}
