// SPDX-License-Identifier: GPL-3.0-or-later
// Ajustes › Entornos: cada entorno con editar, pausar o activar, y el administrador completo.
import QtQuick
import qs.comun
import qs.controles

Pagina {
    id: p
    titulo: "Entornos"
    explica: "Cada entorno tiene su Inicio, su muelle y sus elementos. Pausar lo saca del selector sin borrar nada (siempre queda al menos uno activo)."
    Grupo {
        titulo: "Tus entornos"
        Fila { aj: p.aj; clave: "entornos"; titulo: "Tus entornos"; detalle: Estado.entornos.length + " en total"
            Boton { mini: true; tipo: "secundario"; texto: "Administrar…"
                    onPulsado: Estado.formulario = { tipo: "entornos", pantalla: Estado.pantallaFoco } } }
        Repeater {
            model: Estado.entornos
            Fila {
                required property var modelData
                aj: p.aj; clave: "ent-" + modelData.id
                titulo: "· " + modelData.nombre
                readonly property int n: Estado.elementos.filter(x => x.entorno === modelData.id).length
                readonly property string cant: Estado.cuantos(n, modelData.plantilla)
                detalle: cant.charAt(0).toUpperCase() + cant.slice(1)
                         + " · " + (({ activo: "Activo", pausado: "En pausa", archivado: "Archivado" })[modelData.estado] || "Activo")
                Row { spacing: 6
                    Boton { mini: true; tipo: "secundario"
                            texto: modelData.estado === "activo" ? "Pausar" : "Activar"
                            enabled: !(modelData.estado === "activo" && Estado.activos.length <= 1)
                            onPulsado: p.hacer(["entorno", modelData.estado === "activo" ? "pausar" : "desarchivar", modelData.id], "ent-" + modelData.id) }
                    Boton { mini: true; tipo: "secundario"; texto: "Editar…"
                            onPulsado: Estado.formulario = { tipo: "editar-entorno", id: modelData.id, pantalla: Estado.pantallaFoco } } }
            }
        }
        Fila { aj: p.aj; clave: "nuevo"; titulo: "Entorno nuevo"; detalle: "Escuela, trabajo, personal, medios, juegos o vacío"
            Boton { mini: true; texto: "+ Entorno nuevo"; onPulsado: Estado.formulario = { tipo: "entorno", pantalla: Estado.pantallaFoco } } }
    }
}
