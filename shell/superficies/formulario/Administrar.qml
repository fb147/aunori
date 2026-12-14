// SPDX-License-Identifier: GPL-3.0-or-later
// Administrar entornos (06 §6.3): todos, también los pausados y archivados, con entrar, editar,
// pausar o reactivar, archivar y borrar (borrar pide confirmar y nombra lo que se va).
// Ajustes › Entornos usará esta misma lista.
import QtQuick
import qs.comun
import qs.controles

Column {
    id: f
    property var pedido
    signal listo()
    signal pedir(var otro)                  // abrir otro formulario (editar, borrar) en su lugar
    spacing: 12

    readonly property var estados: ({ activo: Idioma.t("Activo"), pausado: Idioma.t("En pausa"), archivado: Idioma.t("Archivado") })
    function cuantosTexto(n, plantilla) {
        if (plantilla === "juegos") return Estado.juegosInstalados === 0 ? Idioma.t("sin juegos") : Idioma.n(Estado.juegosInstalados, "1 juego", "{n} juegos")
        if (plantilla === "escuela") return n === 0 ? Idioma.t("sin materias") : Idioma.n(n, "1 materia", "{n} materias")
        if (plantilla === "trabajo") return n === 0 ? Idioma.t("sin proyectos") : Idioma.n(n, "1 proyecto", "{n} proyectos")
        if (plantilla === "medios") return n === 0 ? Idioma.t("sin colecciones") : Idioma.n(n, "1 colección", "{n} colecciones")
        return n === 0 ? Idioma.t("sin elementos") : Idioma.n(n, "1 elemento", "{n} elementos")
    }

    Texto { text: Idioma.t("Entornos"); estilo: "titulo_panel"; color: Tema.textoFuerte }
    Texto { text: Idioma.t("En pausa o archivado, un entorno sale del selector; sus carpetas siguen donde están.")
            estilo: "meta"; color: Tema.textoSecundario; width: 640; wrapMode: Text.WordWrap }

    Repeater {
        model: Estado.entornos
        Item {
            id: fila
            required property var modelData
            readonly property bool vivo: modelData.estado === "activo"
            readonly property bool unicoActivo: vivo && Estado.activos.length < 2
            readonly property var suyos: Estado.elementosDe(modelData.numero)
            width: 640; height: 58
            Rectangle { anchors.fill: parent; radius: 16; color: Tema.alfa(Tema.tinte, 0.06) }
            Rectangle {
                id: cara
                x: 10; width: 38; height: 38; radius: 12
                anchors.verticalCenter: parent.verticalCenter
                opacity: fila.vivo ? 1 : 0.55
                readonly property color c: Tema.elemento(fila.modelData.color)
                gradient: Gradient {
                    GradientStop { position: 0; color: Tema.mezcla(cara.c, Tema.blanco, 0.30 * Tema.luz) }
                    GradientStop { position: 1; color: Tema.mezcla(cara.c, Tema.fondo, 0.25) }
                }
                Icono { anchors.centerIn: parent; nombre: fila.modelData.icono || "casa"; lado: 18; color: Tema.blanco }
            }
            Column {
                anchors { left: cara.right; leftMargin: 12; right: btns.left; rightMargin: 12; verticalCenter: parent.verticalCenter }
                Texto { width: parent.width; elide: Text.ElideRight; text: fila.modelData.nombre; estilo: "control"; font.weight: 600; color: Tema.textoFuerte }
                Texto { width: parent.width; elide: Text.ElideRight
                        text: Idioma.t("{estado} · {cuantos}", { estado: f.estados[fila.modelData.estado], cuantos: f.cuantosTexto(fila.suyos.length, fila.modelData.plantilla) })
                        estilo: "meta"; color: Tema.textoSecundario }
            }
            Row {
                id: btns
                anchors { right: parent.right; rightMargin: 10; verticalCenter: parent.verticalCenter }
                spacing: 6
                Boton { visible: fila.vivo; texto: Idioma.t("Entrar"); mini: true
                        onPulsado: { Estado.orden(["entorno", "entrar", fila.modelData.id]); f.listo() } }
                Boton { texto: Idioma.t("Editar"); mini: true; tipo: "secundario"
                        onPulsado: f.pedir({ tipo: "editar-entorno", id: fila.modelData.id }) }
                Boton { texto: fila.vivo ? Idioma.t("Pausar") : Idioma.t("Reactivar"); mini: true; tipo: "secundario"
                        enabled: !fila.unicoActivo
                        onPulsado: Estado.ordenes([["entorno", fila.vivo ? "pausar" : "desarchivar", fila.modelData.id]], true) }
                Boton { visible: fila.modelData.estado !== "archivado"; texto: Idioma.t("Archivar"); mini: true; tipo: "secundario"
                        enabled: !fila.unicoActivo
                        onPulsado: Estado.ordenes([["entorno", "archivar", fila.modelData.id]], true) }
                Boton { texto: Idioma.t("Borrar…"); mini: true; tipo: "peligro"
                        onPulsado: f.pedir({ tipo: "borrar-entorno", id: fila.modelData.id }) }
            }
        }
    }

    Row {
        spacing: 10
        Boton { texto: Idioma.t("Entorno nuevo…"); icono: "mas"; onPulsado: f.pedir({ tipo: "entorno" }) }
        Boton { texto: Idioma.t("Cerrar"); tipo: "secundario"; onPulsado: f.listo() }
    }
}
