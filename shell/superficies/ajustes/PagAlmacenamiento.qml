// SPDX-License-Identifier: GPL-3.0-or-later
// Ajustes › Almacenamiento: discos con su uso, expulsar los externos y liberar espacio.
import QtQuick
import qs.comun
import qs.controles

Pagina {
    id: p
    titulo: Idioma.t("Almacenamiento")
    property bool confirmarPapelera: false
    onVisibleChanged: if (visible) Memorias.revisar()
    Connections { target: p.aj; ignoreUnknownSignals: true
                  function onHecha(clave, ok) { if (!ok || !/^[ad]-/.test(clave)) return
                                                Memorias.revisar(); if (clave[0] === "d") Estado.pildora(Idioma.t("Ya puedes desconectarlo")) } }
    Timer { id: olvidaPapelera; interval: 6000; onTriggered: p.confirmarPapelera = false }
    Grupo {
        titulo: Idioma.t("Discos")
        Fila { aj: p.aj; clave: "discos"; titulo: Idioma.t("Discos"); detalle: Idioma.n((p.est.discos || []).length, "1 montado", "{n} montados") }
        Repeater {
            model: p.est.discos || []
            Column {
                required property var modelData
                width: parent.width
                Fila { aj: p.aj; clave: "d-" + modelData.ruta
                       titulo: "· " + (modelData.etiqueta || (modelData.montado === "/" ? Idioma.t("Sistema") : modelData.montado))
                       detalle: Idioma.t("{usado} de {total} · {montado}", { usado: p.tam(modelData.usado), total: p.tam(modelData.total), montado: modelData.montado })
                    Boton { visible: modelData.quitable; mini: true; tipo: "secundario"; texto: Idioma.t("Expulsar")
                            onPulsado: p.hacer(["alm", "expulsar", modelData.ruta], "d-" + modelData.ruta) } }
                BarraDatos { x: 14; width: parent.width - 28; valor: modelData.total ? modelData.usado / modelData.total : 0
                             estado: modelData.total && modelData.usado / modelData.total > 0.9 ? "bajo" : "" }
                Item { width: 1; height: 8 }
            }
        }
    }
    Grupo {
        titulo: Idioma.t("Conectados, sin abrir")
        visible: Memorias.lista.length > 0
        Repeater {
            model: Memorias.lista
            Fila {
                required property var modelData
                aj: p.aj; clave: "a-" + modelData.ruta; titulo: "· " + modelData.nombre
                detalle: modelData.cifrada ? Idioma.t("{tam} · cifrado", { tam: modelData.tam }) : modelData.tam
                Boton { mini: true; texto: Idioma.t("Abrir"); onPulsado: p.hacer(["alm", "abrir", modelData.ruta], "a-" + modelData.ruta) }
            }
        }
    }
    Grupo {
        Fila { aj: p.aj; clave: "limpiar"; titulo: Idioma.t("Liberar espacio")
               detalle: Idioma.t("Miniaturas {min} · Papelera {pap}. La papelera no se puede recuperar.", { min: p.tam(p.est.miniaturas || 0), pap: p.tam(p.est.papelera || 0) })
            Row { spacing: 6
                Boton { mini: true; tipo: "secundario"; texto: Idioma.t("Miniaturas")
                        enabled: (p.est.miniaturas || 0) > 0
                        onPulsado: p.hacer(["alm", "limpiar", "miniaturas"], "limpiar") }
                Boton { mini: true; tipo: "peligro"
                        enabled: (p.est.papelera || 0) > 0
                        texto: p.confirmarPapelera ? Idioma.t("¿Vaciar para siempre?") : Idioma.t("Vaciar papelera")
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
