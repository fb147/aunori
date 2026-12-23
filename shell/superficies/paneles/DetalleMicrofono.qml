// SPDX-License-Identifier: GPL-3.0-or-later
// El micrófono y quién lo usa (05 §2.3 y §4): encenderlo o silenciarlo, ver en vivo si te oye, qué tan fuerte,
// con cuál, y qué apps usan ahora el micrófono, la cámara o la pantalla. Es el panel que abre el indicador de
// la barra y el detalle del mosaico del Centro de control.
import QtQuick
import qs.comun
import qs.controles

Column {
    id: d
    property bool conTitulo: false
    property bool activo: true
    spacing: 12
    onActivoChanged: if (activo) Sonido.leer()
    Component.onCompleted: if (activo) Sonido.leer()

    Texto { visible: d.conTitulo; text: Idioma.t("Micrófono"); estilo: "titulo_panel"; color: Tema.textoFuerte }
    Item {
        width: d.width; height: Math.max(cual.implicitHeight, 26)
        Column {
            id: cual
            anchors.verticalCenter: parent.verticalCenter; width: parent.width - 54; spacing: 1
            Texto { width: parent.width; elide: Text.ElideRight; estilo: "control"; font.weight: 600; color: Tema.textoFuerte
                    text: Microfono.hay ? Sonido.nombreDe(Microfono.entrada) : Idioma.t("Sin micrófono") }
            Texto { width: parent.width; wrapMode: Text.WordWrap; estilo: "meta"; color: Tema.textoSecundario
                    text: !Microfono.hay ? Idioma.t("Conecta uno o revisa que no esté apagado con su tecla.")
                        : Microfono.mudo ? Idioma.t("Silenciado: ninguna app te oye") : Idioma.t("Encendido: habla y mira si se mueve") }
        }
        Interruptor { visible: Microfono.hay; anchors { right: parent.right; verticalCenter: parent.verticalCenter }
                      encendido: Microfono.hay && !Microfono.mudo; onCambiado: x => Estado.orden(["sonido", "microfono", x ? "no" : "sí"]) }
    }
    Vumetro { width: d.width; nodo: Microfono.entrada; activo: d.activo && Microfono.hay && !Microfono.mudo; opacity: Microfono.mudo ? 0.4 : 1 }
    Deslizador {
        visible: Microfono.hay; width: d.width; tipo: "volumen"; maximo: 150
        conBoton: true; icono: Microfono.mudo ? "microfono-mudo" : "microfono"
        valor: Math.min(150, Microfono.volumen)
        onBotonPulsado: Microfono.alternar()
        onCambiado: v => { if (Microfono.audio) Microfono.audio.volume = v / 100 }
        onSoltado: (v, a) => Estado.orden(["sonido", "vol-entrada", String(Math.round(v)), "--antes=" + Math.round(a)])
    }
    Column {
        visible: Sonido.entradas.length > 1; width: d.width; spacing: 6
        Texto { text: Idioma.t("Escuchar con"); estilo: "meta"; font.weight: 700; color: Tema.textoSecundario }
        Repeater { model: Sonido.entradas
            Aparato { required property var modelData; icono: Sonido.iconoDe(modelData.clase); nombre: modelData.nombre
                      elegido: !!Microfono.entrada && Microfono.entrada.name === modelData.nodo; onPulsado: Sonido.usar("entrada", modelData) } }
    }

    // ── Quién lo usa ── una fila por app, con todo lo que tiene abierto
    readonly property var quienes: {
        const v = []
        const poner = (l, que) => l.forEach(a => { const ya = v.find(x => x.nombre === a.nombre && x.espera === a.espera); if (ya) ya.que.push(que); else v.push({ nombre: a.nombre, orden: a.orden, espera: a.espera, que: [que] }) })
        poner(Microfono.usos, Idioma.t("Micrófono")); poner(Microfono.camaras, Idioma.t("Cámara")); poner(Microfono.comparten, Idioma.t("Pantalla"))
        return v
    }
    Column {
        width: d.width; spacing: 6
        Texto { text: Idioma.t("Lo están usando"); estilo: "meta"; font.weight: 700; color: Tema.textoSecundario }
        Repeater { model: d.quienes
            Aparato { required property var modelData; conMarca: false; nombre: modelData.nombre
                      icono: modelData.espera ? "microfono" : ""; imagen: modelData.espera ? "" : Sonido.imagenDe(modelData.orden)
                      detalle: modelData.espera ? Idioma.t("Espera su nombre; lo que oye no sale del equipo") : modelData.que.join(" · ")
                      pulsable: modelData.espera || !!Sonido.ventanaDe(modelData.orden)
                      onPulsado: if (modelData.espera) Estado.abrirAjustes("asistente"); else Sonido.irA(modelData.orden) } }
        Texto { visible: d.quienes.length === 0; text: Idioma.t("Nadie usa el micrófono, la cámara ni la pantalla."); width: d.width; wrapMode: Text.WordWrap; estilo: "base"; color: Tema.textoSecundario }
    }
    Boton { mini: true; tipo: "secundario"; texto: Idioma.t("Más en Ajustes"); onPulsado: Estado.abrirAjustes("sonido", "entrada") }
}
