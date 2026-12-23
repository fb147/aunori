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
    readonly property int temperatura: hay ? grados(d.temperatura) : 0
    readonly property string cielo: hay ? (d.cielo || d.clima || "despejado") : "despejado"
    readonly property string nombre: nombreDe(cielo)
    readonly property string icono: iconoDe(cielo, Tema.noche > 0.5)
    readonly property bool despejado: cielo === "despejado"
    // los datos se guardan en °C; se muestran como la persona los lee (Ajustes › Fecha e idioma)
    readonly property bool enF: (Tema.ajustes.fecha || {}).grados === "f"
    function grados(c) { return Math.round(enF ? c * 9 / 5 + 32 : c) }

    // lo que viene: las horas desde la próxima y los días desde mañana (con el dato viejo, lo que siga siendo futuro)
    readonly property var horas: { void reloj.date; const t = Date.now(); return hay ? (d.horas || []).filter(h => Date.parse(h.hora) > t) : [] }
    readonly property var dias: { const h = Qt.formatDate(reloj.date, "yyyy-MM-dd"); return hay ? (d.dias || []).filter(x => x.fecha > h) : [] }
    readonly property var hoy: { const h = Qt.formatDate(reloj.date, "yyyy-MM-dd"); return hay ? (d.dias || []).find(x => x.fecha === h) || null : null }
    // la primera hora de las próximas 12 en que lo más probable es que llueva
    readonly property var lluvia: { const t = Date.now() + 12 * 3600000; return ["lluvia", "llovizna", "tormenta"].indexOf(cielo) >= 0 ? null : horas.find(h => h.lluvia >= 50 && Date.parse(h.hora) <= t) || null }

    function nombreDe(cual) {
        return ({ despejado: Idioma.t("Despejado"), parcial: Idioma.t("Algo nublado"), nublado: Idioma.t("Nublado"), niebla: Idioma.t("Niebla"),
                  llovizna: Idioma.t("Llovizna"), lluvia: Idioma.t("Lluvia"), nieve: Idioma.t("Nieve"), tormenta: Idioma.t("Tormenta") })[cual] || ""
    }
    function iconoDe(cual, deNoche) {
        return ({ parcial: deNoche ? "nube" : "sol-nube", nublado: "nube", niebla: "niebla", llovizna: "lluvia", lluvia: "lluvia", nieve: "nieve", tormenta: "tormenta" })[cual]
            || (deNoche ? "luna" : "sol")
    }
}
