// SPDX-License-Identifier: GPL-3.0-or-later
// Misiones del juego: Super + Shift + G las abre encima del juego, sin salir de él, con
// el juego que tienes enfrente ya elegido (si no hay ninguno, el último que jugaste). Las mismas misiones
// y apuntes del Inicio de Juegos (WidgetMisiones); Esc o un clic fuera vuelven al juego.
import QtQuick
import qs.comun
import qs.superficies.inicio

Column {
    id: p
    spacing: 12
    Row {
        spacing: 10
        Icono { nombre: "estrella"; lado: 18; color: Tema.acento; anchors.verticalCenter: parent.verticalCenter }
        Texto { text: Idioma.t("Misiones y notas"); estilo: "titulo_panel"; color: Tema.textoFuerte
                anchors.verticalCenter: parent.verticalCenter }
    }
    WidgetMisiones {
        width: p.width
        filasVisibles: 8
        elegido: Jugando.id
    }
    Texto {
        width: p.width; wrapMode: Text.WordWrap; estilo: "meta"; color: Tema.textoSecundario
        text: Idioma.t("Se guardan solo en este equipo. Super + Shift + G las abre encima de cualquier juego.")
    }
}
