// SPDX-License-Identifier: GPL-3.0-or-later
// Los aparatos Bluetooth, los mismos en el Centro de control, en su panel y en Ajustes (05 §4):
// - los tuyos arriba (primero los conectados) y lo que hay cerca abajo, el más próximo primero;
// - el orden no salta: se rehace cada pocos segundos y nunca con el puntero encima ni a medio vincular;
// - cada intento se ve en su fila («Vinculando…», «Conectando…», con Cancelar) y, si falla, dice por qué y qué hacer;
// - lo que el aparato pregunte sale arriba, en su tarjeta.
import QtQuick
import Quickshell
import qs.comun

Column {
    id: d
    property bool activo: true
    property bool conOlvidar: false
    property bool buscar: true               // busca sola mientras está a la vista
    spacing: 10
    readonly property bool buscando: Vinculos.encendido && Vinculos.adaptador.discovering
    readonly property bool ocupado: Object.keys(Vinculos.fases).length > 0
    // vinculando no se busca: la radio es una sola, y buscar a la vez es la causa más común de que no salga
    Binding { target: Vinculos.adaptador; property: "discovering"; value: d.activo; when: d.buscar && Vinculos.encendido && !d.ocupado }
    onActivoChanged: { Vinculos.mira(d, activo); if (!activo) { todos = false; vistos = ({}) } }
    Component.onCompleted: if (activo) Vinculos.mira(d, true)
    Component.onDestruction: { Vinculos.mira(d, false); if (activo && buscar && buscando) Vinculos.adaptador.discovering = false }

    // ── el orden ──
    property var mios: []
    property var cerca: []
    property int callados: 0                 // cerca, pero sin decir su nombre
    property bool todos: false
    property var vistos: ({})                // dirección → su señal, suavizada, desde que se abrió la lista
    readonly property bool quieto: mirar.hovered || ocupado || !!Vinculos.pedido
    function mirarSenal() {
        const n = Object.assign({}, vistos)
        for (const id in Vinculos.senal) n[id] = n[id] === undefined ? Vinculos.senal[id] : 0.7 * n[id] + 0.3 * Vinculos.senal[id]
        vistos = n
    }
    function deCerca() {
        const otros = Vinculos.aparatos.filter(x => !x.paired && vistos[x.address] !== undefined)
        callados = otros.filter(x => Vinculos.sinNombre(x)).length
        return otros.filter(x => todos || !Vinculos.sinNombre(x))
    }
    function lejos(x) { return Math.round(-vistos[x.address] / 12) }     // por tramos: la señal tiembla y la lista no
    function reordenar() {
        mirarSenal()
        const nombre = (a, b) => Vinculos.nombreDe(a).localeCompare(Vinculos.nombreDe(b))
        mios = Vinculos.aparatos.filter(x => x.paired).sort((a, b) => (b.connected - a.connected) || nombre(a, b))
        cerca = deCerca().sort((a, b) => (Vinculos.sinNombre(a) - Vinculos.sinNombre(b)) || (lejos(a) - lejos(b)) || nombre(a, b))
    }
    // con el puntero encima: lo nuevo entra al final y lo que se fue sale; lo demás no se mueve. Lo recién vinculado sube después
    function sumar() {
        mirarSenal()
        const hay = Vinculos.aparatos, quedan = cerca.filter(x => hay.indexOf(x) >= 0)
        cerca = quedan.concat(deCerca().filter(x => quedan.indexOf(x) < 0))
        mios = mios.filter(x => hay.indexOf(x) >= 0).concat(hay.filter(x => x.paired && mios.indexOf(x) < 0 && quedan.indexOf(x) < 0))
    }
    onTodosChanged: reordenar()
    Timer { interval: 3000; repeat: true; running: d.activo && !d.quieto; triggeredOnStart: true; onTriggered: d.reordenar() }
    readonly property string _hay: Vinculos.aparatos.map(x => x.address + (x.paired ? "+" : "")).join() + Object.keys(Vinculos.senal).join()
    on_HayChanged: if (activo) { if (quieto) sumar(); else reordenar() }

    PedidoBt { width: d.width }
    Texto { visible: Vinculos.falta !== ""; width: d.width; wrapMode: Text.WordWrap; estilo: "meta"; color: Tema.aviso; text: Vinculos.falta }
    Texto { visible: !Vinculos.encendido; width: d.width; wrapMode: Text.WordWrap; estilo: "base"; color: Tema.textoSecundario
            text: Vinculos.adaptador ? Idioma.t("El Bluetooth está apagado.") : Idioma.t("Este equipo no tiene Bluetooth, o está apagado con su tecla.") }

    Column {
        visible: Vinculos.encendido
        width: d.width; spacing: 6
        HoverHandler { id: mirar }
        Texto { visible: d.mios.length > 0; text: Idioma.t("Tus aparatos"); estilo: "meta"; font.weight: 600; color: Tema.textoSecundario; leftPadding: 4 }
        Repeater { model: ScriptModel { values: d.mios }
            FilaBt { required property var modelData; aparato: modelData; width: d.width; conOlvidar: d.conOlvidar } }
        Row {
            topPadding: d.mios.length ? 8 : 0; leftPadding: 4; spacing: 8
            Texto { text: Idioma.t("Cerca"); estilo: "meta"; font.weight: 600; color: Tema.textoSecundario }
            Rectangle {   // buscando: un punto que late, sin moverlo todo
                visible: d.buscando; anchors.verticalCenter: parent.verticalCenter; anchors.verticalCenterOffset: parent.topPadding / 2
                width: 6; height: 6; radius: 3; color: Tema.acento2
                SequentialAnimation on opacity { running: d.buscando && d.activo && !Tema.reducido; loops: Animation.Infinite
                    NumberAnimation { to: 0.25; duration: Tema.tiempo("anillo") / 2 } NumberAnimation { to: 1; duration: Tema.tiempo("anillo") / 2 } }
            }
        }
        Repeater { model: ScriptModel { values: d.cerca }
            FilaBt { required property var modelData; aparato: modelData; width: d.width } }
        Texto { visible: d.cerca.length === 0; width: d.width; wrapMode: Text.WordWrap; estilo: "meta"; color: Tema.textoSecundario; leftPadding: 4
                text: d.buscando ? Idioma.t("Buscando… Pon el aparato en modo de vincular: suele ser dejar pulsado su botón de Bluetooth hasta que parpadee.")
                    : Idioma.t("Nada a la vista.") }
        Boton { visible: d.callados > 0; mini: true; tipo: "secundario"
                 texto: d.todos ? Idioma.t("Ocultar los que no dicen su nombre") : Idioma.n(d.callados, "Ver 1 más que no dice su nombre", "Ver {n} más que no dicen su nombre")
                 onPulsado: d.todos = !d.todos }
    }
}
