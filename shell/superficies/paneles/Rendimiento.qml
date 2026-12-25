// SPDX-License-Identifier: GPL-3.0-or-later
// Panel de Rendimiento (05 §2.3): el perfil de energía (con «Automático» si se eligió a mano), una
// tarjeta con el procesador en el último minuto (gráfica, uso, frecuencia y temperatura) y cada
// núcleo; memoria (y la de intercambio), gráficas, disco, red y batería con su consumo y lo que le
// queda; los programas que más usan la CPU ahora y cuánto lleva encendido el equipo. Lo abre la
// cápsula de rendimiento de la barra; los datos salen de Recursos.
import QtQuick
import Quickshell
import qs.comun
import qs.controles

Column {
    id: p
    spacing: 14
    readonly property var en: Estado.energia || ({})
    function pedir(args) {
        Estado.ordenLuego(args, (ok, msg) => { if (!ok) { perfil._pedido = -1; if (msg) Avisos.propio(msg, "", null, Idioma.t("Rendimiento")) } })
    }
    function gb(b) { return Idioma.num(b / 1073741824, 1) }
    function dec(x) { return Idioma.num(x, 1) }
    function ritmo(b) {   // bytes por segundo, corto
        if (b < 0) return "—"
        if (b >= 1048576) return Idioma.t("{n} MB/s", { n: p.dec(b / 1048576) })
        return Idioma.t("{n} KB/s", { n: Math.round(b / 1024) })
    }
    function duracion(seg) {
        const m = Math.max(0, Math.round(seg / 60)), h = Math.floor(m / 60), d = Math.floor(h / 24)
        if (d > 0) return Idioma.t("{d} d {h} h", { d: d, h: h % 24 })
        if (h > 0) return Idioma.t("{h} h {m} min", { h: h, m: m % 60 })
        return Idioma.t("{m} min", { m: m })
    }
    readonly property string vatios: Recursos.vatios > 0 ? dec(Recursos.vatios) + " W" : ""

    readonly property var filas: {
        const r = Recursos, f = []
        f.push({ n: Idioma.t("Memoria"), v: r.mem, e: r.mem >= 0.9 ? "bajo" : "",
                 t: Idioma.t("{usada} de {total} GB", { usada: p.gb(r.memUsada), total: p.gb(r.memTotal) })
                    + (r.swapUsada > 104857600 ? " · " + Idioma.t("{n} GB de intercambio", { n: p.gb(r.swapUsada) }) : "") })
        if (r.gpu >= 0) f.push({ n: Idioma.t("Gráfica integrada"), v: r.gpu, t: Idioma.pct(Math.round(r.gpu * 100)), e: "" })
        if (r.dedicada !== "")
            f.push({ n: Idioma.t("Gráfica dedicada"), v: r.dedicada === "reposo" ? 0 : Number(r.dedicada) / 100, e: "",
                     t: r.dedicada === "reposo" ? Idioma.t("En reposo") : Idioma.pct(r.dedicada) + (r.tempDedicada >= 0 ? " · " + Math.round(r.tempDedicada) + " °C" : "") })
        if (r.discoUsado >= 0 && r.discoTotal > 0)
            f.push({ n: Idioma.t("Disco"), v: r.discoUsado / r.discoTotal, e: r.discoUsado / r.discoTotal >= 0.9 ? "bajo" : "",
                     t: Idioma.t("{usada} de {total} GB", { usada: Math.round(r.discoUsado / 1073741824), total: Math.round(r.discoTotal / 1073741824) }) })
        if (r.carga >= 0)
            f.push({ n: Idioma.t("Batería"), v: r.carga / 100, e: r.cargando ? "cargando" : r.carga < 20 ? "bajo" : "",
                     t: r.cargando ? Idioma.t("{carga} % · conectada", { carga: r.carga })
                      : p.vatios ? Idioma.t("{carga} % · gasta {vatios}", { carga: r.carga, vatios: p.vatios })
                        + (r.horasQuedan > 0 ? " · " + Idioma.t("quedan {t}", { t: p.duracion(r.horasQuedan * 3600) }) : "")
                      : Idioma.pct(r.carga) })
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

    PerfilEnergia { id: perfil; width: parent.width; onPedir: o => p.pedir(o) }
    Boton { visible: !!p.en.manual; mini: true; tipo: "secundario"; texto: Idioma.t("Volver a automático")
            onPulsado: p.pedir(["energia", "automatico"]) }

    // ── El procesador: el último minuto y cada núcleo ──
    Rectangle {
        width: p.width; height: cpuCol.implicitHeight + 28; radius: 18
        color: Tema.alfa(Tema.tinte, 0.06)
        border.width: 1; border.color: Tema.alfa(Tema.bordeVidrio, 0.16)
        Column {
            id: cpuCol
            x: 14; y: 14; width: parent.width - 28; spacing: 10
            Row {
                width: parent.width; spacing: 8
                Texto { id: cpuPct; text: Idioma.pct(Math.round(Recursos.cpu * 100)); estilo: "titulo_panel"; tabular: true; color: Tema.textoVivo }
                Texto {
                    anchors.baseline: cpuPct.baseline
                    width: parent.width - cpuPct.width - 8; elide: Text.ElideRight
                    text: [Idioma.t("Procesador")].concat(Recursos.ghz > 0 ? [Idioma.t("{n} GHz", { n: p.dec(Recursos.ghz) })] : [],
                                                       Recursos.temp >= 0 ? [Math.round(Recursos.temp) + " °C"] : []).join(" · ")
                    estilo: "meta"; color: Recursos.temp >= 90 ? Tema.aviso : Tema.textoSecundario
                }
            }
            Grafica { width: parent.width; height: 56; valores: Recursos.historia }
            Row {   // cada núcleo: una barrita que crece desde abajo
                visible: Recursos.nucleos.length > 1
                width: parent.width; height: 22
                spacing: Recursos.nucleos.length > 24 ? 2 : 3
                readonly property real ancho: (width - spacing * (Recursos.nucleos.length - 1)) / Math.max(1, Recursos.nucleos.length)
                Repeater {
                    model: Recursos.nucleos.length      // por número: con la lista, cada lectura los creaba todos de nuevo
                    Rectangle {
                        id: nucleo
                        required property int index
                        readonly property real uso: Recursos.nucleos[index] || 0
                        width: parent.ancho; height: parent.height; radius: Math.min(3, width / 2)
                        color: Tema.alfa(Tema.tinte, 0.08)
                        Rectangle {
                            anchors.bottom: parent.bottom; width: parent.width; radius: parent.radius
                            height: Math.max(2, Math.round(parent.height * nucleo.uso))
                            gradient: Gradient {
                                GradientStop { position: 0; color: nucleo.uso > 0.85 ? Tema.aviso : Tema.acento2 }
                                GradientStop { position: 1; color: Tema.acento }
                            }
                        }
                    }
                }
            }
        }
    }

    Repeater {
        model: p.filas.length      // por número: con la lista, cada lectura las creaba de nuevo y su barrido no paraba nunca
        Column {
            id: fila
            required property int index
            readonly property var dato: p.filas[index] || ({ n: "", t: "", v: 0, e: "" })
            width: p.width; spacing: 4
            Row {
                width: parent.width
                Texto { text: fila.dato.n; estilo: "meta"; color: Tema.texto; width: parent.width - v.implicitWidth }
                Texto { id: v; text: fila.dato.t; estilo: "meta"; color: Tema.textoSecundario; tabular: true }
            }
            BarraDatos { width: parent.width; barre: false; desliza: false; valor: fila.dato.v; estado: fila.dato.e; Component.onCompleted: barrer() }   // al abrir
        }
    }

    Row {   // la red, ahora
        visible: Recursos.bajada >= 0
        width: p.width; spacing: 6
        Texto { text: Idioma.t("Red"); estilo: "meta"; color: Tema.texto; width: parent.width - redT.implicitWidth - 6 }
        Texto { id: redT; text: "↓ " + p.ritmo(Recursos.bajada) + "   ↑ " + p.ritmo(Recursos.subida); estilo: "meta"; tabular: true; color: Tema.textoSecundario }
    }

    Column {
        id: usan
        // cada lectura trae de 0 a 5: el hueco no se encoge, o el panel entero cambiaría de alto cada 2 s
        readonly property int hay: Recursos.procesos.length
        property int filas: 0
        onHayChanged: filas = Math.max(filas, hay)
        Component.onCompleted: filas = Math.max(filas, hay)
        visible: filas > 0
        width: parent.width; spacing: 6
        Texto { text: Idioma.t("Lo que más usa ahora"); estilo: "meta"; font.weight: 600; color: Tema.textoFuerte }
        Repeater {
            model: usan.filas
            Row {
                id: uno
                required property int index
                readonly property var dato: Recursos.procesos[index] || null
                width: p.width
                Texto { text: uno.dato ? uno.dato.nombre : ""; estilo: "meta"; color: Tema.texto; elide: Text.ElideRight; width: parent.width - u.implicitWidth - 8 }
                Texto { id: u; text: uno.dato ? Idioma.pct(Idioma.num(uno.dato.cpu, uno.dato.cpu < 9.95 ? 1 : 0)) : ""; estilo: "meta"; tabular: true; color: Tema.textoSecundario }
            }
        }
    }

    Item {
        width: p.width; height: 34
        Texto {
            visible: Recursos.encendido > 0
            anchors.verticalCenter: parent.verticalCenter
            text: Idioma.t("Encendido desde hace {t}", { t: p.duracion(Recursos.encendido) })
            estilo: "meta"; color: Tema.textoTenue
        }
        BotonBarraPanel { anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; icono: "ajustes"; onPulsado: Estado.abrirAjustes("energia") }
    }
}
