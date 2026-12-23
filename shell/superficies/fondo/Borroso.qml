// SPDX-License-Identifier: GPL-3.0-or-later
// El fondo de una pantalla, chico y borroso, para el vidrio del Modo lite (03 §5.5). Se hace una vez cada vez que cambia
// el fondo y queda en memoria (unos 57 KB): dibujar el vidrio ya no desenfoca nada. Primero se toma a un cuarto y se
// desenfoca ya chico: con 160 puntos de ancho basta, porque el vidrio lo estira con suavizado.
import QtQuick
import QtQuick.Effects
import qs.comun

Item {
    id: b
    required property Item escena
    required property string pantalla
    property var _hecho: null              // la imagen vive mientras alguien la guarde
    property bool _haciendo: false
    width: 160; height: Math.max(1, Math.round(160 * escena.height / Math.max(1, escena.width)))
    visible: _haciendo

    function hacer() {
        if (!Tema.modoLite || escena.width < 2) return
        _haciendo = true
        if (!b.grabToImage(r => { b._hecho = r; b._haciendo = false; Lite.ponerBorroso(b.pantalla, String(r.url)) })) _haciendo = false
    }
    function quitar() { Lite.ponerBorroso(pantalla, ""); _hecho = null }
    Component.onDestruction: Lite.ponerBorroso(pantalla, "")

    ShaderEffectSource {
        id: chico
        anchors.fill: parent; visible: false
        sourceItem: b._haciendo ? b.escena : null
        textureSize: Qt.size(b.width * 3, b.height * 3)
    }
    MultiEffect {
        anchors.fill: parent
        source: chico
        autoPaddingEnabled: false
        blurEnabled: true; blur: 1; blurMax: 12
    }
}
