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

    readonly property var estilosFondo: [
        { id: "seda", nombre: Idioma.t("Seda"), lema: Idioma.t("Cintas trenzadas y polvo de luz") },
        { id: "velo", nombre: Idioma.t("Velo"), lema: Idioma.t("Velos ascendentes de luz y brillos") },
        { id: "flujo", nombre: Idioma.t("Flujo"), lema: Idioma.t("Corrientes diagonales de seda líquida") },
        { id: "bruma", nombre: Idioma.t("Bruma"), lema: Idioma.t("Nebulosa sedosa, hilos y brillos") }
    ]

    Grupo {
        titulo: Idioma.t("Estilo del fondo")
        Fila { aj: p.aj; clave: "estilo_fondo"; titulo: Idioma.t("Estilo del fondo")
               detalle: Idioma.t("Elige primero la forma de luz del fondo y después combina el tema de colores que prefieras") }
        Flow {
            id: tarjetasFondo
            x: 14; width: parent.width - 28; spacing: 12; bottomPadding: 12
            readonly property real ancho: Math.max(110, Math.min(165, (width - 3 * 12) / 4))
            Repeater {
                model: p.estilosFondo
                MiniPaisaje {
                    required property var modelData
                    width: tarjetasFondo.ancho
                    datos: ({ nombre: modelData.nombre, detalle: modelData.lema, dia: (p.paisajes[Tema.paisaje] || {}).dia || {} })
                    estiloFondo: modelData.id
                    climaVista: Tema.clima
                    elegido: Tema.estiloFondo === modelData.id
                    onPulsado: p.hacer(["apariencia", "fondo", modelData.id], "estilo_fondo")
                }
            }
        }
        Fila {
            aj: p.aj; clave: "fondo_imagen"; titulo: Idioma.t("Imagen propia")
            detalle: Tema.fondoImagen
                ? (Tema.estiloFondo === "imagen" ? Idioma.t("Activa: {nombre}", { nombre: Tema.fondoImagen.split("/").pop() })
                                                 : Tema.fondoImagen.split("/").pop())
                : Idioma.t("Sin imagen elegida")
            Row {
                spacing: 8
                Boton { visible: Tema.fondoImagen !== "" && Tema.estiloFondo !== "imagen"
                        texto: Idioma.t("Usar imagen"); tipo: "secundario"; mini: true
                        onPulsado: p.hacer(["apariencia", "fondo", "imagen"], "estilo_fondo") }
                Boton { texto: Idioma.t("Elegir imagen…"); icono: "carpeta"; tipo: "secundario"; mini: true; enabled: !eligeImagen.ocupado
                        onPulsado: { p.ponerError("fondo_imagen", ""); eligeImagen.pedir(["apariencia", "elegir-imagen"]) } }
                Pedido { id: eligeImagen; onRespuesta: (ok, mensaje) => p.ponerError("fondo_imagen", ok ? "" : mensaje) }
                Boton { visible: Tema.fondoImagen !== ""; texto: Idioma.t("Quitar"); tipo: "secundario"; mini: true
                        onPulsado: p.hacer(["apariencia", "imagen", "quitar"], "fondo_imagen") }
            }
        }
        Fila {
            visible: Tema.estiloFondo === "imagen" && Tema.fondoImagen !== ""
            aj: p.aj; clave: "imagen_paleta"; titulo: Idioma.t("Sacar colores de la imagen")
            detalle: Idioma.t("Adapta los acentos, apps y teclado RGB a tu fondo manteniendo modo oscuro")
            Interruptor { encendido: p.ap.imagen_paleta !== false; onCambiado: x => p.hacer(["apariencia", "imagen-paleta", p.si(x)], "imagen_paleta") }
        }
        Fila {
            aj: p.aj; clave: "clima_fondo"; titulo: Idioma.t("Reactividad al clima")
            detalle: Tema.climaFondo === "auto"
                ? (Tema.sesion.clima ? Idioma.t("Sigue el clima real ({clima})", { clima: Clima.nombreDe(Tema.sesion.cielo || Tema.sesion.clima).toLowerCase() })
                                     : Idioma.t("Sigue el clima real cuando hay ubicación configurada"))
                : Tema.climaFondo === "ninguno"
                ? Idioma.t("Desactivada: el fondo se mantiene intacto sin cambios por clima")
                : Idioma.t("Solo luz: más luz con sol; con nubes o lluvia, una bruma vela el cielo")
            Segmentado {
                readonly property var c: ["auto", "ninguno", "despejado", "nublado", "lluvia"]
                opciones: [Idioma.t("Automático"), Idioma.t("Sin reactividad"), Idioma.t("Soleado"), Idioma.t("Nublado"), Idioma.t("Lluvioso")]
                actual: Math.max(0, c.indexOf(Tema.climaFondo))
                onElegido: i => p.hacer(["apariencia", "clima", c[i]], "clima_fondo")
            }
        }
        Fila {
            aj: p.aj; clave: "atmosfera_entorno"; titulo: Idioma.t("Atmósfera por entorno")
            detalle: Idioma.t("El fondo adopta un matiz suave del entorno o elemento activo")
            Interruptor { encendido: p.ap.atmosfera_entorno !== false; onCambiado: x => p.hacer(["apariencia", "atmosfera", p.si(x)], "atmosfera_entorno") }
        }
    }
    Grupo {
        titulo: Idioma.t("Tema")
        Fila { aj: p.aj; clave: "paisaje"; titulo: Idioma.t("Tema"); detalle: ((p.paisajes[Tema.paisaje] || {}).lema) ? Idioma.t(p.paisajes[Tema.paisaje].lema) : "" }
        Flow {   // salta de línea si la ventana es angosta: ninguna tarjeta se corta
            id: tarjetas
            x: 14; width: parent.width - 28; spacing: 12; bottomPadding: 12
            readonly property real ancho: Math.max(110, Math.min(165, (width - 3 * 12) / 4))
            Repeater {
                model: ["tierra", "pradera", "bosque", "mar"]
                MiniPaisaje { required property string modelData; width: tarjetas.ancho
                              datos: p.paisajes[modelData] || {}; paisajeId: modelData; elegido: Tema.paisaje === modelData
                              onPulsado: p.hacer(["apariencia", "paisaje", modelData], "paisaje") }
            }
        }
        Fila {
            aj: p.aj; clave: "ritmo"; titulo: Idioma.t("Cambio automático")
            detalle: Tema.ritmo === "dia"
                ? Idioma.t("Ahora: {tramo} · Mañana fría, día verde, tarde calurosa, atardecer rosa y noche oscura", { tramo: Tema.tramoDia })
                : Tema.ritmo === "hora"
                ? Idioma.t("Cambia de fondo y tema suavemente al empezar cada hora")
                : Idioma.t("Conserva el fondo y el tema que elijas")
            Segmentado {
                readonly property var r: ["manual", "dia", "hora"]
                opciones: [Idioma.t("Manual"), Idioma.t("Ciclo del día"), Idioma.t("Cada hora")]
                actual: Math.max(0, r.indexOf(Tema.ritmo))
                onElegido: i => p.hacer(["apariencia", "ritmo", r[i]], "ritmo")
            }
        }
        Fila { visible: Tema.ritmo === "manual"; aj: p.aj; clave: "diario"; titulo: Idioma.t("Cambia cada día")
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
        // Modo simple (03 §6.7): menos cosas a la vista, sin quitar ninguna
        Fila { aj: p.aj; clave: "simple"; titulo: Idioma.t("Modo simple")
               detalle: Idioma.t("Menos cosas a la vista: la barra resumida, tres widgets en Inicio, el fondo tranquilo y los botones de editar solo al acercarte. No quita nada: el resto está en «Más» y en «Ver todo»")
            Interruptor { encendido: p.ap.simple === true; onCambiado: x => p.hacer(["apariencia", "simple", p.si(x)], "simple") } }
        // Modo lite (03 §6.6): lo mínimo para la gráfica; con batería baja o en Ahorro de batería se pone solo
        Fila { aj: p.aj; clave: "lite"; titulo: Idioma.t("Modo lite")
               detalle: p.ap.lite !== true && Tema.modoLite
                      ? (Estado.energia.efectos_bajos ? Idioma.t("Encendido ahora para ahorrar batería (≤ 20 %)") : Idioma.t("Encendido ahora por el perfil Ahorro de batería"))
                      : Idioma.t("Animaciones de unos pocos cuadros, vidrio ya dibujado y el fondo quieto: lo mínimo para la gráfica, para equipos modestos. Con batería baja o en Ahorro de batería se enciende solo")
            Interruptor { encendido: p.ap.lite === true; onCambiado: x => p.hacer(["apariencia", "lite", p.si(x)], "lite") } }
        Fila { aj: p.aj; clave: "efectos"; titulo: Idioma.t("Efectos")
               detalle: Tema.modoLite ? Idioma.t("Con el Modo lite encendido, solo cambia cuánto se ve a través del vidrio")
                      : Tema.reducido ? Idioma.t("En «Ninguno» ahora porque «Movimiento reducido» está activo en Accesibilidad")
                      : Estado.energia.efectos_bajos ? Idioma.t("En «Ninguno» ahora para ahorrar batería (≤ 20 %)")
                      : Tema.simple && p.ap.efectos !== "ninguno" ? Idioma.t("En «Suave» ahora por el Modo simple")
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
                         formato: v => Idioma.pct(Math.round(v * Tema.papeles.activa / Tema.papeles.inactiva)) + " · " + Idioma.pct(Math.round(v))
                         onSoltado: v => p.hacer(["apariencia", "transparencia", String(Math.round(v))], "transparencia") } }
        Fila { aj: p.aj; clave: "profundidad"; titulo: Idioma.t("Fondo vivo")
               detalle: Tema.reducido ? Idioma.t("En pausa porque «Movimiento reducido» está activo en Accesibilidad")
                      : Tema.simple ? Idioma.t("En pausa por el Modo simple")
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
                        ["vpn", "VPN"], ["microfono", Idioma.t("Micrófono")], ["perfil", Idioma.t("Perfil de energía")], ["despierto", Idioma.t("No dormir")],
                        ["lite", Idioma.t("Modo lite")]]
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
        Fila { aj: p.aj; clave: "bloqueo"; titulo: Idioma.t("Pantalla de bloqueo"); detalle: Idioma.t("Así se verá al bloquear, con tu fondo de ahora") }
        Flow {
            id: bloqueos
            x: 14; width: parent.width - 28; spacing: 12; bottomPadding: 12
            readonly property real ancho: Math.max(150, Math.min(230, (width - 2 * 12) / 3))
            Repeater {
                model: [["clasico", Idioma.t("Clásico"), Idioma.t("El reloj arriba y la tarjeta al centro")],
                        ["espacial", Idioma.t("Espacial"), Idioma.t("Un reloj amplio y la tarjeta abajo, compacta")],
                        ["minimo", Idioma.t("Mínimo"), Idioma.t("Solo la hora; el resto aparece al tocar algo")]]
                MiniBloqueo {
                    required property var modelData
                    width: bloqueos.ancho; forma: modelData[0]; nombre: modelData[1]; detalle: modelData[2]
                    elegido: (p.ap.bloqueo || "clasico") === modelData[0]
                    onPulsado: p.hacer(["apariencia", "bloqueo", modelData[0]], "bloqueo")
                }
            }
        }
        Fila { aj: p.aj; clave: "botones"; titulo: Idioma.t("Botones de la barra"); detalle: Idioma.t("Rendimiento, Atajos, Portapapeles y Apagado, a la derecha de la barra")
            Fluye { maximo: Math.min(560, p.width - 60); spacing: 8
                Chip { texto: Idioma.t("Rendimiento"); elegido: (p.ap.botones || {}).rendimiento !== false
                       onPulsado: p.hacer(["apariencia", "boton", "rendimiento", p.si(!elegido)], "botones") }
                Chip { texto: Idioma.t("Atajos"); elegido: (p.ap.botones || {}).atajos !== false
                       onPulsado: p.hacer(["apariencia", "boton", "atajos", p.si(!elegido)], "botones") }
                Chip { texto: Idioma.t("Portapapeles"); elegido: (p.ap.botones || {}).portapapeles !== false
                       onPulsado: p.hacer(["apariencia", "boton", "portapapeles", p.si(!elegido)], "botones") }
                Chip { texto: Idioma.t("Menú de apagado"); elegido: (p.ap.botones || {}).apagado !== false
                       onPulsado: p.hacer(["apariencia", "boton", "apagado", p.si(!elegido)], "botones") } } }
        Fila { aj: p.aj; clave: "sugerencias"; titulo: Idioma.t("Sugerencias al copiar"); detalle: Idioma.t("Un enlace, una fecha o una dirección: la isla ofrece abrirlo, agendarla o verla en el mapa")
            Interruptor { encendido: p.ap.sugerencias !== false; onCambiado: x => p.hacer(["apariencia", "sugerencias", p.si(x)], "sugerencias") } }
    }
}
