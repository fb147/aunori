// SPDX-License-Identifier: GPL-3.0-or-later
import QtQuick
import QtQuick.Layouts
import qs.comun
import qs.controles

Seccion {
    titulo: "Elegir"
    nota: "03 §8.4 · segmentado, pestañas y chips"
    Segmentado { opciones: ["Día", "Semana", "Mes"]; actual: 1 }
    Pestanas {
        opciones: [{ texto: "Inicio", icono: "casa" }, { texto: "Avisos", icono: "campana" }, { texto: "Agenda", icono: "calendario" }]
    }
    Flow {
        Layout.fillWidth: true
        spacing: 10
        Muestra { nombre: "chip"; Chip { texto: "Música"; icono: "estrella" } }
        Muestra { nombre: "elegido"; Chip { texto: "Trabajo"; elegido: true } }
        Muestra { nombre: "con el puntero"; Chip { texto: "Escuela"; simEncima: true } }
        Muestra { nombre: "filtro"; Chip { texto: "Hoy"; filtro: true; elegido: true } }
        Muestra { nombre: "sobre el fondo"; Chip { texto: "Clima"; sobreFondo: true } }
    }
}
