// SPDX-License-Identifier: GPL-3.0-or-later
// Elegir ciudad (09 §2.4, widget Clima): el nombre basta; el motor la busca (Open-Meteo) y guarda
// su latitud y longitud en ajustes.json. Da el sol real, el clima y la temporada del fondo.
import QtQuick
import qs.comun
import qs.controles

Column {
    id: f
    signal listo()
    spacing: 14
    Texto { text: Idioma.t("¿En qué ciudad estás?"); estilo: "titulo_panel"; color: Tema.textoFuerte }
    Texto { width: 420; wrapMode: Text.WordWrap; estilo: "base"; color: Tema.texto
            text: Idioma.t("Con ella el fondo sigue el sol de verdad y el clima. Solo se guarda en este equipo.") }
    property bool enviando: false
    Campo { id: c; width: 420; icono: "casa"; pista: Idioma.t("Por ejemplo: Guadalajara"); onAceptado: f.guardar()
            onTextoChanged: if (error) error = ""
            Component.onCompleted: forceActiveFocus() }
    Row {
        anchors.right: parent.right; spacing: 8
        Boton { tipo: "secundario"; texto: Idioma.t("Cancelar"); onPulsado: f.listo() }
        Boton { texto: f.enviando ? Idioma.t("Guardando…") : Idioma.t("Guardar"); enabled: !f.enviando && c.texto.trim().length > 1; onPulsado: f.guardar() }
    }
    function guardar() {
        if (f.enviando || c.texto.trim().length < 2) return
        f.enviando = true; c.error = ""
        Estado.ordenLuego(["clima", "ubicar", c.texto.trim()], (ok, msg) => {
            f.enviando = false
            if (ok) { Estado.orden(["clima", "actualizar"]); f.listo() }
            else c.error = msg
        })
    }
}
