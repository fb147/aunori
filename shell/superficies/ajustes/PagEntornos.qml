// SPDX-License-Identifier: GPL-3.0-or-later
// Ajustes › Entornos: cada entorno con editar, pausar o activar, y el administrador completo.
import QtQuick
import qs.comun
import qs.controles

Pagina {
    id: p
    titulo: Idioma.t("Entornos")
    explica: Idioma.t("Cada entorno tiene su Inicio, su muelle y sus elementos. Pausar lo saca del selector sin borrar nada (siempre queda al menos uno activo).")
    Grupo {
        titulo: Idioma.t("Tus entornos")
        Fila { aj: p.aj; clave: "entornos"; titulo: Idioma.t("Tus entornos"); detalle: Idioma.n(Estado.entornos.length, "1 en total", "{n} en total")
            Boton { mini: true; tipo: "secundario"; texto: Idioma.t("Administrar…")
                    onPulsado: Estado.formulario = { tipo: "entornos", pantalla: Estado.pantallaFoco } } }
        Repeater {
            model: Estado.entornos
            Fila {
                required property var modelData
                aj: p.aj; clave: "ent-" + modelData.id
                titulo: "· " + modelData.nombre
                readonly property int n: Estado.elementos.filter(x => x.entorno === modelData.id).length
                readonly property string cant: Estado.cuantos(n, modelData.plantilla)
                detalle: Idioma.t("{cantidad} · {estado}", {
                    cantidad: cant.charAt(0).toUpperCase() + cant.slice(1),
                    estado: ({ activo: Idioma.t("Activo"), pausado: Idioma.t("En pausa"), archivado: Idioma.t("Archivado") })[modelData.estado] || Idioma.t("Activo")
                })
                Row { spacing: 6
                    Boton { mini: true; tipo: "secundario"
                            texto: modelData.estado === "activo" ? Idioma.t("Pausar") : Idioma.t("Activar")
                            enabled: !(modelData.estado === "activo" && Estado.activos.length <= 1)
                            onPulsado: p.hacer(["entorno", modelData.estado === "activo" ? "pausar" : "desarchivar", modelData.id], "ent-" + modelData.id) }
                    Boton { mini: true; tipo: "secundario"; texto: Idioma.t("Editar…")
                            onPulsado: Estado.formulario = { tipo: "editar-entorno", id: modelData.id, pantalla: Estado.pantallaFoco } } }
            }
        }
        Fila { aj: p.aj; clave: "nuevo"; titulo: Idioma.t("Entorno nuevo"); detalle: Idioma.t("Escuela, trabajo, personal, medios, juegos o vacío")
            Boton { mini: true; texto: Idioma.t("+ Entorno nuevo"); onPulsado: Estado.formulario = { tipo: "entorno", pantalla: Estado.pantallaFoco } } }
    }
}
