// SPDX-License-Identifier: GPL-3.0-or-later
// Panel de Rendimiento (05 §2.3): el perfil de energía (con «Automático» si se eligió a mano), el
// uso de CPU, memoria, gráficas y batería con su consumo, y los programas que más usan la CPU
// ahora. Lo abre la cápsula de rendimiento de la barra; los datos salen de Recursos.
import QtQuick
import Quickshell
import qs.comun
import qs.controles

Column {
    id: p
    spacing: 14
    readonly property var en: Estado.energia || ({})
    readonly property var perfiles: ["ahorro", "equilibrado", "rendimiento"]
    property int _pedido: -1
    readonly property int actual: _pedido >= 0 ? _pedido : en.perfil === "juego" ? 3 : Math.max(0, perfiles.indexOf(en.perfil || "equilibrado"))
    Connections { target: Estado; function onEnergiaChanged() { p._pedido = -1 } }
    function pedir(args) {
        Estado.ordenLuego(args, (ok, msg) => { if (!ok) { p._pedido = -1; if (msg) Avisos.propio(msg, "", null, Idioma.t("Rendimiento")) } })
    }
    function gb(b) { return (b / 1073741824).toFixed(1).replace(".", ",") }
    readonly property string vatios: Recursos.vatios > 0 ? Recursos.vatios.toFixed(1).replace(".", ",") + " W" : ""

    readonly property var filas: {
        const r = Recursos, f = []
        f.push({ n: Idioma.t("Procesador"), v: r.cpu, t: Math.round(r.cpu * 100) + " %" + (r.temp >= 0 ? " · " + Math.round(r.temp) + " °C" : ""), e: r.temp >= 90 ? "bajo" : "" })
        f.push({ n: Idioma.t("Memoria"), v: r.mem, t: Idioma.t("{usada} de {total} GB", { usada: p.gb(r.memUsada), total: p.gb(r.memTotal) }), e: r.mem >= 0.9 ? "bajo" : "" })
        if (r.gpu >= 0) f.push({ n: Idioma.t("Gráfica integrada"), v: r.gpu, t: Math.round(r.gpu * 100) + " %", e: "" })
        if (r.dedicada !== "")
            f.push({ n: Idioma.t("Gráfica dedicada"), v: r.dedicada === "reposo" ? 0 : Number(r.dedicada) / 100, e: "",
                     t: r.dedicada === "reposo" ? Idioma.t("En reposo") : r.dedicada + " %" + (r.tempDedicada >= 0 ? " · " + Math.round(r.tempDedicada) + " °C" : "") })
        if (r.carga >= 0)
            f.push({ n: Idioma.t("Batería"), v: r.carga / 100, e: r.cargando ? "cargando" : r.carga < 20 ? "bajo" : "",
                     t: r.cargando ? Idioma.t("{carga} % · conectada", { carga: r.carga })
                      : p.vatios ? Idioma.t("{carga} % · gasta {vatios}", { carga: r.carga, vatios: p.vatios })
                      : r.carga + " %" })
        return f
    }

    Row {
        spacing: 12
        Rectangle {
            width: 44; height: 44; radius: 14
            gradient: Gradient { GradientStop { position: 0; color: Tema.alfa(Tema.acento, 0.55) } GradientStop { position: 1; color: Tema.alfa(Tema.acento2, 0.45) } }
            Icono { anchors.centerIn: parent; nombre: "pulso"; lado: 22; color: Tema.sobreAcento }
        }
        Column {
            anchors.verticalCenter: parent.verticalCenter
            Texto { text: Idioma.t("Rendimiento"); estilo: "titulo_panel"; color: Tema.textoFuerte }
            Texto { text: p.en.texto || Idioma.t("Perfil de energía"); estilo: "meta"; color: Tema.textoSecundario
                    width: p.width - 56; elide: Text.ElideRight }
        }
    }

    Segmentado {
        width: parent.width
        opciones: p.en.perfil === "juego" ? [Idioma.t("Ahorro"), Idioma.t("Equilibrado"), Idioma.t("Rendimiento"), Idioma.t("Juego")] : [Idioma.t("Ahorro"), Idioma.t("Equilibrado"), Idioma.t("Rendimiento")]
        actual: p.actual
        onElegido: i => { if (i < 3) { p._pedido = i; p.pedir(["energia", "perfil", p.perfiles[i]]) } }   // «Juego» lo pone el árbitro
    }
    Boton { visible: !!p.en.manual; mini: true; tipo: "secundario"; texto: Idioma.t("Volver a automático")
            onPulsado: p.pedir(["energia", "automatico"]) }

    Repeater {
        model: p.filas
        Column {
            required property var modelData
            width: p.width; spacing: 4
            Row {
                width: parent.width
                Texto { text: modelData.n; estilo: "meta"; color: Tema.texto; width: parent.width - v.implicitWidth }
                Texto { id: v; text: modelData.t; estilo: "meta"; color: Tema.textoSecundario; tabular: true }
            }
            BarraDatos { width: parent.width; valor: modelData.v; estado: modelData.e }
        }
    }

    Column {
        visible: Recursos.procesos.length > 0
        width: parent.width; spacing: 6
        Texto { text: Idioma.t("Lo que más usa ahora"); estilo: "meta"; font.weight: 600; color: Tema.textoFuerte }
        Repeater {
            model: Recursos.procesos
            Row {
                required property var modelData
                width: p.width
                Texto { text: modelData.nombre; estilo: "meta"; color: Tema.texto; elide: Text.ElideRight; width: parent.width - u.implicitWidth - 8 }
                Texto { id: u; text: (Math.round(modelData.cpu * 10) / 10).toString().replace(".", ",") + " %"; estilo: "meta"; tabular: true; color: Tema.textoSecundario }
            }
        }
    }

    Row {
        anchors.right: parent.right; spacing: 6
        BotonBarraPanel { icono: "ajustes"; onPulsado: Estado.abrirAjustes("energia") }
    }
}
