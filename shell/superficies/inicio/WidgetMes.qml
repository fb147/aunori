// SPDX-License-Identifier: GPL-3.0-or-later
// Widget Mes (09 §2.4): el mes a la vista, con un punto por cada cosa del día (sin la rutina diaria). Un clic en un día
// abre el calendario ahí.
import QtQuick
import qs.comun
import qs.controles

Column {
    id: c
    property var elemento: null          // en el Inicio de un elemento: solo lo suyo
    spacing: 8
    property date hoy: new Date()
    property int corrido: 0              // meses desde este
    readonly property date base: new Date(hoy.getFullYear(), hoy.getMonth() + corrido, 1)
    onVisibleChanged: if (visible) { hoy = new Date(); corrido = 0 }
    readonly property bool _cambio: { const m = Tema.minuto; const d = new Date(); if (!Fechas.mismo(d, hoy)) hoy = d; return m >= 0 }   // a medianoche, otro día

    Item {
        width: c.width; height: 26
        Texto { anchors.verticalCenter: parent.verticalCenter; text: Idioma.mesAnio(c.base); estilo: "control"; font.weight: 700; color: Tema.textoFuerte }
        Row {
            anchors { right: parent.right; verticalCenter: parent.verticalCenter }
            spacing: 4
            Boton { visible: c.corrido !== 0; mini: true; tipo: "secundario"; texto: Idioma.t("Hoy"); onPulsado: c.corrido = 0; anchors.verticalCenter: parent.verticalCenter }
            BotonIcono { icono: "atras"; lado: 26; onPulsado: c.corrido-- }
            BotonIcono { icono: "adelante"; lado: 26; onPulsado: c.corrido++ }
        }
    }
    Grid {
        id: rejilla
        columns: 7
        readonly property real celda: c.width / 7
        Repeater {
            model: Fechas.iniciales
            Texto { required property string modelData; width: rejilla.celda; horizontalAlignment: Text.AlignHCenter; bottomPadding: 2
                    text: modelData; estilo: "meta"; color: Tema.textoTenue }
        }
        Repeater {
            model: Fechas.delMes(c.base, true)
            Rectangle {
                id: dia
                required property var modelData
                readonly property bool esHoy: Fechas.mismo(modelData, c.hoy)
                readonly property bool fuera: modelData.getMonth() !== c.base.getMonth()
                readonly property var cosas: Fechas.marcadas(modelData).filter(x => !c.elemento || x.elemento === c.elemento.id)
                width: rejilla.celda; height: 34; radius: 10
                Toque { pulsado: z.pressed; hundir: 0.93 }
                color: z.containsMouse && !esHoy ? Tema.alfa(Tema.tinte, 0.10) : "transparent"
                Behavior on color { MovColor { clave: "hover" } }
                Loader { active: dia.esHoy; anchors.horizontalCenter: parent.horizontalCenter; y: 1      // solo el de hoy: es un degradado curvo
                         sourceComponent: Relleno { width: 24; height: 24; radio: 12; desde: Tema.acento; hasta: Tema.acento2 } }
                Texto { anchors.horizontalCenter: parent.horizontalCenter; y: 4; text: dia.modelData.getDate(); tabular: true
                        estilo: "meta"; font.weight: dia.esHoy ? 700 : 500
                        color: dia.esHoy ? Tema.sobreAcento : dia.fuera ? Tema.textoTenue : Tema.textoFuerte }
                Row {
                    anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: 3 }
                    spacing: 3; opacity: dia.fuera ? 0.4 : 1
                    Repeater {
                        model: dia.cosas.slice(0, 3)
                        Rectangle { required property var modelData; width: 4; height: 4; radius: 2; color: modelData.color ? Tema.elemento(modelData.color) : Tema.acento2 }
                    }
                }
                MouseArea { id: z; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                            onClicked: { Fechas.abrir = dia.modelData; Estado.abrirPanel("calendario") } }
            }
        }
    }
}
