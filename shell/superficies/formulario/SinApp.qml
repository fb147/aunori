// SPDX-License-Identifier: GPL-3.0-or-later
// Un archivo que ninguna app abre (10 §7): qué es y con qué se abre, con el botón que la instala; al terminar, el archivo
// se abre solo. Lo pide el motor (motor/aunori/sin_app.py); «id» trae sus datos en JSON, ya traducidos.
import QtQuick
import qs.comun
import qs.controles

Column {
    id: f
    property var pedido
    signal listo()
    spacing: 14
    readonly property var d: { try { return JSON.parse(pedido.id) } catch (x) { return ({}) } }

    Texto { width: 460; wrapMode: Text.Wrap; maximumLineCount: 3; elide: Text.ElideRight; text: f.d.titulo || ""; estilo: "titulo_panel"; color: Tema.textoFuerte }
    Texto { width: 460; wrapMode: Text.WordWrap; text: f.d.texto || ""; estilo: "base"; color: Tema.texto }
    Row {
        spacing: 10
        Boton { visible: !!f.d.app; focus: true; texto: Idioma.t("Instalar «{app}»", { app: f.d.app || "" })
                onPulsado: { Estado.ordenes([["apps", "instalar", f.d.app, f.d.archivo]], true); f.listo() } }
        Boton { visible: !!f.d.buscar; tipo: f.d.app ? "secundario" : "principal"; texto: Idioma.t("Buscar una app")
                onPulsado: { f.listo(); Estado.abrirPanel("apps") } }
        Boton { texto: Idioma.t("Cerrar"); tipo: "secundario"; onPulsado: f.listo() }
    }
}
