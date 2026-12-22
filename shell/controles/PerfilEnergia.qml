// SPDX-License-Identifier: GPL-3.0-or-later
// El perfil de energía (08 §3.2), igual en el Centro de control, Rendimiento y Ajustes: solo los que este equipo tiene
// (sin un controlador que lo ofrezca no hay «Máximo»), y «Juego» mientras lo pone el árbitro.
import QtQuick
import Quickshell.Services.UPower
import qs.comun

Segmentado {
    id: s
    property bool automatico: false        // con «Automático» al frente y los nombres completos (Ajustes)
    signal pedir(var orden)
    readonly property string perfil: Estado.energia.perfil || "equilibrado"
    // en un texto: así las opciones no se rehacen cada vez que el árbitro escribe lo mismo
    readonly property string _ids: (automatico ? "automatico," : "") + "ahorro,equilibrado" + (PowerProfiles.hasPerformanceProfile ? ",rendimiento" : "") + (perfil === "juego" ? ",juego" : "")
    readonly property var ids: _ids.split(",")
    opciones: ids.map(x => ({ automatico: Idioma.t("Automático"), juego: Idioma.t("Juego"), equilibrado: Idioma.t("Normal"),
                              ahorro: automatico ? Idioma.t("Ahorro de batería") : Idioma.t("Ahorro"),
                              rendimiento: automatico ? Idioma.t("Máximo rendimiento") : Idioma.t("Máximo") })[x])
    actual: ids.indexOf(automatico && !Estado.energia.manual && perfil !== "juego" ? "automatico" : perfil)
    onElegido: i => {
        if (ids[i] === "juego") _pedido = -1                  // solo se muestra: lo pone el árbitro al abrir un juego
        else pedir(ids[i] === "automatico" ? ["energia", "automatico"] : ["energia", "perfil", ids[i]])
    }
}
