// SPDX-License-Identifier: GPL-3.0-or-later
// Biblioteca del entorno Juegos: cada tienda con su estado (cuántos juegos, o
// «Instalar» si falta), «Actualizar» para buscar juegos nuevos (también pasa solo cada minuto) y el
// modo juegos de Easy Anti-Cheat. Lo que se instala aparece solo: la tienda en la barra lateral y
// sus juegos en el muelle.
import QtQuick
import Quickshell
import Quickshell.Widgets
import qs.comun
import qs.controles

Column {
    id: b
    property string pantalla
    spacing: 10
    // Steam y Epic siempre; Heroic y Lutris cuando están
    readonly property var lista: Estado.tiendas.filter(t => t.siempre || t.instalada)
    property bool buscando: false
    Connections { target: Estado; function onJuegosChanged() { b.buscando = false } function onTiendasChanged() { b.buscando = false } }
    Timer { running: b.buscando; interval: 15000; onTriggered: b.buscando = false }

    Row {
        width: parent.width; spacing: 10
        Texto {
            width: parent.width - act.width - 10; anchors.verticalCenter: parent.verticalCenter
            wrapMode: Text.WordWrap; estilo: "base"; color: Tema.textoSecundario
            text: b.buscando ? Idioma.t("Buscando juegos…")
                : Estado.juegos.length === 0 ? Idioma.t("Aún no hay juegos: instala alguno desde una tienda y aparece solo en el muelle.")
                : Idioma.n(Estado.juegos.length, "1 juego en el muelle", "{n} juegos en el muelle")
        }
        Boton { id: act; mini: true; tipo: "secundario"; texto: Idioma.t("Actualizar"); icono: "reiniciar"
                onPulsado: { b.buscando = true; Estado.contarJuegos(true) } }
    }

    Repeater {
        model: b.lista
        Item {
            id: fila
            required property var modelData
            width: b.width; height: 44
            ClippingRectangle {
                id: ic
                width: 34; height: 34; radius: 8; color: "transparent"
                anchors.verticalCenter: parent.verticalCenter
                opacity: fila.modelData.instalada ? 1 : 0.45
                IconoImagen { anchors.fill: parent
                            source: Quickshell.iconPath((Estado.entrada(fila.modelData.app) || { icon: fila.modelData.app }).icon, "applications-games") }
            }
            Column {
                anchors { left: ic.right; leftMargin: 12; right: boton.left; rightMargin: 10; verticalCenter: parent.verticalCenter }
                Texto { width: parent.width; elide: Text.ElideRight; text: fila.modelData.nombre; estilo: "control"; font.weight: 600; color: Tema.textoFuerte }
                Texto { width: parent.width; elide: Text.ElideRight; estilo: "meta"; color: Tema.textoSecundario
                        text: !fila.modelData.instalada ? Idioma.t("Sin instalar")
                            : fila.modelData.juegos ? Idioma.n(fila.modelData.juegos, "1 juego", "{n} juegos") : Idioma.t("Sin juegos todavía") }
            }
            Boton {
                id: boton
                anchors { right: parent.right; verticalCenter: parent.verticalCenter }
                mini: true; tipo: fila.modelData.instalada ? "secundario" : "principal"
                texto: fila.modelData.instalada ? Idioma.t("Abrir") : Idioma.t("Instalar")
                icono: fila.modelData.instalada ? "" : "descargar"
                onPulsado: {
                    const t = fila.modelData
                    if (!t.instalada) Estado.ordenes([["juegos", "instalar", t.id]], true)
                    else if ((t.elementos || []).length) Estado.irA(t.elementos[0], b.pantalla)
                    else Estado.abrir(t.lanzar)
                }
            }
        }
    }

    // ── Modo juegos: el núcleo de Easy Anti-Cheat, para Fortnite y compañía ──
    Rectangle { width: b.width; height: 1; color: Tema.alfa(Tema.textoFuerte, 0.12) }
    Item {
        id: modoJuegos
        width: b.width; height: Math.max(modo.implicitHeight, 32)
        readonly property var mj: Estado.modoJuegos || ({})
        Column {
            id: modo
            anchors { left: parent.left; right: cambiar.visible ? cambiar.left : parent.right; rightMargin: cambiar.visible ? 10 : 0; verticalCenter: parent.verticalCenter }
            Texto { width: parent.width; text: Idioma.t("Modo juegos"); estilo: "control"; font.weight: 600; color: Tema.textoFuerte }
            Texto { width: parent.width; wrapMode: Text.WordWrap; estilo: "meta"; color: Tema.textoSecundario
                    text: !modoJuegos.mj.disponible ? Idioma.t("Para Fortnite y los juegos con Easy Anti-Cheat hace falta otro núcleo.")
                        : modoJuegos.mj.activo ? Idioma.t("Activo: los juegos con Easy Anti-Cheat funcionan.") : Idioma.t("Apagado: estás en modo trabajo.") }
        }
        Boton {
            id: cambiar
            visible: !!modoJuegos.mj.disponible || !!modoJuegos.mj.preparable
            anchors { right: parent.right; verticalCenter: parent.verticalCenter }
            mini: true; tipo: "secundario"; texto: modoJuegos.mj.activo ? Idioma.t("Volver…") : modoJuegos.mj.disponible ? Idioma.t("Activar…") : Idioma.t("Preparar…")
            onPulsado: {
                if (!modoJuegos.mj.disponible) { Estado.ordenes([["sis", "preparar", "nucleo-juegos"]], true); return }
                Estado.juegosApp = ""; Estado._cerrarOtros("panel"); Estado.panel = { nombre: "juegos", pantalla: b.pantalla || Estado.pantallaFoco } }
        }
    }
}
