// SPDX-License-Identifier: GPL-3.0-or-later
// Lo que la isla ofrece al copiar (05 §2.2). El motor reconoce qué es (motor/aunori/copiado.py) y aquí se decide si
// ofrecerlo y qué hace el clic: abrir el enlace, llevar la fecha al calendario o ver la dirección en el mapa. Nada
// sale del equipo hasta que alguien lo pulsa. Se quita en Ajustes › Apariencia.
pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Hyprland

Singleton {
    id: c
    property var agendar: null            // { dato: AAAA-MM-DD, hora, titulo }: el calendario lo toma y lo vacía
    function _enNavegador() {             // un enlace copiado del navegador ya se está viendo: ofrecerlo estorba
        const t = Hyprland.activeToplevel, e = t && t.wayland ? Estado.entrada(t.wayland.appId) : null
        return !!e && (e.categories || []).indexOf("WebBrowser") >= 0
    }
    function _abrir(url) { Quickshell.execDetached(["xdg-open", url]) }
    function ofrecer(x) {
        if (!x || Jugando.id !== "") return
        const dura = Tema.espera("oferta")
        if (x.tipo === "enlace") {
            if (!_enNavegador()) Estado.pildora(Idioma.t("Abrir {sitio}", { sitio: x.sitio }), { icono: "enlace", dura: dura, hacer: () => _abrir(x.dato) })
        } else if (x.tipo === "fecha") {
            const d = new Date(x.dato + "T12:00:00"), cuando = Idioma.fechaLarga(d) + (x.hora ? " · " + x.hora : "")
            Estado.pildora(Idioma.t("Agendar: {cuando}", { cuando: cuando }), { icono: "calendario", dura: dura, hacer: () => {
                agendar = x
                if (!Estado.panel || Estado.panel.nombre !== "calendario") Estado.alternarPanel("calendario")
            } })
        } else if (x.tipo === "lugar") {
            Estado.pildora(Idioma.t("Ver en el mapa"), { icono: "lugar", dura: dura, hacer: () => _abrir("https://www.google.com/maps/search/?api=1&query=" + encodeURIComponent(x.dato)) })
        }
    }
}
