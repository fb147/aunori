// SPDX-License-Identifier: GPL-3.0-or-later
// Un control con su nombre de estado debajo.
import QtQuick
import qs.comun

Column {
    property string nombre
    default property alias pieza: caja.data
    spacing: 7
    Item { id: caja; width: childrenRect.width; height: childrenRect.height }
    Texto { text: parent.nombre; estilo: "meta"; color: Tema.textoSecundario }
}
