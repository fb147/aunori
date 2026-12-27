// SPDX-License-Identifier: GPL-3.0-or-later
// Ajustes › Sistema: traer lo nuevo de Aunori, los programas por uso y los módulos (10 §6 a §8). Instalar y actualizar se hacen a la vista,
// en una terminal que pide la contraseña si hace falta; al volver a esta ventana, la página ya dice cómo quedó.
import QtQuick
import qs.comun
import qs.controles

Column {
    id: g
    property var pag                      // la Pagina (aj, est, hacer)
    width: parent.width; spacing: 16
    Grupo {
        titulo: Idioma.t("Actualizar")
        Fila { aj: g.pag.aj; clave: "actualizar"; titulo: Idioma.t("Actualizar el sistema"); detalle: Idioma.t("Todas las apps y el sistema, en una terminal que pide tu contraseña")
            Boton { mini: true; texto: Idioma.t("Actualizar…"); onPulsado: g.pag.hacer(["sis", "actualizar"], "actualizar") } }
        Fila { aj: g.pag.aj; clave: "actualizar-aunori"; titulo: Idioma.t("Actualizar Aunori")
               detalle: Idioma.t("Trae lo nuevo de GitHub, guarda una copia de tus datos y lo aplica. Tienes la {version}", { version: (g.pag.est.sistema || {}).aunori || "" })
            Boton { mini: true; tipo: "secundario"; texto: Idioma.t("Buscar…"); onPulsado: g.pag.hacer(["sis", "aunori"], "actualizar-aunori") } }
    }
    Grupo {
        visible: usos.count > 0
        Fila { aj: g.pag.aj; clave: "usos"; titulo: Idioma.t("Programas por uso"); detalle: Idioma.t("Para qué usas esta computadora: agrega de una vez los programas de cada cosa") }
        Repeater {
            id: usos
            model: g.pag.est.usos || []
            Fila { id: u; required property var modelData
                   aj: g.pag.aj; clave: "uso-" + modelData.id; titulo: modelData.nombre
                   detalle: modelData.detalle + (modelData.puesto || !modelData.descarga ? "" : " · " + Idioma.t("unos {n} MB", { n: modelData.descarga }))
                Row { spacing: 6
                    Icono { visible: u.modelData.puesto; nombre: "hecho"; lado: 14; anchors.verticalCenter: parent.verticalCenter }
                    Texto { visible: u.modelData.puesto; text: Idioma.t("Instalado"); estilo: "meta"; color: Tema.textoSecundario; anchors.verticalCenter: parent.verticalCenter }
                    Boton { visible: !u.modelData.puesto; mini: true; tipo: "secundario"; texto: Idioma.t("Agregar…")
                            onPulsado: g.pag.hacer(["sis", "uso", u.modelData.id], u.clave) } } }
        }
    }
    Grupo {
        visible: modulos.count > 0
        Fila { aj: g.pag.aj; clave: "modulos"; titulo: Idioma.t("Módulos"); detalle: Idioma.t("Lo que Aunori puede agregar a este equipo. Cada uno dice antes qué toca") }
        Repeater {
            id: modulos
            model: (g.pag.est.modulos || []).filter(m => m.id !== "juegos")      // ese es el uso «Jugar», arriba
            Fila { id: m; required property var modelData
                   aj: g.pag.aj; clave: "modulo-" + modelData.id; titulo: modelData.nombre; detalle: modelData.detalle
                Row { spacing: 6
                    Icono { visible: m.modelData.puesto; nombre: "hecho"; lado: 14; anchors.verticalCenter: parent.verticalCenter }
                    Texto { visible: m.modelData.puesto; text: Idioma.t("Instalado"); estilo: "meta"; color: Tema.textoSecundario; anchors.verticalCenter: parent.verticalCenter }
                    Boton { visible: !m.modelData.puesto; mini: true; tipo: "secundario"; texto: Idioma.t("Instalar…")
                            onPulsado: g.pag.hacer(["sis", "modulo", m.modelData.id], m.clave) } } }
        }
    }
}
