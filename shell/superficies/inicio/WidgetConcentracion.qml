// SPDX-License-Identifier: GPL-3.0-or-later
// Widget Concentración (09 §2.4): un rato de trabajo sin interrupciones y luego un descanso. Usa la cuenta atrás de la
// isla (Cuenta.qml); mientras corre, No molestar si se quiere, que se apaga solo al terminar.
import QtQuick
import qs.comun
import qs.controles

Column {
    id: w
    spacing: 12
    readonly property var ratos: [15, 25, 50]
    property int rato: 1
    property bool callar: true
    readonly property bool corre: !!Cuenta.actual && Cuenta.actual.clase !== ""
    readonly property bool descansa: corre && Cuenta.actual.clase === "descanso"
    readonly property int descanso: ratos[rato] >= 50 ? 10 : 5

    function empezar() { Cuenta.concentrar(ratos[rato], callar) }

    // ── En marcha: lo que falta ──
    Column {
        visible: w.corre
        width: w.width; spacing: 10
        Row {
            spacing: 12
            Texto { text: Cuenta.texto; estilo: "saludo"; tabular: true; color: Tema.textoVivo }
            Texto { anchors.verticalCenter: parent.verticalCenter; text: w.descansa ? Idioma.t("de descanso") : Idioma.t("para terminar"); estilo: "base"; color: Tema.textoSecundario }
        }
        BarraDatos { width: w.width; barre: false; valor: 1 - Cuenta.parte; estado: w.descansa ? "cargando" : "" }
        Flow {
            width: w.width; spacing: 8
            Boton { mini: true; tipo: "secundario"; texto: Idioma.t("+5 min"); onPulsado: Cuenta.mas(300) }
            Boton { mini: true; tipo: "secundario"; texto: w.descansa ? Idioma.t("Terminar el descanso") : Idioma.t("Terminar"); onPulsado: Cuenta.quitar() }
        }
    }
    // ── Terminó: descansar o seguir ──
    Column {
        visible: !w.corre && Cuenta.termino === "concentracion"
        width: w.width; spacing: 10
        Texto { width: w.width; wrapMode: Text.WordWrap; text: Idioma.t("Buen trabajo. Toca descansar un momento."); estilo: "base"; color: Tema.textoFuerte }
        Flow {
            width: w.width; spacing: 8
            Boton { mini: true; texto: Idioma.t("Descansar {n} min", { n: w.descanso }); onPulsado: Cuenta.poner(w.descanso * 60, Idioma.t("Descanso"), "descanso") }
            Boton { mini: true; tipo: "secundario"; texto: Idioma.t("Otra vez"); onPulsado: w.empezar() }
            Boton { mini: true; tipo: "secundario"; texto: Idioma.t("Ya no"); onPulsado: Cuenta.quitar() }
        }
    }
    // ── Para empezar ──
    Column {
        visible: !w.corre && Cuenta.termino !== "concentracion"
        width: w.width; spacing: 12
        Segmentado { width: w.width; opciones: w.ratos.map(x => Idioma.t("{n} min", { n: x })); actual: w.rato; onElegido: i => w.rato = i }
        Item {
            width: w.width; height: 24
            Texto { anchors.verticalCenter: parent.verticalCenter; text: Idioma.t("Sin avisos mientras tanto"); estilo: "control"; color: Tema.texto }
            Interruptor { anchors { right: parent.right; verticalCenter: parent.verticalCenter } encendido: w.callar; onCambiado: x => w.callar = x }
        }
        Boton { texto: Idioma.t("Comenzar"); icono: "reproducir"; onPulsado: w.empezar() }
    }
}
