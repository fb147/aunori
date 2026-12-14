// SPDX-License-Identifier: GPL-3.0-or-later
// Ajustes › Accesibilidad.
import QtQuick
import qs.comun
import qs.controles

Pagina {
    id: p
    titulo: Idioma.t("Accesibilidad")
    readonly property var a: p.est.accesibilidad || ({})
    Grupo {
        Fila { aj: p.aj; clave: "zoom"; titulo: Idioma.t("Lupa")
               detalle: p.a.zoom && [1, 1.5, 2, 3, 4].indexOf(p.a.zoom) < 0 ? Idioma.t("Actual: {v}× · Agranda lo que rodea al puntero", { v: p.a.zoom }) : Idioma.t("Agranda lo que rodea al puntero")
            Segmentado { readonly property var v: [1, 1.5, 2, 3, 4]; opciones: [Idioma.t("Apagada"), "1.5×", "2×", "3×", "4×"]
                         actual: v.indexOf(p.a.zoom || 1)
                         onElegido: i => p.hacer(["acc", "ajustar", "zoom", String(v[i])], "zoom") } }
        Fila { aj: p.aj; clave: "texto"; titulo: Idioma.t("Tamaño del texto")
               detalle: p.a.texto && [90, 100, 115, 130].indexOf(p.a.texto) < 0 ? Idioma.t("Actual: {n} % · En las barras, paneles y Ajustes", { n: p.a.texto }) : Idioma.t("En las barras, paneles y Ajustes")
            Segmentado { readonly property var v: [90, 100, 115, 130]; opciones: ["90 %", "100 %", "115 %", "130 %"]
                         actual: v.indexOf(p.a.texto || 100)
                         onElegido: i => p.hacer(["acc", "ajustar", "texto", String(v[i])], "texto") } }
        Fila { aj: p.aj; clave: "cursor"; titulo: Idioma.t("Tamaño del cursor")
               detalle: p.a.cursor && [24, 32, 48].indexOf(p.a.cursor) < 0 ? Idioma.t("Actual: {n} px", { n: p.a.cursor }) : ""
            Segmentado { readonly property var v: [24, 32, 48]; opciones: [Idioma.t("Normal"), Idioma.t("Grande"), Idioma.t("Muy grande")]
                         actual: v.indexOf(p.a.cursor || 24)
                         onElegido: i => p.hacer(["acc", "ajustar", "cursor", String(v[i])], "cursor") } }
        Fila { aj: p.aj; clave: "contraste"; titulo: Idioma.t("Más contraste"); detalle: Idioma.t("Vidrio más opaco y bordes más marcados")
            Interruptor { encendido: !!p.a.contraste; onCambiado: x => p.hacer(["acc", "ajustar", "contraste", x ? "sí" : "no"], "contraste") } }
        Fila { aj: p.aj; clave: "reducido"; titulo: Idioma.t("Movimiento reducido"); detalle: Idioma.t("Menos animaciones y sin partículas")
            Interruptor { encendido: !!(Estado.ajustes.apariencia || {}).movimiento_reducido
                          onCambiado: x => p.hacer(["apariencia", "reducido", x ? "sí" : "no"], "reducido") } }
    }
}
