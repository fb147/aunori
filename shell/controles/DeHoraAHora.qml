// SPDX-License-Identifier: GPL-3.0-or-later
// «21:00 – 07:00»: dos horas escritas como sea. Avisa solo cuando las dos se entienden, son distintas y cambiaron.
import QtQuick
import qs.comun

Row {
    id: d
    property string desde: "21:00"
    property string hasta: "07:00"
    signal elegidas(string desde, string hasta)
    spacing: 8
    function _poner() { if (!a.foco) a.poner(desde); if (!b.foco) b.poner(hasta) }
    onDesdeChanged: _poner()
    onHastaChanged: _poner()
    Component.onCompleted: _poner()
    function _ver() {
        b.queja = a.valor !== "" && a.valor === b.valor ? Idioma.t("Que no sea la misma") : ""
        if (a.valor && b.valor && a.valor !== b.valor && (a.valor !== desde || b.valor !== hasta)) elegidas(a.valor, b.valor)
    }
    CampoHora { id: a; width: Tema.ancho(118); onAceptado: d._ver(); onFocoChanged: if (!foco) d._ver() }
    Texto { text: "–"; estilo: "control"; color: Tema.textoSecundario; height: 36; verticalAlignment: Text.AlignVCenter }
    CampoHora { id: b; width: Tema.ancho(118); onAceptado: d._ver(); onFocoChanged: if (!foco) d._ver() }
}
