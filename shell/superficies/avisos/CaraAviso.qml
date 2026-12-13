// SPDX-License-Identifier: GPL-3.0-or-later
// La cara de un recordatorio: la ficha del elemento (su color y su sigla, como en su Inicio) con una
// insignia de su entorno (su color y su ícono, como en el selector de entornos). Se reconoce de dónde
// viene sin leer. Sin elemento: una ficha de acento con un calendario.
import QtQuick
import qs.comun

Item {
    id: c
    property var elemento: null
    property var entorno: null
    property real lado: 36
    implicitWidth: lado; implicitHeight: lado
    readonly property color tono: elemento ? Tema.elemento(elemento.color) : Tema.acento

    Rectangle {
        id: ficha
        anchors.fill: parent; radius: Math.round(c.lado * 0.32)
        gradient: Gradient {
            GradientStop { position: 0; color: Tema.mezcla(c.tono, Tema.blanco, 0.30 * Tema.luz) }
            GradientStop { position: 1; color: Tema.mezcla(c.tono, Tema.fondo, 0.25) }
        }
        border.width: 1; border.color: Tema.alfa(Tema.blanco, 0.28)
        Rectangle {   // filo de luz arriba
            x: ficha.radius; y: 1; width: parent.width - 2 * ficha.radius; height: 1
            gradient: Gradient { orientation: Gradient.Horizontal
                GradientStop { position: 0; color: "transparent" }
                GradientStop { position: 0.5; color: Tema.alfa(Tema.especular, 0.45 * Tema.luz) }
                GradientStop { position: 1; color: "transparent" } }
        }
        // la sigla cabe siempre: se achica antes que cortarse (también con texto grande en Accesibilidad)
        Texto {
            visible: !!c.elemento
            anchors.centerIn: parent; width: parent.width - 6; height: parent.height - 6
            horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
            text: c.elemento ? (c.elemento.sigla || c.elemento.nombre.slice(0, 3)) : ""
            estilo: "meta"; font.weight: 800; color: Tema.blanco
            fontSizeMode: Text.Fit; minimumPointSize: 5
        }
        Icono { visible: !c.elemento; anchors.centerIn: parent; nombre: "calendario"; lado: Math.round(c.lado * 0.5); color: Tema.blanco }
    }

    Rectangle {   // la insignia del entorno, en la esquina
        id: insignia
        visible: !!c.entorno
        readonly property color t: c.entorno ? Tema.elemento(c.entorno.color) : Tema.acento
        width: Math.round(c.lado * 0.5); height: width; radius: width / 2
        x: c.lado - width * 0.7; y: c.lado - height * 0.7
        gradient: Gradient {
            GradientStop { position: 0; color: Tema.mezcla(insignia.t, Tema.blanco, 0.30 * Tema.luz) }
            GradientStop { position: 1; color: Tema.mezcla(insignia.t, Tema.fondo, 0.25) }
        }
        border.width: 1.5; border.color: Tema.alfa(Tema.blanco, 0.55)
        Icono { anchors.centerIn: parent; nombre: c.entorno ? (c.entorno.icono || "casa") : "casa"; lado: Math.round(parent.width * 0.6); color: Tema.blanco }
    }
}
