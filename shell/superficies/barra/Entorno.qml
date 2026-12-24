// SPDX-License-Identifier: GPL-3.0-or-later
// Selector de entorno (05 §2.1, 06 §6.1): ícono y nombre del entorno de esta pantalla con ▾.
// Clic: la lista de entornos (el selector, que nace de aquí). Rueda del ratón: el anterior o el siguiente; deslizar en el touchpad: abre la lista.
import QtQuick
import qs.comun

Item {
    id: s
    Timer { id: pausaRueda; interval: 350 }
    property int entorno: 1
    property int _entAntes: -1
    onEntornoChanged: {
        const prev = _entAntes; _entAntes = entorno
        if (prev > 0 && prev !== entorno) ondaE.lanzar(18, height / 2)
    }
    property string pantalla
    property var detalle: Medidas.izquierda[0]   // sin lugar, solo su ícono (05 §2.5)
    readonly property var datos: Estado.entorno(entorno)
    activeFocusOnTab: true
    Keys.onReturnPressed: { toque.tocar(); ondaE.lanzar(); Estado._cerrarOtros("selector"); Estado.selector = pantalla }
    Keys.onSpacePressed: { toque.tocar(); ondaE.lanzar(); Estado._cerrarOtros("selector"); Estado.selector = pantalla }
    AnilloFoco { mostrar: s.activeFocus }
    implicitWidth: Medidas.entorno(datos.nombre, detalle)
    implicitHeight: 30
    Toque { id: toque; pulsado: zona.pressed }   // el toque de Aunori: se hunde y sube con un rebote medido (04 §1.8)

    function paso(d) {
        const l = Estado.activos
        if (l.length < 2) return
        let i = l.findIndex(x => x.numero === s.entorno)
        i = (i + d + l.length) % l.length
        Estado.orden(["entorno", "entrar", l[i].id])
    }

    Rectangle {
        anchors.fill: parent
        radius: height / 2
        color: Tema.alfa(Tema.tinte, zona.containsMouse || Estado.selector === s.pantalla ? 0.12 : 0)
        Behavior on color { MovColor { clave: "hover" } }
    }
    Row {
        id: fila
        anchors.centerIn: parent
        spacing: 6
        Icono { nombre: s.datos.icono || "casa"; lado: 16; anchors.verticalCenter: parent.verticalCenter }
        Texto { visible: s.detalle.nombre; width: Math.min(Medidas.nombreMaximo, implicitWidth); elide: Text.ElideRight
                text: s.datos.nombre; estilo: "control"; color: Tema.textoFuerte; anchors.verticalCenter: parent.verticalCenter }
        Texto { text: "▾"; estilo: "meta"; color: Tema.textoSecundario; anchors.verticalCenter: parent.verticalCenter
                rotation: Estado.selector === s.pantalla ? 180 : 0
                Behavior on rotation { Mov { clave: "paneles"; curvaNombre: "entra" } } }
    }
    Onda { id: ondaE; radio: s.height / 2; color: Tema.brilloFin; fuerza: 0.22 }
    MouseArea {
        id: zona; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
        onClicked: ev => { ondaE.lanzar(ev.x, ev.y); const abierto = Estado.selector === s.pantalla && !Estado.porHover; Estado.porHover = false; if (!abierto) Estado._cerrarOtros("selector"); Estado.selector = abierto ? "" : s.pantalla }
        onContainsMouseChanged: Estado.hoverBarra("entornos", containsMouse, s.pantalla)
        // la rueda del ratón cambia de entorno; el deslizar del touchpad (pixelDelta) va al gesto de la barra
        onWheel: ev => { if (ev.pixelDelta.y !== 0) { ev.accepted = false; return }
                         const n = muescas.contar(ev.angleDelta.y)
                         if (!n || pausaRueda.running) return      // un cambio de entorno a la vez
                         pausaRueda.start(); s.paso(n > 0 ? -1 : 1) }
        Muescas { id: muescas }
    }
}
