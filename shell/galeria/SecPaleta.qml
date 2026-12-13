// SPDX-License-Identifier: GPL-3.0-or-later
import QtQuick
import QtQuick.Layouts
import qs.comun

Seccion {
    titulo: "Paleta, letra e íconos"
    nota: "03 §3.1, §3.5, §4 y §9.1 · lo que hay en Tema.qml ahora mismo"
    Flow {
        Layout.fillWidth: true
        spacing: 6
        Repeater {
            model: ["fondo", "ventana", "boton", "botonHover", "encabezado", "bordeSutil", "vidrio", "vidrioElevado", "velo", "isla",
                    "texto", "textoSecundario", "textoTenue", "acento", "acentoHover", "acentoPulsado", "acento2",
                    "enlace", "visitado", "exito", "aviso", "error", "brilloFin", "tinte"]
            Column {
                required property string modelData
                spacing: 3
                Rectangle { width: 56; height: 30; radius: 9; color: Tema[modelData]; border.width: 1; border.color: Tema.alfa(Tema.tinte, 0.12) }
                Texto { text: modelData; estilo: "tecla"; color: Tema.textoTenue; width: 56; elide: Text.ElideRight }
            }
        }
    }
    Flow {
        Layout.fillWidth: true
        spacing: 6
        Repeater {
            model: Object.keys(Tema.indice.elementos || {})
            Rectangle {
                required property string modelData
                width: 40; height: 40; radius: 12
                gradient: Gradient {
                    orientation: Gradient.Vertical
                    GradientStop { position: 0; color: Tema.mezcla(Tema.elemento(modelData), Tema.blanco, 0.22) }
                    GradientStop { position: 1; color: Tema.mezcla(Tema.elemento(modelData), Tema.sombra, 0.22) }
                }
                Texto { anchors.centerIn: parent; text: modelData.slice(0, 2); font.weight: 700; color: Tema.blanco }
            }
        }
    }
    Flow {
        Layout.fillWidth: true
        spacing: 14
        Repeater {
            model: ["mas", "menos", "cerrar", "hecho", "buscar", "ajustes", "casa", "carpeta", "campana", "calendario",
                    "wifi", "bluetooth", "volumen", "brillo", "bateria", "luna", "estrella", "basura"]
            Icono { required property string modelData; nombre: modelData; lado: 24 }
        }
    }
    Column {
        spacing: 2
        Texto { text: "12:47"; estilo: "reloj_bloqueo"; tabular: true; color: Tema.textoVivo }
        Texto { text: "Buenas tardes"; estilo: "saludo"; color: Tema.textoFuerte }
        Texto { text: "Título de panel"; estilo: "titulo_panel"; color: Tema.textoFuerte }
        Texto { text: "Texto base: el color cambia con el día."; estilo: "base" }
        Texto { text: "Metadatos · hace 5 min"; estilo: "meta"; color: Tema.textoSecundario }
    }
}
