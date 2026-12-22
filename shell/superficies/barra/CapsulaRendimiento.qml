// SPDX-License-Identifier: GPL-3.0-or-later
// Cápsula de rendimiento (05 §2.3): el perfil de energía con su ícono y, cada uno con su etiqueta,
// CPU (con un decimal por debajo de 10 %), memoria, temperatura y, con la batería descargándose,
// lo que gasta en vatios. Se tiñe de aviso con la CPU muy caliente o al
// tope. Clic: el panel de Rendimiento. Se quita en Ajustes › Apariencia › Botones de la barra.
// Corta (si no cabe junto a la isla, en pantallas angostas): el ícono y la CPU, sin etiqueta.
import QtQuick
import qs.comun

Item {
    id: c
    property bool corta: false
    readonly property real anchoCompleto: fila.implicitWidth + 20
    readonly property real anchoCorto: filaCorta.implicitWidth + 20
    implicitWidth: corta ? anchoCorto : anchoCompleto
    implicitHeight: 30
    activeFocusOnTab: true
    Keys.onReturnPressed: Estado.alternarPanel("rendimiento")
    Keys.onSpacePressed: Estado.alternarPanel("rendimiento")
    AnilloFoco { mostrar: c.activeFocus }

    readonly property string perfil: Estado.energia.perfil || ""
    readonly property bool exigido: Recursos.temp >= 90 || Recursos.cpu >= 0.9
    function dec(x) { return x < 10 ? x.toFixed(1).replace(".", ",") : String(Math.round(x)) }
    // «hueco»: el ancho reservado de cada cifra. Sin él, de «9,8%» a «12%» la cápsula cambiaba de ancho en
    // cada lectura y empujaba lo que tiene a la izquierda
    readonly property var datos: {
        const r = Recursos, d = [{ e: "CPU", v: dec(r.cpu * 100) + "%", hueco: "0,0%" }, { e: "RAM", v: Math.round(r.mem * 100) + "%", hueco: "00%" }]
        if (r.temp >= 0) d.push({ e: "", v: Math.round(r.temp) + "°C", hueco: "00°C", alerta: r.temp >= 90 })
        if (c.vatios !== "") d.push({ e: "", v: c.vatios, hueco: "0,0 W" })
        return d
    }
    readonly property string vatios: Recursos.vatios > 0 ? (Recursos.vatios < 10 ? Recursos.vatios.toFixed(1).replace(".", ",") : Math.round(Recursos.vatios)) + " W" : ""

    Toque { id: toque; pulsado: zona.pressed }   // el toque de Aunori: se hunde y sube con un rebote medido (04 §1.8)
    Rectangle {
        anchors.fill: parent; radius: height / 2
        color: c.exigido ? Tema.alfa(Tema.aviso, zona.containsMouse ? 0.24 : 0.16) : Tema.alfa(Tema.tinte, zona.containsMouse ? 0.14 : 0.06)
        Behavior on color { MovColor { clave: "hover" } }
    }
    Row {
        id: filaCorta
        visible: c.corta
        anchors.centerIn: parent
        spacing: 6
        Icono { anchors.verticalCenter: parent.verticalCenter; lado: 16
                nombre: ({ ahorro: "hoja", rendimiento: "rayo", juego: "mando" })[c.perfil] || "pulso"
                color: c.exigido ? Tema.aviso : "transparent" }
        Texto { width: Math.max(implicitWidth, Medidas.chicas(c.datos[0].hueco)); horizontalAlignment: Text.AlignRight
                text: c.datos[0].v; estilo: "meta"; tabular: true; color: Tema.texto; anchors.verticalCenter: parent.verticalCenter }
    }
    Row {
        id: fila
        visible: !c.corta
        anchors.centerIn: parent
        spacing: 8
        Icono { anchors.verticalCenter: parent.verticalCenter; lado: 16
                nombre: ({ ahorro: "hoja", rendimiento: "rayo", juego: "mando" })[c.perfil] || "pulso"
                color: c.exigido ? Tema.aviso : "transparent" }
        Repeater {
            model: c.datos
            Row {
                required property var modelData
                anchors.verticalCenter: parent.verticalCenter; spacing: 3
                Texto { visible: modelData.e !== ""; text: modelData.e; estilo: "meta"; font.weight: 600; color: Tema.textoSecundario
                        anchors.verticalCenter: parent.verticalCenter }
                Texto { width: Math.max(implicitWidth, Medidas.chicas(modelData.hueco)); horizontalAlignment: Text.AlignRight
                        text: modelData.v; estilo: "meta"; tabular: true; color: modelData.alerta ? Tema.aviso : Tema.texto
                        anchors.verticalCenter: parent.verticalCenter }
            }
        }
    }
    MouseArea {
        id: zona
        anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
        onClicked: Estado.alternarPanel("rendimiento")
    }
}
