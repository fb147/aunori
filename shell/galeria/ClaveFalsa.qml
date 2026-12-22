// SPDX-License-Identifier: GPL-3.0-or-later
// Una contraseña de mentira para ver la pantalla de bloqueo en cada estado sin bloquear nada: nunca llega a PAM.
import QtQuick
import qs.comun

QtObject {
    property string texto: ""
    property string pantalla: "prueba"
    property bool dormida: false
    readonly property bool recien: false
    function despertar() { }
    property string estado: ""
    property string mensaje: ""
    signal fallo()
    signal abierta()
    function enviar() { estado = "comprobando" }
    function poner(caso) {   // vacío · puntos · larga · comprobando · mal · espera · otra (la tarjeta está en otra pantalla)
        texto = caso === "puntos" || caso === "comprobando" ? "contraseña" : caso === "larga" ? "x".repeat(60) : ""
        estado = caso === "comprobando" || caso === "mal" || caso === "espera" ? caso : ""
        mensaje = caso === "mal" ? Idioma.t("Contraseña incorrecta. Si fallas otra vez, habrá que esperar {n} min.", { n: 10 })
                : caso === "espera" ? Idioma.n(9, "Demasiados intentos: espera 1 minuto", "Demasiados intentos: espera {n} minutos") : ""
        pantalla = caso === "otra" ? "otra" : "prueba"
    }
}
