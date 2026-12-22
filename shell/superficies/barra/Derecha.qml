// SPDX-License-Identifier: GPL-3.0-or-later
// Derecha de la barra (05 §2.3), en orden: micrófono, cámara y pantalla compartida, bandeja, «Más», la distribución
// del teclado (si no es la principal), rendimiento, cápsula de estado, modo juegos (si está activo), portapapeles, atajos, campana y apagado. Cuánto se ve lo
// dice «nivel», según lo que quepa junto a la isla (05 §2.5); lo que no, va en «Más», nunca se pierde.
// La campana lleva el número de avisos llegados desde la última vez que se abrió el centro.
import QtQuick
import qs.comun

Row {
    id: d
    property var ventana
    property int nivel: 0
    spacing: 4
    readonly property var detalle: Medidas.derecha[nivel]
    readonly property var _botones: (Estado.ajustes.apariencia || {}).botones || ({})
    readonly property bool conPortapapeles: _botones.portapapeles !== false
    readonly property bool conAtajos: _botones.atajos !== false
    readonly property bool conApagado: _botones.apagado !== false
    // ¿hay algo que mandar a «Más» en ese nivel?
    function hayMas(x) {
        return bandeja.activas.length > x.bandeja || bandeja.activas.length < bandeja.total
            || (!x.botones && (conPortapapeles || conAtajos)) || (!x.rendimiento && Recursos.enBarra) || (!x.apagado && conApagado)
    }
    readonly property var anchos: Medidas.derecha.map(x => {
        const w = [priv.meta, bandeja.ancho(x.bandeja), hayMas(x) ? 26 : 0, Teclado.otra ? teclas.width : 0,
                   !Recursos.enBarra || !x.rendimiento ? 0 : x.rendimiento === 2 ? rend.anchoCompleto : rend.anchoCorto,
                   estado.ancho(x), Estado.modoJuegos.activo ? 30 : 0, x.botones && conPortapapeles ? 30 : 0,
                   x.botones && conAtajos ? 30 : 0, 30, x.apagado && conApagado ? 30 : 0].filter(n => n > 0)
        return w.reduce((a, b) => a + b, 0) + spacing * (w.length - 1)
    })

    Privacidad { id: priv; anchors.verticalCenter: parent.verticalCenter }
    Bandeja { id: bandeja; anchors.verticalCenter: parent.verticalCenter; ventana: d.ventana; maximo: d.detalle.bandeja }
    Item {   // «Más»: las apps de la bandeja y las funciones que no caben, por su nombre
        id: mas
        visible: d.hayMas(d.detalle)
        width: 26; height: 28
        anchors.verticalCenter: parent.verticalCenter
        activeFocusOnTab: visible
        function abrir() {
            bandeja.abrirMas(mas, () => [
                !d.detalle.rendimiento && Recursos.enBarra ? { texto: Idioma.t("Rendimiento"), icono: "pulso", hacer: () => Estado.alternarPanel("rendimiento") } : null,
                !d.detalle.botones && d.conPortapapeles ? { texto: Idioma.t("Portapapeles"), icono: "copiar", hacer: () => Estado.alternarPanel("portapapeles") } : null,
                !d.detalle.botones && d.conAtajos ? { texto: Idioma.t("Panel de Atajos"), icono: "teclado", hacer: () => Estado.atajo("panel-atajos") } : null,
                !d.detalle.apagado && d.conApagado ? { texto: Idioma.t("Menú de apagado"), icono: "apagado", hacer: () => Estado.atajo("apagado") } : null].filter(x => x))
        }
        Keys.onReturnPressed: abrir()
        Keys.onSpacePressed: abrir()
        AnilloFoco { mostrar: mas.activeFocus }
        Toque { pulsado: zm.pressed; hundir: 0.94 }
        Rectangle { anchors.fill: parent; radius: 13; color: Tema.alfa(Tema.tinte, zm.containsMouse ? 0.12 : 0)
                    Behavior on color { MovColor { clave: "hover" } } }
        Icono { anchors.centerIn: parent; nombre: "desplegar"; lado: 14 }
        MouseArea { id: zm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: mas.abrir() }
    }
    Item {   // con varias distribuciones, cuál está puesta si no es la primera; un clic pasa a la siguiente
        id: teclas
        visible: Teclado.otra
        width: Medidas.chicas(Teclado.codigo) + 18; height: 26
        anchors.verticalCenter: parent.verticalCenter
        activeFocusOnTab: visible
        Keys.onReturnPressed: Teclado.alternar()
        Keys.onSpacePressed: Teclado.alternar()
        AnilloFoco { mostrar: teclas.activeFocus }
        Toque { pulsado: zd.pressed; hundir: 0.94 }
        Rectangle { anchors.fill: parent; radius: height / 2; color: Tema.alfa(Tema.tinte, zd.containsMouse ? 0.16 : 0.08)
                    Behavior on color { MovColor { clave: "hover" } } }
        Texto { anchors.centerIn: parent; text: Teclado.codigo; estilo: "meta"; font.weight: 600; color: Tema.texto }
        MouseArea { id: zd; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: Teclado.alternar() }
    }
    CapsulaRendimiento { id: rend; visible: Recursos.enBarra && d.detalle.rendimiento > 0; anchors.verticalCenter: parent.verticalCenter
                         corta: d.detalle.rendimiento < 2
                         Marca { clave: "rendimiento"; pantalla: d.ventana ? d.ventana.modelData.name : "" } }
    CapsulaEstado { id: estado; anchors.verticalCenter: parent.verticalCenter; detalle: d.detalle; pantalla: d.ventana ? d.ventana.modelData.name : ""
                    Marca { clave: "estado"; pantalla: d.ventana ? d.ventana.modelData.name : "" } }
    // en modo juegos, un mando: su panel deja volver a modo trabajo
    BotonBarra { visible: !!Estado.modoJuegos.activo
                 anchors.verticalCenter: parent.verticalCenter; icono: "mando"; onPulsado: Estado.alternarPanel("juegos") }
    BotonBarra { visible: d.conPortapapeles && d.detalle.botones
                 anchors.verticalCenter: parent.verticalCenter; icono: "copiar"; onPulsado: Estado.alternarPanel("portapapeles") }
    BotonBarra { visible: d.conAtajos && d.detalle.botones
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
    BotonBarra { visible: d.conApagado && d.detalle.apagado
                 anchors.verticalCenter: parent.verticalCenter; icono: "apagado"; onPulsado: Estado.atajo("apagado") }
}
