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
    error: !bien && !foco ? Idioma.t("Así: {hora}", { hora: Tema.horaDe("18:30") }) : queja
    onFocoChanged: if (!foco && valor) poner(valor)
}
