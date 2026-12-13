// SPDX-License-Identifier: GPL-3.0-or-later
import QtQuick
import QtQuick.Layouts
import qs.comun
import qs.controles

Seccion {
    id: s
    titulo: "Datos y entradas"
    nota: "03 §8.5–8.8 · arrastra, usa la rueda o pasa el puntero"
    Deslizador { Layout.fillWidth: true; tipo: "volumen"; valor: 64 }
    Deslizador { Layout.fillWidth: true; tipo: "brillo"; valor: 38; simEncima: true }
    GridLayout {
        Layout.fillWidth: true
        columns: 2
        columnSpacing: 16; rowSpacing: 10
        Texto { text: "Memoria"; estilo: "meta"; color: Tema.textoSecundario }
        BarraDatos { id: b1; Layout.fillWidth: true; valor: 0.58 }
        Texto { text: "Batería 14 %"; estilo: "meta"; color: Tema.textoSecundario }
        BarraDatos { Layout.fillWidth: true; valor: 0.14; estado: "bajo" }
        Texto { text: "Cargando"; estilo: "meta"; color: Tema.textoSecundario }
        BarraDatos { Layout.fillWidth: true; valor: 0.72; estado: "cargando" }
    }
    Boton { tipo: "secundario"; mini: true; texto: "Cambiar el valor"; onPulsado: b1.valor = 0.15 + Math.random() * 0.8 }
    Flow {
        Layout.fillWidth: true
        spacing: 14
        Muestra { nombre: "campo"; Campo { width: 210; pista: "Buscar apps"; icono: "buscar" } }
        Muestra { nombre: "foco"; Campo { width: 210; texto: "Aunori"; simFoco: true } }
        Muestra { nombre: "error"; Campo { width: 210; texto: "12:7O"; error: "Escribe la hora como 12:30" } }
    }
    Row {
        spacing: 6
        Tecla { texto: "Super" } Texto { text: "+"; color: Tema.textoTenue } Tecla { texto: "Espacio" }
        Item { width: 24; height: 1 }
        Tecla { texto: "Ctrl"; grande: true } Tecla { texto: "Alt"; grande: true } Tecla { texto: "T"; grande: true }
    }
}
