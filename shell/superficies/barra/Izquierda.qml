// SPDX-License-Identifier: GPL-3.0-or-later
// Izquierda de la barra (05 §2.1): entorno de esta pantalla y sus grupos, en el orden del mapa:
// Inicio, los elementos abiertos y Libre. El grupo activo se expande con sus escritorios.
import QtQuick
import Quickshell.Hyprland
import qs.comun
import qs.controles

Row {
    id: r
    property var mapa
    property string pantalla
    spacing: 6
    readonly property var lugar: mapa.lugar || ({ tipo: "inicio" })
    readonly property int k: mapa.indice || 0
    readonly property int ent: mapa.entorno || 1
    // Si no caben (05 §2.5): con muchos grupos, los inactivos pasan a solo sigla y luego a punto
    readonly property int nivel: (mapa.grupos || []).length > 7 ? 2 : ((mapa.grupos || []).length > 4 ? 1 : 0)

    function primero() { selector.forceActiveFocus() }
    MenuVidrio { id: menu; lado: "abajo" }   // clic derecho en un grupo: cerrarlo
    Entorno { id: selector; anchors.verticalCenter: parent.verticalCenter; entorno: r.ent; pantalla: r.pantalla }

    Grupo {
        anchors.verticalCenter: parent.verticalCenter
        inicio: true
        neutro: true
        activo: r.lugar.tipo === "inicio"
        onIr: Estado.ir(Estado.id(r.k, r.ent))
    }

    // por número: el mapa se relee entero en cada cambio y, con el arreglo como modelo, cada grupo
    // se rehacía (sin animaciones al cambiar de escritorio y perdiendo el foco)
    Repeater {
        model: (r.mapa.grupos || []).length
        Grupo {
            required property int index
            readonly property var modelData: (r.mapa.grupos || [])[index] || ({ posicion: -1, sigla: "", escritorios: [], apps: [] })
            readonly property var el: Estado.elementoEn(r.ent, modelData.posicion)
            anchors.verticalCenter: parent.verticalCenter
            // cada grupo con su color, para reconocerlo de un vistazo; Libre e Inicio, neutros
            neutro: modelData.posicion === 0 || !el
            c1: el ? Tema.mezcla(Tema.elemento(el.color), Tema.acento, 0.18) : Tema.acento
            c2: el ? Tema.mezcla(Tema.elemento(el.color), Tema.acento2, 0.35) : Tema.acento2
            sigla: modelData.posicion === 0 ? "Li" : modelData.sigla.toUpperCase()
            escritorios: Array.from(modelData.escritorios || [])   // vacío llega como {}
            apps: modelData.apps || []
            activo: r.lugar.tipo !== "inicio" && r.lugar.posicion === modelData.posicion
            actual: activo ? r.lugar.escritorio : 0
            compacto: r.nivel
            // «Li»: cada pantalla vuelve a su Libre, sin quitarle a la otra el que tiene (06 §5)
            onIr: modelData.posicion === 0 ? Estado.hypr("AUNORI.escritorios.ir_libre('" + r.pantalla + "')")
                                           : Estado.ir(Estado.id(r.k, r.ent, modelData.posicion, (modelData.escritorios || [])[0] || 1))
            onEscritorio: n => Estado.ir(Estado.id(r.k, r.ent, modelData.posicion, n))
            onNuevo: Estado.hypr("AUNORI.escritorios.nuevo()")
            onMenuPedido: {
                // los valores de ahora: la cápsula se rehace por índice y podría ser otro grupo al pulsar
                const pos = modelData.posicion, ent = r.ent, k = r.k
                const destino = Estado.id(k, ent, pos, (modelData.escritorios || [])[0] || (pos === 0 ? 1 : 0))
                const nombre = pos === 0 ? "Libre" : (el ? el.nombre : modelData.sigla)
                const pant = r.pantalla
                const ops = [{ texto: Idioma.t("Ir a {nombre}", { nombre: nombre }), icono: "carpeta",
                               hacer: () => pos === 0 ? Estado.hypr("AUNORI.escritorios.ir_libre('" + pant + "')") : Estado.ir(destino) }]
                if (pos > 0 && (Estado.escritorios.pantallas || []).length > 1)
                    ops.push({ texto: Idioma.t("Pasar a la otra pantalla"), icono: "pantalla",
                               hacer: () => Estado.hypr("AUNORI.escritorios.pasar_grupo(nil, " + ent + ", " + pos + ", " + k + ")") })
                // en «Li»: mandar aquí la ventana con el foco de esta pantalla
                const w = Hyprland.activeToplevel
                // (Quickshell no siempre sabe el escritorio de una ventana nueva: Hyprland comprueba que
                // esté a la vista en esta pantalla antes de moverla)
                if (pos === 0 && r.lugar.tipo !== "libre" && w && w.address && r.pantalla === Estado.pantallaFoco)
                    ops.push({ texto: Idioma.t("Mandar aquí «{titulo}»", { titulo: (w.title || Idioma.t("la ventana")).slice(0, 32) }), icono: "ventana",
                               hacer: () => Estado.hypr("AUNORI.escritorios.a_libre('" + w.address + "', '" + r.pantalla + "')") })
                menu.abrir(this, ops.concat([
                    "-",
                    { texto: Idioma.t("Cerrar {nombre} y sus ventanas", { nombre: nombre }), icono: "cerrar", peligro: true,
                      hacer: () => Estado.hypr("AUNORI.escritorios.cerrar_grupo(" + ent + ", " + pos + ", " + k + ")") }]))
            }
        }
    }
}
