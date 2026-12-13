// SPDX-License-Identifier: GPL-3.0-or-later
import QtQuick
import QtQuick.Layouts
import qs.comun
import qs.controles

Seccion {
    id: s
    titulo: "Vidrio, luz y movimiento"
    nota: "03 §5–6 · 04 §5.1 y §7.1 · pasa el puntero por el vidrio y pulsa"
    RowLayout {
        Layout.fillWidth: true
        spacing: 16
        Repeater {
            model: [{ n: "anclado", e: false, f: false, a: false }, { n: "elevado y flotante", e: true, f: true, a: false }, { n: "activo", e: true, f: false, a: true }]
            Vidrio {
                id: muestra
                required property var modelData
                Layout.fillWidth: true
                implicitHeight: 110
                elevado: modelData.e; flotante: modelData.f; activo: modelData.a
                Texto { anchors.centerIn: parent; text: muestra.modelData.n; color: Tema.textoSecundario }
            }
        }
    }
    RowLayout {
        Layout.fillWidth: true
        spacing: 16
        // Emergente: cada familia de apertura
        Item {
            Layout.fillWidth: true
            implicitHeight: 190
            Column {
                spacing: 8
                Texto { text: "Abrir un panel"; estilo: "meta"; color: Tema.textoTenue }
                Segmentado { id: fam; opciones: ["barra", "banner", "centrada", "muelle"]; actual: 0; onElegido: i => actual = i }
                Boton { texto: panel.abierto ? "Cerrar" : "Abrir"; mini: true; onPulsado: panel.abierto = !panel.abierto }
            }
            Emergente {
                id: panel
                familia: fam.opciones[fam.actual]
                x: 280; y: 6; width: 230; height: 170
                Vidrio {
                    anchors.fill: parent; elevado: true; flotante: true
                    Column {
                        anchors.centerIn: parent; spacing: 6
                        Icono { anchors.horizontalCenter: parent.horizontalCenter; nombre: "campana"; lado: 28; resplandor: true }
                        Texto { anchors.horizontalCenter: parent.horizontalCenter; text: "Familia: " + panel.familia; color: Tema.textoFuerte }
                    }
                }
            }
        }
        // Partículas
        Item {
            Layout.preferredWidth: 300
            implicitHeight: 190
            Column {
                spacing: 8
                Texto { text: "Partículas"; estilo: "meta"; color: Tema.textoTenue }
                Row {
                    spacing: 8
                    Boton { mini: true; tipo: "peligro"; texto: "Quitar"; onPulsado: chispas.rafaga(150, 150, 26, "quitar") }
                    Boton { mini: true; texto: "Agregar"; onPulsado: chispas.rafaga(150, 150, 14, "agregar") }
                    Boton { mini: true; tipo: "secundario"; texto: "Gesto"; onPulsado: chispas.rafaga(150, 150, 16, "gesto", 1, -0.3) }
                }
            }
            Particulas { id: chispas; anchors.fill: parent }
        }
    }
    EstadoVacio {
        Layout.alignment: Qt.AlignHCenter
        icono: "estrella"
        titulo: "Aún no hay favoritos"
        explica: "Fija aquí lo que más usas para tenerlo a un clic."
        botones: ["Elegir apps", "Ahora no"]
    }
}
