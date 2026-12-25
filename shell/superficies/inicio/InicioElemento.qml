// SPDX-License-Identifier: GPL-3.0-or-later
// Inicio de un elemento: en un escritorio vacío de su grupo, la portada de esa materia,
// proyecto o colección. Lo singular frente a lo general del Inicio del entorno: su promedio, sus
// exámenes con fecha, sus entregas y sus carpetas (los widgets de «inicio_elemento» de la plantilla).
import QtQuick
import qs.comun
import qs.controles
import "../../comun/encaje.js" as Calculo

Item {
    id: v
    property var elemento: null
    property int entorno: 1
    property string pantalla
    property int escritorio: 1
    property int llegada: 0
    readonly property var modelo: Estado.modelo(Estado.entorno(entorno).plantilla)
    readonly property bool conRumbo: !!Rumbo.deProyecto(elemento)      // solo con Aunori web conectada (12 §11.3)
    readonly property var widgets: ((modelo.inicio_elemento || []).length ? modelo.inicio_elemento : ["entregas", "carpetas"]).filter(x => x !== "rumbo" || conRumbo)
    readonly property alias marco: col

    Flickable {
        id: hoja
        anchors.fill: parent
        contentWidth: width
        // como Inicio: si no cabe, sube y se achica un poco (hasta 85 %) antes de desplazarse
        readonly property bool apretado: col.height + height * 0.07 + 52 > height
        readonly property real ajuste: Math.max(0.85, Math.min(1, (height - 16 - 52) / Math.max(1, col.height)))
        contentHeight: col.y + col.height * col.scale + 52
        interactive: contentHeight > height + 1
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        layer.enabled: mascara.activa   // si no cabe, el borde se desvanece en vez de cortar (MascaraBordes)
        layer.effect: Desvanece { maskSource: mascara }
        Rueda {}

        Column {
            id: col
            anchors.horizontalCenter: parent.horizontalCenter
            y: hoja.apretado ? 16 : Math.max(28, v.height * 0.07)
            transformOrigin: Item.Top
            scale: hoja.ajuste
            width: rejilla.ancho
            readonly property var rejilla: Calculo.rejilla(parent.width - 160, Tema.ancho(342), 16, v.widgets.map(() => "m"))
            spacing: 22

            Pieza {
                orden: 0; llegada: v.llegada; width: col.width
                Row {
                    spacing: 16
                    Rectangle {
                        id: cara
                        width: 56; height: 56; radius: 18
                        readonly property color b: Tema.elemento(v.elemento ? v.elemento.color : "")
                        gradient: Gradient {
                            GradientStop { position: 0; color: Tema.mezcla(cara.b, Tema.blanco, 0.30 * Tema.luz) }
                            GradientStop { position: 1; color: Tema.mezcla(cara.b, Tema.fondo, 0.30) }
                        }
                        border.width: 1; border.color: Tema.alfa(Tema.blanco, 0.28)
                        Rectangle {
                            x: 12; y: 1; width: parent.width - 24; height: 1
                            gradient: Gradient { orientation: Gradient.Horizontal
                                GradientStop { position: 0; color: "transparent" }
                                GradientStop { position: 0.5; color: Tema.alfa(Tema.especular, 0.45 * Tema.luz) }
                                GradientStop { position: 1; color: "transparent" } }
                        }
                        Texto { anchors.centerIn: parent; text: v.elemento ? v.elemento.sigla : ""; estilo: "control"; font.weight: 700; color: Tema.blanco }
                    }
                    Column {
                        anchors.verticalCenter: parent.verticalCenter
                        spacing: 4
                        Texto { text: v.elemento ? v.elemento.nombre : ""; estilo: "saludo"; color: Tema.textoVivo }
                        Texto { text: Idioma.t("{entorno} · Inicio de {elemento} · lo que abras aquí va a su escritorio 1",
                                               { entorno: Estado.entorno(v.entorno).nombre, elemento: Idioma.t(v.modelo.elemento || "elemento") })
                                estilo: "base"; color: Tema.textoFuerte }
                    }
                }
            }
            Encaje {
                width: col.width
                Repeater {
                    model: v.widgets
                    Pieza {
                        required property string modelData
                        required property int index
                        lugar: index
                        orden: 1 + index; llegada: v.llegada
                        width: col.rejilla.m; height: w.height
                        Widget { id: w; width: parent.width; tipo: modelData; entorno: v.entorno; pantalla: v.pantalla
                                 elemento: v.elemento; llegada: v.llegada }
                    }
                }
            }
        }
    }
    MascaraBordes { id: mascara; hoja: hoja; anchors.fill: hoja }
}
