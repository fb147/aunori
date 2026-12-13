// SPDX-License-Identifier: GPL-3.0-or-later
// Ajustes › Accesibilidad.
import QtQuick
import qs.comun
import qs.controles

Pagina {
    id: p
    titulo: "Accesibilidad"
    readonly property var a: p.est.accesibilidad || ({})
    Grupo {
        Fila { aj: p.aj; clave: "zoom"; titulo: "Lupa"
               detalle: (p.a.zoom && [1, 1.5, 2, 3, 4].indexOf(p.a.zoom) < 0 ? "Actual: " + p.a.zoom + "× · " : "") + "Agranda lo que rodea al puntero"
            Segmentado { readonly property var v: [1, 1.5, 2, 3, 4]; opciones: ["Apagada", "1.5×", "2×", "3×", "4×"]
                         actual: v.indexOf(p.a.zoom || 1)
                         onElegido: i => p.hacer(["acc", "ajustar", "zoom", String(v[i])], "zoom") } }
        Fila { aj: p.aj; clave: "texto"; titulo: "Tamaño del texto"
               detalle: (p.a.texto && [90, 100, 115, 130].indexOf(p.a.texto) < 0 ? "Actual: " + p.a.texto + " % · " : "") + "En las barras, paneles y Ajustes"
            Segmentado { readonly property var v: [90, 100, 115, 130]; opciones: ["90 %", "100 %", "115 %", "130 %"]
                         actual: v.indexOf(p.a.texto || 100)
                         onElegido: i => p.hacer(["acc", "ajustar", "texto", String(v[i])], "texto") } }
        Fila { aj: p.aj; clave: "cursor"; titulo: "Tamaño del cursor"
               detalle: p.a.cursor && [24, 32, 48].indexOf(p.a.cursor) < 0 ? "Actual: " + p.a.cursor + " px" : ""
            Segmentado { readonly property var v: [24, 32, 48]; opciones: ["Normal", "Grande", "Muy grande"]
                         actual: v.indexOf(p.a.cursor || 24)
                         onElegido: i => p.hacer(["acc", "ajustar", "cursor", String(v[i])], "cursor") } }
        Fila { aj: p.aj; clave: "contraste"; titulo: "Más contraste"; detalle: "Vidrio más opaco y bordes más marcados"
            Interruptor { encendido: !!p.a.contraste; onCambiado: x => p.hacer(["acc", "ajustar", "contraste", x ? "sí" : "no"], "contraste") } }
        Fila { aj: p.aj; clave: "reducido"; titulo: "Movimiento reducido"; detalle: "Menos animaciones y sin partículas"
            Interruptor { encendido: !!(Estado.ajustes.apariencia || {}).movimiento_reducido
                          onCambiado: x => p.hacer(["apariencia", "reducido", x ? "sí" : "no"], "reducido") } }
    }
}
