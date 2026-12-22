// SPDX-License-Identifier: GPL-3.0-or-later
// Ícono de sistema (03 §9.1). En degradado (brillo_fin → acento2 → acento), ya escrito en
// ~/.cache/aunori/iconos/<paisaje>-<variante>/ por tema/generar_iconos.py: cero efectos en vivo.
// «color» lo pinta de un solo color (sobre un botón principal o en un estado).
import QtQuick
import QtQuick.Effects
import Quickshell
import Quickshell.Io

Item {
    id: i
    property string nombre
    property real lado: 24
    property color color: "transparent"
    property bool resplandor: false        // íconos de caja y el (+): 5 px de acento a 0.35 × luz
    readonly property bool plano: color.a > 0
    implicitWidth: lado; implicitHeight: lado

    readonly property string _dir: (Quickshell.env("XDG_CACHE_HOME") || Quickshell.env("HOME") + "/.cache")
                                   + "/aunori/" + (Tema.vez % 2 ? "./" : "") + "iconos/" + Tema.paisaje + "-" + Tema.variante    // otra ruta al mismo sitio: Qt recuerda la que falló
    // un solo color: el SVG original con su trazo y relleno cambiados (sin máscaras ni efectos en
    // vivo); cada archivo se lee una vez y se guarda en Tema.svgs
    readonly property string _guardado: i.plano && i.nombre ? (Tema.svgs[i.nombre] || "") : ""
    FileView {
        id: crudo
        path: i.plano && i.nombre && !i._guardado ? Quickshell.shellDir + "/iconos/" + i.nombre + ".svg" : ""
        blockLoading: true
        onLoaded: Tema.svgs[i.nombre] = text()
    }
    readonly property string _svg: i._guardado || crudo.text()
    function _hex(c) { return "#" + [c.r, c.g, c.b].map(v => Math.round(v * 255).toString(16).padStart(2, "0")).join("") }
    Image {
        id: img
        anchors.fill: parent
        source: !i.nombre ? "" : i.plano
                ? "data:image/svg+xml;utf8," + encodeURIComponent(i._svg.replace(/(stroke|fill)="currentColor"/g, '$1="' + i._hex(i.color) + '"'))
                : "file://" + i._dir + "/" + i.nombre + ".svg"
        sourceSize: Qt.size(i.lado * 2, i.lado * 2)
        smooth: true
        opacity: i.plano ? i.color.a : 1
        visible: !(i.resplandor && Tema.conEfectos && !i.plano)
    }
    Loader {   // resplandor: solo existe en los íconos que lo llevan
        anchors.fill: img
        active: !i.plano && i.resplandor && Tema.conEfectos
        sourceComponent: MultiEffect {
            source: img
            shadowEnabled: true
            shadowColor: Tema.alfa(Tema.acento, 0.35 * Tema.luz)
            shadowBlur: 0.3
            shadowVerticalOffset: 0
            shadowHorizontalOffset: 0
        }
    }
}
