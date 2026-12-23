// SPDX-License-Identifier: GPL-3.0-or-later
// Ajustes › Sistema: la sesión de respaldo (02 §5.1): entrar ahora, una sola vez, y a cuál se entra al encender. Sin el
// módulo «niri» no aparece: se instala en Módulos, más abajo.
import QtQuick
import qs.comun
import qs.controles

Grupo {
    id: g
    property var pag                      // la Pagina (aj, est, hacer)
    readonly property var s: pag.est.sesion_respaldo || ({})
    visible: s.puesta === true
    titulo: Idioma.t("Sesión de respaldo")
    Fila { aj: g.pag.aj; clave: "sesion-respaldo"; titulo: Idioma.t("Sesión de respaldo")
           detalle: Idioma.t("Un escritorio sencillo, aparte de Aunori, con «Reparar Aunori». Entra sola si Aunori no abre dos veces seguidas; «Entrar ahora» es una sola vez")
           disponible: g.s.a_mano === true
           motivo: Idioma.t("esta sesión se abrió sin su respaldo; desde la próxima vez que entres, ya lo tendrá")
        Boton { mini: true; tipo: "secundario"; texto: Idioma.t("Entrar ahora"); onPulsado: g.pag.hacer(["sesion", "respaldo", "--confirmado"], "sesion-respaldo") } }
    Fila { aj: g.pag.aj; clave: "al-encender"; titulo: Idioma.t("Al encender, entrar a")
           detalle: g.s.directa ? Idioma.t("Lo que se abre después de la contraseña del disco") : Idioma.t("La que viene elegida en la pantalla de entrada")
           disponible: !!g.s.al_encender; modulo: g.pag.falta("arranque"); motivo: modulo ? g.pag.moduloNombre("arranque") : Idioma.t("se elige en la pantalla de entrada")
        Segmentado { readonly property var v: ["aunori", "respaldo"]
                     opciones: ["Aunori", Idioma.t("Sesión de respaldo")]
                     actual: v.indexOf(g.s.al_encender || "aunori")
                     onElegido: i => g.pag.hacer(["sesion", "al-encender", v[i]], "al-encender") } }
}
