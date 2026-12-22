// SPDX-License-Identifier: GPL-3.0-or-later
// Lo que pregunta un aparato al vincularse (05 §4), encima de la lista: confirmar que el número es el mismo en los
// dos, escribir en él el código que se muestra (con las teclas que ya llegaron), escribir aquí el suyo, o dar permiso.
import QtQuick
import qs.comun

Rectangle {
    id: p
    property var pedido: Vinculos.pedido
    property var visto: null                // lo último que se preguntó: al irse, la tarjeta se cierra con su texto puesto
    onPedidoChanged: { if (pedido && (!visto || visto.pide !== pedido.pide)) { codigo.texto = ""; if (escribe(pedido)) codigo.enfocar() } if (pedido) visto = pedido }
    function escribe(x) { return !!x && (x.clase === "pin" || x.clase === "clave") }
    function manda() { if (codigo.texto.trim() !== "") Vinculos.responder(codigo.texto) }
    readonly property string clase: visto ? visto.clase : ""
    radius: 16; clip: true
    height: pedido ? cont.implicitHeight + 28 : 0
    visible: height > 0
    color: Tema.mezcla(Tema.vidrioElevado, Tema.acento, 0.10)
    border.width: 1; border.color: Tema.alfa(Tema.acento2, 0.45)
    Behavior on height { Mov { clave: "paneles"; curvaNombre: "entra" } }

    Column {
        id: cont
        x: 14; y: 14; width: parent.width - 28; spacing: 10
        Texto { width: parent.width; wrapMode: Text.WordWrap; estilo: "control"; font.weight: 700; color: Tema.textoFuerte
                text: !p.visto ? "" : p.clase === "servicio" ? Idioma.t("«{nombre}» quiere conectarse", { nombre: p.visto.nombre })
                    : p.visto.propio ? Idioma.t("Vincular «{nombre}»", { nombre: p.visto.nombre }) : Idioma.t("«{nombre}» quiere vincularse", { nombre: p.visto.nombre }) }
        Texto { width: parent.width; wrapMode: Text.WordWrap; estilo: "base"; color: Tema.texto
                text: p.clase === "confirmar" ? Idioma.t("¿Ves este mismo número en su pantalla?")
                    : p.clase === "mostrar" ? Idioma.t("Escribe este código en él y pulsa Intro.")
                    : p.clase === "pin" ? Idioma.t("Escribe su código. Suele venir en su manual; prueba con 0000 o 1234.")
                    : p.clase === "clave" ? Idioma.t("Escribe el número que muestra.")
                    : Idioma.t("Acepta solo si lo pediste tú.") }
        Row {   // el número, grande: se compara de un vistazo; al escribirlo en el otro, cada tecla que llega se enciende
            id: cifras
            visible: !!p.visto && p.visto.codigo !== "" && (p.clase === "confirmar" || p.clase === "mostrar")
            anchors.horizontalCenter: parent.horizontalCenter
            readonly property string numero: p.visto ? p.visto.codigo : ""
            spacing: 6
            Repeater {
                model: cifras.numero.length
                Item {
                    id: cifra
                    required property int index
                    readonly property bool puesta: p.clase === "mostrar" && !!p.visto && index < p.visto.escritas
                    width: 34 + (index === 2 && cifras.numero.length === 6 ? 10 : 0); height: 44    // de tres en tres, como lo muestran los teléfonos
                    Rectangle {
                        width: 34; height: 44; radius: 11
                        color: Tema.alfa(cifra.puesta ? Tema.acento : Tema.tinte, cifra.puesta ? 0.30 : 0.10)
                        Behavior on color { MovColor { clave: "hover" } }
                        Texto { anchors.centerIn: parent; text: cifras.numero.charAt(cifra.index); estilo: "titulo_panel"; tabular: true; color: Tema.textoFuerte }
                    }
                }
            }
        }
        Campo { id: codigo; visible: p.escribe(p.visto); width: parent.width; pista: Idioma.t("Código")
                onAceptado: p.manda(); alTeclear: ev => { if (ev.key === Qt.Key_Escape) { Vinculos.responder(false); ev.accepted = true } } }
        Row {
            anchors.right: parent.right; spacing: 8
            Boton { mini: true; tipo: "secundario"; onPulsado: Vinculos.responder(false)
                    texto: p.clase === "confirmar" ? Idioma.t("No es el mismo") : p.clase === "permiso" || p.clase === "servicio" ? Idioma.t("No") : Idioma.t("Cancelar") }
            Boton { mini: true; visible: p.clase !== "mostrar"; enabled: !p.escribe(p.visto) || codigo.texto.trim() !== ""
                    texto: p.clase === "confirmar" ? Idioma.t("Sí, vincular") : p.clase === "servicio" ? Idioma.t("Dejar entrar") : Idioma.t("Vincular")
                    onPulsado: p.escribe(p.visto) ? p.manda() : Vinculos.responder(true) }
        }
    }
}
