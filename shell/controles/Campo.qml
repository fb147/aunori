// SPDX-License-Identifier: GPL-3.0-or-later
// Campo de texto (03 §8.7): alto 36, radio 12, fondo boton, borde borde_sutil; con foco, borde
// acento2 y anillo de foco. Error: borde error y el mensaje debajo, diciendo qué hacer.
import QtQuick
import qs.comun

Item {
    id: c
    property alias texto: entrada.text
    readonly property alias seleccion: entrada.selectedText
    property string pista
    property string error
    property string icono
    property bool simFoco: false
    property var alTeclear: null           // función(evento): flechas, Esc… antes que el texto
    property bool secreto: false           // contraseñas: puntos en vez de letras, con un ojo para verlas
    property bool verClave: false
    readonly property bool foco: entrada.activeFocus || simFoco
    signal aceptado()
    function enfocar() { entrada.forceActiveFocus() }
    function alFinal() { entrada.cursorPosition = entrada.text.length }
    function seleccionar() { entrada.selectAll() }
    activeFocusOnTab: true
    onActiveFocusChanged: if (activeFocus) entrada.forceActiveFocus()
    implicitWidth: 260
    implicitHeight: 36 + (error ? 22 : 0)

    Rectangle {
        id: caja
        width: parent.width; height: 36; radius: 18
        color: Tema.boton
        border.width: c.foco || c.error ? 1.5 : 1
        border.color: c.error ? Tema.error : (c.foco ? Tema.alfa(Tema.acento, 0.85) : Tema.bordeSutil)
        Behavior on border.color { MovColor { clave: "hover" } }
        Rectangle {   // hundido: una sombra interior de 1 px arriba
            x: 16; y: 1; width: parent.width - 32; height: 1
            color: Tema.alfa(Tema.sombra, 0.18)
        }
        // con el foco, solo el borde se enciende (sin anillo: un campo listo para escribir no es una selección)
        Icono { id: ic; visible: c.icono !== ""; nombre: c.icono; lado: 16; x: 12; anchors.verticalCenter: parent.verticalCenter }
        TextInput {
            id: entrada
            anchors.fill: parent
            anchors.leftMargin: c.icono ? 36 : 14
            anchors.rightMargin: c.secreto ? 40 : 14
            verticalAlignment: TextInput.AlignVCenter
            font.family: Tema.letra.familia || "Nunito"
            font.pointSize: Tema.puntos("control")   // sigue al tamaño de texto de Accesibilidad
            color: Tema.texto
            selectionColor: Tema.alfa(Tema.acento, 0.45)
            selectedTextColor: Tema.textoVivo
            clip: true
            echoMode: c.secreto && !c.verClave ? TextInput.Password : TextInput.Normal
            // Esc con algo escrito: lo borra y se queda (no cierra el panel ni la ventana con lo escrito)
            Keys.onPressed: ev => { if (c.alTeclear) c.alTeclear(ev)
                                    if (!ev.accepted && ev.key === Qt.Key_Escape && entrada.text !== "") { entrada.text = ""; ev.accepted = true } }
            onAccepted: c.aceptado()
            // sin el foco, un texto más largo que el campo se ve desde el principio (no «iudad de México»)
            onActiveFocusChanged: if (!activeFocus) entrada.ensureVisible(0)
            Texto { visible: !entrada.text; anchors.verticalCenter: parent.verticalCenter; width: parent.width; elide: Text.ElideRight
                    fontSizeMode: Text.HorizontalFit; minimumPointSize: font.pointSize * 0.8   // primero se achica (otros idiomas)
                    text: c.pista; estilo: "control"; color: Tema.textoTenue }   // una pista larga termina en «…», no cortada
        }
    }
    // el ojo: muestra u oculta lo escrito (no le quita el foco al campo)
    Item {
        visible: c.secreto
        width: 32; height: 32; x: caja.width - 36; y: 2
        Rectangle { anchors.fill: parent; radius: 16; color: Tema.alfa(Tema.tinte, ojo.containsMouse ? 0.10 : 0)
                    Behavior on color { MovColor { clave: "hover" } } }
        Toque { pulsado: ojo.pressed; hundir: 0.90 }   // el toque de Aunori: se hunde y sube con un rebote medido (04 §1.8)
        Icono { anchors.centerIn: parent; lado: 18; nombre: c.verClave ? "ojo-cerrado" : "ojo"
                color: ojo.containsMouse ? Tema.textoFuerte : Tema.textoSecundario }
        MouseArea { id: ojo; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                    onPressed: m => m.accepted = true
                    onClicked: { c.verClave = !c.verClave; entrada.forceActiveFocus() } }
    }
    Texto { anchors.top: caja.bottom; anchors.topMargin: 5; x: 4; text: c.error; estilo: "meta"; color: Tema.error
            opacity: c.error !== "" ? 1 : 0; visible: opacity > 0.01
            Behavior on opacity { Mov { clave: "hover"; curvaNombre: "entra" } } }
}
