// SPDX-License-Identifier: GPL-3.0-or-later
// Ajustes › Apariencia: lo mismo que la pestaña «Paisaje y fondo» del modo editar, y el bloqueo.
import QtQuick
import Quickshell
import Quickshell.Io
import qs.comun
import qs.controles
import qs.superficies.editor

Pagina {
    id: p
    titulo: Idioma.t("Apariencia")
    explica: Idioma.t("El tema da los colores y el fondo de todo el sistema, y cambian con la hora del día.")
    readonly property var ap: Estado.ajustes.apariencia || ({})
    FileView { id: fFuente; path: Quickshell.shellDir + "/../tema/paletas/fuente.json"; printErrors: false }
    readonly property var paisajes: { try { return JSON.parse(fFuente.text()).paisajes } catch (e) { return {} } }
    function si(x) { return x ? "sí" : "no" }

    Grupo {
        titulo: Idioma.t("Tema")
        Fila { aj: p.aj; clave: "paisaje"; titulo: Idioma.t("Tema"); detalle: ((p.paisajes[Tema.paisaje] || {}).lema) ? Idioma.t(p.paisajes[Tema.paisaje].lema) : "" }
        Flow {   // salta de línea si la ventana es angosta: ninguna tarjeta se corta
            id: tarjetas
            x: 14; width: parent.width - 28; spacing: 12; bottomPadding: 12
            readonly property real ancho: Math.max(104, Math.min(140, (width - 4 * 12) / 5))
            Repeater {
                model: ["tierra", "pradera", "bosque", "mar", "montana"]
                MiniPaisaje { required property string modelData; width: tarjetas.ancho
                              datos: p.paisajes[modelData] || {}; elegido: Tema.paisaje === modelData
                              onPulsado: p.hacer(["apariencia", "paisaje", modelData], "paisaje") }
            }
        }
        Fila { aj: p.aj; clave: "diario"; titulo: Idioma.t("Cambia cada día")
            Interruptor { encendido: p.ap.diario !== false; onCambiado: x => p.hacer(["apariencia", "diario", p.si(x)], "diario") } }
        Fila { aj: p.aj; clave: "hora"; titulo: Idioma.t("Los colores siguen la hora")
            Interruptor { encendido: p.ap.sigue_hora !== false; onCambiado: x => p.hacer(["apariencia", "hora", p.si(x)], "hora") } }
        Fila { aj: p.aj; clave: "variante"; titulo: Idioma.t("Acento")
            Segmentado { readonly property var vs: ((p.paisajes[Tema.paisaje] || {}).variantes || [])
                         opciones: [Idioma.t("Original")].concat(vs.map(x => Idioma.t(x.nombre))); actual: Tema.variante
                         onElegido: i => p.hacer(["apariencia", "variante", String(i)], "variante") } }
    }
    Grupo {
        titulo: Idioma.t("Efectos")
        Fila { aj: p.aj; clave: "efectos"; titulo: Idioma.t("Efectos")
               detalle: Tema.reducido ? Idioma.t("En «Ninguno» ahora porque «Movimiento reducido» está activo en Accesibilidad")
                      : Estado.energia.efectos_bajos ? Idioma.t("En «Ninguno» ahora para ahorrar batería (≤ 20 %)")
                      : Idioma.t("Luz y brillos del vidrio; «Ninguno» deja todo opaco")
            Segmentado { readonly property var n: ["fuerte", "equilibrado", "suave", "ninguno"]
                         opciones: [Idioma.t("Fuerte"), Idioma.t("Equilibrado"), Idioma.t("Suave"), Idioma.t("Ninguno")]; actual: Math.max(0, n.indexOf(p.ap.efectos || "fuerte"))
                         onElegido: i => p.hacer(["apariencia", "luz", n[i]], "efectos") } }
        Fila { aj: p.aj; clave: "transparencia"; titulo: Idioma.t("Transparencia")
               detalle: Idioma.t("Ventana activa {activa} %, inactivas {inactiva} %, menús {menus} %, barra lateral {lateral} %, barra y muelle {barra} %. Video, juegos y pantalla completa, opacos", {
                   activa: Math.round(Tema.transparenciaDe("activa")),
                   inactiva: Math.round(Tema.transparencia),
                   menus: Math.round(100 - Tema.alfaElevado * 100),
                   lateral: Math.round(100 - Tema.alfaVidrio * 100),
                   barra: Math.round(100 - Tema.alfaBarra * 100)
               })
            Deslizador { width: 260; tipo: "brillo"; icono: "ventana"; minimo: 0; maximo: 40; paso: 1; conRueda: false
                         valor: Tema.transparencia
                         formato: v => Math.round(v * Tema.papeles.activa / Tema.papeles.inactiva) + " % · " + Math.round(v) + " %"
                         onSoltado: v => p.hacer(["apariencia", "transparencia", String(Math.round(v))], "transparencia") } }
        Fila { aj: p.aj; clave: "profundidad"; titulo: Idioma.t("Fondo vivo")
               detalle: Tema.reducido ? Idioma.t("En pausa porque «Movimiento reducido» está activo en Accesibilidad")
                      : Idioma.t("Orbes de luz y cintas de seda que se mueven muy despacio")
            Interruptor { encendido: p.ap.profundidad !== false; onCambiado: x => p.hacer(["apariencia", "profundidad", p.si(x)], "profundidad") } }
    }
    Grupo {
        titulo: Idioma.t("Centro de control")
        Fila { aj: p.aj; clave: "mosaicos"; titulo: Idioma.t("Botones rápidos")
               detalle: Idioma.t("Toca para mostrar u ocultar (deja al menos uno). El orden se cambia desde el Centro de control en modo editar.") }
        Flow {
            x: 14; width: parent.width - 28; spacing: 6; bottomPadding: 12
            readonly property var visibles: p.ap.mosaicos || ["wifi", "bt", "nm", "luz"]
            Repeater {
                model: [["wifi", "Wi-Fi"], ["bt", "Bluetooth"], ["nm", Idioma.t("No molestar")], ["luz", Idioma.t("Luz nocturna")], ["avion", Idioma.t("Modo avión")],
                        ["vpn", "VPN"], ["microfono", Idioma.t("Micrófono")], ["perfil", Idioma.t("Perfil de energía")], ["despierto", Idioma.t("No dormir")]]
                Chip { required property var modelData
                       readonly property var lista: parent.visibles
                       readonly property bool ultimo: elegido && lista.length <= 1
                       texto: modelData[1]; elegido: lista.indexOf(modelData[0]) >= 0
                       enabled: !ultimo; opacity: ultimo ? 0.65 : 1
                       onPulsado: {
                           const l = elegido ? lista.filter(x => x !== modelData[0]) : lista.concat([modelData[0]])
                           if (l.length) p.hacer(["apariencia", "mosaicos", l.join(",")], "mosaicos")
                       } }
            }
        }
    }
    Grupo {
        Fila { aj: p.aj; clave: "bloqueo"; titulo: Idioma.t("Pantalla de bloqueo")
               detalle: ({ clasico: Idioma.t("Clásico: reloj grande arriba y tarjeta centrada"),
                           espacial: Idioma.t("Espacial: reloj amplio y aireado"),
                           minimo: Idioma.t("Mínimo: reloj discreto y limpio") })[p.ap.bloqueo || "clasico"] || Idioma.t("Estilo del reloj en la pantalla de bloqueo")
            Segmentado { readonly property var n: ["clasico", "espacial", "minimo"]; opciones: [Idioma.t("Clásico"), Idioma.t("Espacial"), Idioma.t("Mínimo")]
                         actual: Math.max(0, n.indexOf(p.ap.bloqueo || "clasico"))
                         onElegido: i => p.hacer(["apariencia", "bloqueo", n[i]], "bloqueo") } }
        Fila { aj: p.aj; clave: "botones"; titulo: Idioma.t("Botones de la barra"); detalle: Idioma.t("Rendimiento, Atajos, Portapapeles y Apagado, a la derecha de la barra")
            Flow { width: Math.min(340, p.width - 60); spacing: 8
                Chip { texto: Idioma.t("Rendimiento"); elegido: (p.ap.botones || {}).rendimiento !== false
                       onPulsado: p.hacer(["apariencia", "boton", "rendimiento", p.si(!elegido)], "botones") }
                Chip { texto: Idioma.t("Atajos"); elegido: (p.ap.botones || {}).atajos !== false
                       onPulsado: p.hacer(["apariencia", "boton", "atajos", p.si(!elegido)], "botones") }
                Chip { texto: Idioma.t("Portapapeles"); elegido: (p.ap.botones || {}).portapapeles !== false
                       onPulsado: p.hacer(["apariencia", "boton", "portapapeles", p.si(!elegido)], "botones") }
                Chip { texto: Idioma.t("Apagado"); elegido: (p.ap.botones || {}).apagado !== false
                       onPulsado: p.hacer(["apariencia", "boton", "apagado", p.si(!elegido)], "botones") } } }
    }
}
