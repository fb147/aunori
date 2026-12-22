// SPDX-License-Identifier: GPL-3.0-or-later
// Un aparato Bluetooth de la lista (05 §4): qué es, cómo está, qué se está haciendo y su botón. Si el último intento
// falló, dice por qué debajo de su nombre.
import QtQuick
import Quickshell.Bluetooth
import qs.comun

Rectangle {
    id: f
    property var aparato
    property bool conOlvidar: false
    readonly property string fase: Vinculos.fases[aparato.address] || ""
    readonly property string fallo: Vinculos.fallos[aparato.address] || ""
    // también se nota lo que empieza el otro: unos audífonos que se conectan solos al encenderlos
    readonly property bool haciendo: fase !== "" || aparato.state === BluetoothDeviceState.Connecting
    readonly property bool soltando: fase === "desconectar" || fase === "olvidar" || aparato.state === BluetoothDeviceState.Disconnecting
    // angosta (escala grande, texto grande): los botones bajan y el nombre se lee entero
    readonly property bool apilada: width - 40 - botones.width - 24 < Math.min(150, nombre.implicitWidth)
    height: apilada ? textos.height + botones.height + 28 : Math.max(52, textos.height + 18); radius: 14
    color: Tema.alfa(f.haciendo ? Tema.acento : Tema.tinte, aparato.connected ? 0.14 : f.haciendo ? 0.12 : zona.hovered ? 0.09 : 0.04)
    Behavior on color { MovColor { clave: "hover" } }
    HoverHandler { id: zona }

    Icono {
        id: ic; x: 12; y: f.apilada ? 14 : (f.height - height) / 2; nombre: Vinculos.iconoDe(f.aparato); lado: 18
        SequentialAnimation on scale {
            running: f.haciendo && !Tema.reducido; loops: Animation.Infinite
            NumberAnimation { to: 1.10; duration: Tema.tiempo("anillo") / 2; easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
            NumberAnimation { to: 1.0; duration: Tema.tiempo("anillo") / 2; easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
            onRunningChanged: if (!running) ic.scale = 1
        }
    }
    Column {
        id: textos
        x: 40; y: f.apilada ? 10 : (f.height - height) / 2
        width: f.width - 40 - (f.apilada ? 12 : botones.width + 24)
        Texto { id: nombre; width: parent.width; elide: Text.ElideRight; text: Vinculos.nombreDe(f.aparato)
                estilo: "control"; font.weight: f.aparato.connected ? 700 : 500; color: Tema.textoFuerte }
        Texto { width: parent.width; wrapMode: Text.WordWrap; estilo: "meta"
                color: f.haciendo && !f.soltando ? Tema.acento2 : f.fallo ? Tema.aviso : Tema.textoSecundario
                text: f.fase === "vincular" ? Idioma.t("Vinculando…") : f.fase === "olvidar" ? Idioma.t("Olvidando…") : f.soltando ? Idioma.t("Desconectando…")
                    : f.haciendo ? Idioma.t("Conectando…") : f.fallo ? f.fallo
                    : f.aparato.connected ? (f.aparato.batteryAvailable ? Idioma.t("Conectado · {n} %", { n: Math.round(f.aparato.battery * 100) }) : Idioma.t("Conectado"))
                    : f.aparato.paired ? Idioma.t("Vinculado") : Vinculos.tipoDe(f.aparato)
                visible: text !== "" }
    }
    Row {
        id: botones
        anchors { right: parent.right; rightMargin: 10; bottom: parent.bottom; bottomMargin: f.apilada ? 10 : (f.height - height) / 2 }
        spacing: 6
        Boton { mini: true; tipo: "secundario"; texto: Idioma.t("Olvidar"); visible: (f.conOlvidar || f.fallo !== "") && f.aparato.paired && !f.haciendo
                onPulsado: Vinculos.olvidar(f.aparato) }
        Boton {
            mini: true; tipo: f.aparato.connected || f.haciendo ? "secundario" : "principal"; enabled: !f.soltando
            texto: f.haciendo && !f.soltando ? Idioma.t("Cancelar") : f.aparato.connected ? Idioma.t("Desconectar") : f.aparato.paired ? Idioma.t("Conectar") : Idioma.t("Vincular")
            onPulsado: f.haciendo ? Vinculos.cancelar(f.aparato) : f.aparato.connected ? Vinculos.desconectar(f.aparato)
                     : f.aparato.paired ? Vinculos.conectar(f.aparato) : Vinculos.vincular(f.aparato)
        }
    }
}
