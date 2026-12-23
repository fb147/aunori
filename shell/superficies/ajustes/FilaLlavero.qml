// SPDX-License-Identifier: GPL-3.0-or-later
// El llavero está cerrado (su contraseña no es la que se escribió al entrar): se dice donde hace falta y se abre desde ahí.
import QtQuick
import qs.comun
import qs.controles

Fila {
    id: f
    property bool cerrado: false
    property var pag                      // la página: su error y volver a leer
    visible: cerrado
    aj: pag.aj; clave: "llavero"; titulo: Idioma.t("Llavero")
    detalle: Idioma.t("Está cerrado: ahí se guardan las claves de tus cuentas y del respaldo")
    Boton { mini: true; texto: Idioma.t("Abrir el llavero"); enabled: !abre.ocupado
            onPulsado: { f.pag.ponerError("llavero", ""); abre.pedir(["cuentas", "llavero"]) } }
    // con la lista que lee la página a la vuelta, la fila se va sola
    Pedido { id: abre; onRespuesta: (ok, mensaje) => { f.pag.ponerError("llavero", ok ? "" : mensaje); if (f.aj) f.aj.leer() } }
}
