// SPDX-License-Identifier: GPL-3.0-or-later
// Detalle de un mosaico del Centro de control (05 §4): redes Wi-Fi, dispositivos Bluetooth, luz nocturna, No molestar,
// micrófono o sonido, con flecha para volver. El contenido entra con el fundido de 04 §5.3. Las redes son la lista
// compartida (RedesWifi); los dispositivos siguen las mismas reglas: el orden no salta
// mientras se miran y cada intento dice qué está pasando.
import QtQuick
import qs.comun
import qs.controles

Column {
    id: d
    property string tipo                     // red · bt · luz · nm · microfono · sonido
    property bool luzEncendida: false
    signal pedir(string clave, var args)
    property var wifi
    signal volver()
    spacing: 10
    property bool _llego: false             // también la primera vez, recién creada, entra
    Component.onCompleted: _llego = true
    opacity: visible && _llego ? 1 : 0
    Behavior on opacity { Mov { clave: "contenido" } }
    Keys.onEscapePressed: d.volver()

    Row {
        spacing: 8
        BotonBarraPanel { icono: "atras"; onPulsado: d.volver() }
        Texto { anchors.verticalCenter: parent.verticalCenter; text: ({ red: "Wi-Fi", bt: "Bluetooth", luz: Idioma.t("Luz nocturna"), nm: Idioma.t("No molestar"),
                                                                                      microfono: Idioma.t("Micrófono"), sonido: Idioma.t("Sonido") })[d.tipo] || ""
                estilo: "titulo_panel"; color: Tema.textoFuerte }
    }

    RedesWifi { width: d.width; visible: d.tipo === "red"; wifi: d.wifi; activo: d.visible && d.tipo === "red" }

    DispositivosBt { width: d.width; visible: d.tipo === "bt"; activo: d.visible && d.tipo === "bt" }

    DetalleMicrofono { width: d.width; visible: d.tipo === "microfono"; activo: d.visible && d.tipo === "microfono" }

    DetalleSonido { width: d.width; visible: d.tipo === "sonido"; activo: d.visible && d.tipo === "sonido" }

    DetalleNoche { width: d.width; visible: d.tipo === "luz" || d.tipo === "nm"; tipo: d.tipo; encendida: d.luzEncendida
                   onPedir: (k, a) => d.pedir(k, a) }
}
