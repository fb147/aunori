// SPDX-License-Identifier: GPL-3.0-or-later
// Los botones que van junto a un Campo, a la media altura de su caja: en un Flow o un Row cada cosa empieza arriba.
import QtQuick

Item {
    default property alias contenido: fila.data
    width: fila.width; height: 36
    Row { id: fila; spacing: 6; anchors.verticalCenter: parent.verticalCenter }
}
