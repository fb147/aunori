// SPDX-License-Identifier: GPL-3.0-or-later
// Ventana centrada (05 §12) para crear, editar y borrar entornos y elementos. Crece desde el centro
// sobre un velo; toma el teclado mientras está abierta (Tab entre campos, Esc cierra). Una sola a
// la vez, en la pantalla desde la que se pidió.
import QtQuick
import Quickshell
import Quickshell.Wayland
import qs.comun
import qs.controles

PanelWindow {
    id: v
    required property var modelData
    screen: modelData
    readonly property var pedido: Estado.formulario
    // se crea al pedirse (shell.qml, SuperficieDiferida): «abierto» espera a que exista, para que su
    // entrada se anime y sus preparativos (onAbiertoChanged) corran como siempre
    property bool _nacido: false
    Component.onCompleted: Qt.callLater(() => _nacido = true)
    property bool apartado: false            // mientras se elige una carpeta en la ventana del sistema, que saldría debajo
    readonly property bool abierto: _nacido && pedido !== null && !apartado && (pedido.pantalla || Estado.pantallaFoco) === modelData.name
    visible: abierto || apartado || caja.visible
    // al cerrarse sigue visible mientras se desvanece: ya no toma el puntero
    mask: abierto ? null : sinPuntero
    Region { id: sinPuntero }
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.namespace: "aunori-formulario"
    WlrLayershell.keyboardFocus: abierto ? WlrKeyboardFocus.Exclusive : WlrKeyboardFocus.None
    exclusionMode: ExclusionMode.Ignore
    anchors { top: true; bottom: true; left: true; right: true }
    color: "transparent"

    property var ultimo: ({ tipo: "" })      // lo que se muestra mientras se cierra
    onPedidoChanged: if (pedido) ultimo = pedido
    function cerrar() { Estado.formulario = null }

    Rectangle {   // velo
        anchors.fill: parent
        color: Tema.velo
        opacity: v.abierto ? 0.55 : 0
        Behavior on opacity { NumberAnimation { duration: Tema.tiempo("paneles") } }
        MouseArea { anchors.fill: parent; enabled: v.abierto; onClicked: v.cerrar() }
    }

    Emergente {
        id: caja
        abierto: v.abierto
        familia: "centrada"
        width: marco.width; height: marco.height
        anchors.centerIn: parent
        FocusScope {
            anchors.fill: parent
            focus: v.abierto
            Keys.onEscapePressed: v.cerrar()
            Vidrio {
                id: marco
                width: cargador.width + 56; height: Math.min(v.height - 80, cargador.height + 56)
                elevado: true; flotante: true
                MouseArea { anchors.fill: parent; hoverEnabled: false }
                Hoja {
                    aire: 28
                    Loader {
                        id: cargador
                        focus: true
                        active: v.visible
                        sourceComponent: {
                            const t = v.ultimo.tipo
                            if (t === "elemento" || t === "editar-elemento") return cElemento
                            if (t === "entorno" || t === "editar-entorno") return cEntorno
                            if (t === "entornos") return cAdministrar
                            if (t === "borrar-entorno" || t === "quitar-elemento" || t === "cerrar-grupo") return cConfirmar
                            if (t === "ciudad") return cCiudad
                            if (t === "horario") return cHorario
                            if (t === "sin-app") return cSinApp
                            return null
                        }
                    }
                }
            }
        }
    }

    function otro(p) { p.pantalla = v.modelData.name; Estado.formulario = p }
    Component { id: cElemento; FormElemento { pedido: v.ultimo; onListo: v.cerrar(); onPedir: p => v.otro(p); onApartar: si => v.apartado = si } }
    Component { id: cHorario; FormHorario { pedido: v.ultimo; onListo: v.cerrar(); onPedir: p => v.otro(p) } }
    Component { id: cEntorno; FormEntorno { pedido: v.ultimo; onListo: v.cerrar() } }
    Component { id: cAdministrar; Administrar { pedido: v.ultimo; onListo: v.cerrar(); onPedir: p => v.otro(p) } }
    Component { id: cCiudad; FormCiudad { onListo: v.cerrar() } }
    Component { id: cSinApp; SinApp { pedido: v.ultimo; onListo: v.cerrar() } }
    Component { id: cConfirmar; Confirmar { pedido: v.ultimo; onListo: v.cerrar() } }
}
