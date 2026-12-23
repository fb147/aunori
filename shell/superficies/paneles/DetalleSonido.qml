// SPDX-License-Identifier: GPL-3.0-or-later
// Por dónde suena y el volumen de cada app (05 §4): el detalle del deslizador de volumen del Centro de control.
import QtQuick
import Quickshell
import qs.comun
import qs.controles

Column {
    id: d
    property bool activo: true
    spacing: 12
    onActivoChanged: if (activo) Sonido.leer()

    Texto { visible: !Sonido.hay; width: d.width; wrapMode: Text.WordWrap; estilo: "base"; color: Tema.textoSecundario
            text: Idioma.t("No hay por dónde sonar. Conecta unos audífonos o una bocina.") }
    Deslizador {
        visible: Sonido.hay; width: d.width; tipo: "volumen"
        conBoton: true; icono: Sonido.mudo ? "silencio" : "volumen"
        valor: Math.min(100, Sonido.volumen)
        onBotonPulsado: Sonido.alternar()
        onCambiado: v => { if (Sonido.audio) Sonido.audio.volume = v / 100 }
        onSoltado: (v, a) => Estado.orden(["sonido", "vol", String(Math.round(v)), "--antes=" + Math.round(a)])
    }
    Column {
        visible: Sonido.salidas.length > 0; width: d.width; spacing: 6
        Texto { text: Idioma.t("Suena por"); estilo: "meta"; font.weight: 700; color: Tema.textoSecundario }
        Repeater { model: Sonido.salidas
            Aparato { required property var modelData; icono: Sonido.iconoDe(modelData.clase); nombre: modelData.nombre
                      elegido: !!Sonido.salida && Sonido.salida.name === modelData.nodo; onPulsado: Sonido.usar("salida", modelData) } }
    }
    Column {
        visible: Sonido.apps.length > 0; width: d.width; spacing: 6
        Texto { text: Idioma.t("Cada app"); estilo: "meta"; font.weight: 700; color: Tema.textoSecundario }
        Repeater {
            model: ScriptModel { values: Sonido.apps; objectProp: "nombre" }
            Deslizador {
                required property var modelData
                readonly property var uno: modelData.nodos[0]
                width: d.width; tipo: "volumen"; titulo: modelData.nombre; imagen: Sonido.imagenDe(modelData.orden)
                valor: uno && uno.audio ? Math.min(100, Math.round(uno.audio.volume * 100)) : 0
                onCambiado: v => Sonido.ponerApp(modelData, v / 100)
            }
        }
    }
    Boton { mini: true; tipo: "secundario"; texto: Idioma.t("Más en Ajustes"); onPulsado: Estado.abrirAjustes("sonido", "salida") }
}
