// SPDX-License-Identifier: GPL-3.0-or-later
// Derecha de la barra (05 §2.3), en orden: micrófono/cámara en uso, bandeja, rendimiento, cápsula de estado, modo juegos (si está activo), portapapeles, atajos, campana y apagado.
// La campana lleva el número de avisos llegados desde la última vez que se abrió el centro.
import QtQuick
import qs.comun

Row {
    id: d
    property var ventana
    property real espacio: 0
    spacing: 4
    // lo que mide todo lo demás: si con la cápsula completa no cabe junto a la isla, va corta
    // (se suma sin la cápsula: restarla de implicitWidth hacía un ciclo con su propio ancho)
    readonly property real otros: {
        let w = 0, n = 0
        for (const c of children) if (c !== rend && c.visible && c.width > 0) { w += c.width; n++ }
        return w + Math.max(0, n - 1) * spacing
    }

    Privacidad { anchors.verticalCenter: parent.verticalCenter }
    Bandeja { anchors.verticalCenter: parent.verticalCenter; ventana: d.ventana }
    CapsulaRendimiento { id: rend; visible: Recursos.enBarra; anchors.verticalCenter: parent.verticalCenter
                         corta: d.espacio > 0 && d.otros + anchoCompleto + d.spacing > d.espacio
                         Marca { clave: "rendimiento"; pantalla: d.ventana ? d.ventana.modelData.name : "" } }
    CapsulaEstado { anchors.verticalCenter: parent.verticalCenter
                    Marca { clave: "estado"; pantalla: d.ventana ? d.ventana.modelData.name : "" } }
    // en modo juegos, un mando: su panel deja volver a modo trabajo
    BotonBarra { visible: !!Estado.modoJuegos.activo
                 anchors.verticalCenter: parent.verticalCenter; icono: "mando"; onPulsado: Estado.alternarPanel("juegos") }
    BotonBarra { visible: ((Estado.ajustes.apariencia || {}).botones || {}).portapapeles !== false
                 anchors.verticalCenter: parent.verticalCenter; icono: "copiar"; onPulsado: Estado.alternarPanel("portapapeles") }
    BotonBarra { visible: ((Estado.ajustes.apariencia || {}).botones || {}).atajos !== false
                 anchors.verticalCenter: parent.verticalCenter; icono: "teclado"; onPulsado: Estado.atajo("panel-atajos")
                 Marca { clave: "atajos"; pantalla: d.ventana ? d.ventana.modelData.name : "" } }
    Item {
        width: campana.width; height: campana.height
        anchors.verticalCenter: parent.verticalCenter
        BotonBarra { id: campana; icono: Avisos.noMolestar ? "luna" : "campana"; onPulsado: Estado.alternarPanel("avisos") }
        Rectangle {   // globo con los no leídos
            opacity: Avisos.noLeidos > 0 ? 1 : 0
            visible: opacity > 0.01
            scale: Avisos.noLeidos > 0 ? 1 : 0.4
            Behavior on opacity { Mov { clave: "hover" } }
            Behavior on scale { Mov { clave: "paneles"; curvaNombre: "entra" } }
            x: campana.width - width + 3; y: -2
            width: Math.max(16, n.implicitWidth + 8); height: 16; radius: 8
            gradient: Gradient { orientation: Gradient.Horizontal
                GradientStop { position: 0; color: Tema.acento } GradientStop { position: 1; color: Tema.acento2 } }
            Texto { id: n; anchors.centerIn: parent; text: Avisos.noLeidos > 9 ? "9+" : Avisos.noLeidos
                    estilo: "tecla"; font.weight: 700; color: Tema.sobreAcento; tabular: true }
        }
    }
    BotonBarra { visible: ((Estado.ajustes.apariencia || {}).botones || {}).apagado !== false
                 anchors.verticalCenter: parent.verticalCenter; icono: "apagado"; onPulsado: Estado.atajo("apagado") }
}
