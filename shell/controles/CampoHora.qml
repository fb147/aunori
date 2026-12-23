// SPDX-License-Identifier: GPL-3.0-or-later
// Una hora escrita como sea («8», «8:30 pm», «1830»): al salir del campo queda como la persona lee el reloj. «valor»
// es siempre «HH:MM», o "" si está vacía o no se entiende (y entonces «bien» es falso si algo dice).
import QtQuick
import qs.comun

Campo {
    id: c
    readonly property string valor: Fechas.leerHora(texto)
    readonly property bool bien: texto.trim() === "" || valor !== ""
    property string queja                  // lo que diga quien lo usa («Debe ser después»)
    function poner(h) { texto = h ? Tema.horaDe(h) : "" }
    property bool _probo: false            // Enter con algo que no se entiende: se dice aunque siga ahí
    error: !bien && (!foco || _probo) ? Idioma.t("Así: {hora}", { hora: Tema.horaDe("18:30") }) : queja
    onAceptado: _probo = true
    onTextoChanged: _probo = false
    // al entrar, lo que tenía queda seleccionado: escribir lo cambia
    onFocoChanged: if (foco) Qt.callLater(seleccionar); else if (valor) poner(valor)
}
