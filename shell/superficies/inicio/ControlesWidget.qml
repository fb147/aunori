// SPDX-License-Identifier: GPL-3.0-or-later
// Controles de un widget en el modo editar (09 §2.2, §2.4): un velo de vidrio con
// contorno de acento cubre el widget y, dentro y al centro, ← (−) → para ordenar y quitar, y el
// tamaño (Automático · Pequeño · Mediano · Grande). Nada se monta sobre los bordes ni sobre otro.
import QtQuick
import qs.comun
import qs.controles

Item {
    id: c
    property string tipo
    property string tam
    property string entorno
    property bool primero
    property bool ultimo
    property Item chispas: null
    readonly property var ciclo: ["", "p", "m", "g"]
    readonly property var nombresTam: ({ "": Idioma.t("Automático"), p: Idioma.t("Pequeño"), m: Idioma.t("Mediano"), g: Idioma.t("Grande") })

    MouseArea { anchors.fill: parent; hoverEnabled: true; acceptedButtons: Qt.AllButtons }   // el widget no responde
    // velo: el widget se ve detrás, apagado; los controles van dentro, nada se monta en los bordes
    Rectangle {
        anchors.fill: parent
        radius: 22
        gradient: Gradient {
            GradientStop { position: 0; color: Tema.alfa(Tema.mezcla(Tema.vidrioElevado, Tema.acento, 0.10), 0.86) }
            GradientStop { position: 1; color: Tema.alfa(Tema.vidrioElevado, 0.90) }
        }
        border.width: 1; border.color: Tema.alfa(Tema.acento, 0.75)
    }
    Column {
        anchors.centerIn: parent
        spacing: 10
        Row {   // ordenar y quitar
            anchors.horizontalCenter: parent.horizontalCenter
            spacing: 10
            BotonRedondo {
                enabled: !c.primero; opacity: enabled ? 1 : 0.35
                icono: "atras"
                onPulsado: Estado.cambiar(["entorno", "widget", c.entorno, "mover", c.tipo, "antes"])
            }
            BotonRedondo {
                icono: "menos"; peligro: true
                onPulsado: {
                    if (c.chispas) { const p = c.mapToItem(c.chispas, c.width / 2, c.height / 2); c.chispas.rafaga(p.x, p.y, 22, "quitar") }
                    Estado.cambiar(["entorno", "widget", c.entorno, "quitar", c.tipo])
                }
            }
            BotonRedondo {
                enabled: !c.ultimo; opacity: enabled ? 1 : 0.35
                icono: "adelante"
                onPulsado: Estado.cambiar(["entorno", "widget", c.entorno, "mover", c.tipo, "despues"])
            }
        }
        Rectangle {   // tamaño: un clic pasa al siguiente
            anchors.horizontalCenter: parent.horizontalCenter
            width: et.implicitWidth + 22; height: 28; radius: 14
            color: zt.containsMouse ? Tema.alfa(Tema.acento, 0.3) : Tema.alfa(Tema.ventana, 0.85)
            Behavior on color { MovColor { clave: "hover" } }
            border.width: 1; border.color: Tema.alfa(zt.containsMouse ? Tema.acento2 : Tema.tinte, zt.containsMouse ? 0.5 : 0.2)
            Behavior on border.color { MovColor { clave: "hover" } }
            scale: zt.pressed ? 0.94 : (zt.containsMouse ? 1.04 : 1)
            Behavior on scale { Mov { clave: zt.pressed ? "pulsar" : "hover" } }
            Row {
                id: et
                anchors.centerIn: parent; spacing: 5
                Icono { nombre: "ajustes"; lado: 12; anchors.verticalCenter: parent.verticalCenter }
                Texto { text: Idioma.t("Tamaño: {tam}", { tam: c.nombresTam[c.tam] || Idioma.t("Automático") }); estilo: "meta"; color: Tema.textoFuerte; anchors.verticalCenter: parent.verticalCenter }
            }
            MouseArea { id: zt; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                        onClicked: Estado.cambiar(["entorno", "widget", c.entorno, "tamaño", c.tipo,
                                                   c.ciclo[(c.ciclo.indexOf(c.tam) + 1) % 4] || "auto"]) }
        }
    }
}
