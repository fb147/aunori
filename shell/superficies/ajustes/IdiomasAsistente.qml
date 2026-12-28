// SPDX-License-Identifier: GPL-3.0-or-later
// Ajustes › Asistente: en qué idiomas entiende (13 §10.11). El principal, y los que además reconoce.
import QtQuick
import qs.comun
import qs.controles

Column {
    id: c
    required property var pag                                  // PagAsistente: sus datos y sus acciones
    readonly property var mios: pag.a.mis_idiomas || []
    width: parent ? parent.width : 0

    Fila { aj: c.pag.aj; clave: "ast-idiomas"; titulo: Idioma.t("Idioma en que le hablas")
           detalle: Idioma.t("El principal: en el que contesta")
        Fluye { maximo: Math.min(440, c.pag.width - 60)
            Repeater { model: c.pag.a.idiomas || []
                Chip { required property var modelData; filtro: true; texto: modelData.nombre; elegido: c.mios[0] === modelData.codigo
                       onPulsado: if (!elegido) c.pag.hacer(["asistente", "idiomas", [modelData.codigo].concat(c.mios.filter(x => x !== modelData.codigo)).join(",")], "ast-idiomas") } } } }
    Fila { aj: c.pag.aj; clave: "ast-tambien"; titulo: Idioma.t("También entiende")
           detalle: Idioma.t("Lo que suene a otro idioma no cuenta. Mientras menos elijas, menos se confunde")
        Fluye { maximo: Math.min(440, c.pag.width - 60)
            Repeater { model: (c.pag.a.idiomas || []).filter(x => x.codigo !== c.mios[0])
                Chip { required property var modelData; filtro: true; texto: modelData.nombre; elegido: c.mios.includes(modelData.codigo)
                       onPulsado: c.pag.hacer(["asistente", "idiomas", (elegido ? c.mios.filter(x => x !== modelData.codigo) : c.mios.concat([modelData.codigo])).join(",")], "ast-tambien") } } } }
}
