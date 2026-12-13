// SPDX-License-Identifier: GPL-3.0-or-later
import QtQuick
import QtQuick.Layouts
import qs.comun
import qs.controles

Seccion {
    titulo: "Botones"
    nota: "03 §8.1–8.3 · cada estado"
    Repeater {
        model: [{ t: "principal", n: "Guardar" }, { t: "secundario", n: "Cancelar" }, { t: "peligro", n: "Borrar" }]
        Flow {
            required property var modelData
            Layout.fillWidth: true
            spacing: 18
            Muestra { nombre: modelData.t; Boton { tipo: modelData.t; texto: modelData.n } }
            Muestra { nombre: "con el puntero"; Boton { tipo: modelData.t; texto: modelData.n; simEncima: true } }
            Muestra { nombre: "pulsado"; Boton { tipo: modelData.t; texto: modelData.n; simPulsado: true } }
            Muestra { nombre: "foco"; Boton { tipo: modelData.t; texto: modelData.n; simFoco: true } }
            Muestra { nombre: "desactivado"; Boton { tipo: modelData.t; texto: modelData.n; enabled: false } }
            Muestra { nombre: "mini, ícono"; Boton { tipo: modelData.t; texto: modelData.n; mini: true; icono: modelData.t === "peligro" ? "basura" : "hecho" } }
        }
    }
    Flow {
        Layout.fillWidth: true
        spacing: 22
        Muestra { nombre: "(+)"; BotonMas {} }
        Muestra { nombre: "(+) encendido"; BotonMas { simEncima: true } }
        Muestra { nombre: "pista de vacío"; BotonMas { etiqueta: "Fija aquí las apps"; etiquetaFija: true } }
        Muestra { nombre: "interruptor"; Interruptor {} }
        Muestra { nombre: "encendido"; Interruptor { encendido: true } }
        Muestra { nombre: "foco"; Interruptor { encendido: true; simFoco: true } }
        Muestra { nombre: "desactivado"; Interruptor { enabled: false } }
    }
}
