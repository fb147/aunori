// SPDX-License-Identifier: GPL-3.0-or-later
// Ajustes › Almacenamiento: discos con su uso, expulsar los externos y liberar espacio.
import QtQuick
import qs.comun
import qs.controles

Pagina {
    id: p
    titulo: "Almacenamiento"
    property bool confirmarPapelera: false
    Timer { id: olvidaPapelera; interval: 6000; onTriggered: p.confirmarPapelera = false }
    function tam(b) {
        b = Number(b || 0)
        if (b < 1024) return b + " B"
        if (b < 1048576) return Math.round(b / 1024) + " KB"
        if (b < 1073741824) return (b / 1048576).toFixed(b < 10485760 ? 1 : 0) + " MB"
        return (b / 1073741824).toFixed(b < 10737418240 ? 1 : 0) + " GB"
    }
    Grupo {
        titulo: "Discos"
        Fila { aj: p.aj; clave: "discos"; titulo: "Discos"; detalle: (p.est.discos || []).length + " montados" }
        Repeater {
            model: p.est.discos || []
            Column {
                required property var modelData
                width: parent.width
                Fila { aj: p.aj; clave: "d-" + modelData.ruta
                       titulo: "· " + (modelData.etiqueta || (modelData.montado === "/" ? "Sistema" : modelData.montado))
                       detalle: p.tam(modelData.usado) + " de " + p.tam(modelData.total) + " · " + modelData.montado
                    Boton { visible: modelData.quitable; mini: true; tipo: "secundario"; texto: "Expulsar"
                            onPulsado: p.hacer(["alm", "expulsar", modelData.ruta], "d-" + modelData.ruta) } }
                BarraDatos { x: 14; width: parent.width - 28; valor: modelData.total ? modelData.usado / modelData.total : 0
                             estado: modelData.total && modelData.usado / modelData.total > 0.9 ? "bajo" : "" }
                Item { width: 1; height: 8 }
            }
        }
    }
    Grupo {
        Fila { aj: p.aj; clave: "limpiar"; titulo: "Liberar espacio"
               detalle: "Miniaturas " + p.tam(p.est.miniaturas || 0) + " · Papelera " + p.tam(p.est.papelera || 0) + ". La papelera no se puede recuperar."
            Row { spacing: 6
                Boton { mini: true; tipo: "secundario"; texto: "Miniaturas"
                        enabled: (p.est.miniaturas || 0) > 0
                        onPulsado: p.hacer(["alm", "limpiar", "miniaturas"], "limpiar") }
                Boton { mini: true; tipo: "peligro"
                        enabled: (p.est.papelera || 0) > 0
                        texto: p.confirmarPapelera ? "¿Vaciar para siempre?" : "Vaciar papelera"
                        onPulsado: {
                            if (p.confirmarPapelera) {
                                p.confirmarPapelera = false
                                olvidaPapelera.stop()
                                p.hacer(["alm", "limpiar", "papelera"], "limpiar")
                            } else {
                                p.confirmarPapelera = true
                                olvidaPapelera.restart()
                            }
                        } } } }
    }
}
