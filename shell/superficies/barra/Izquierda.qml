// SPDX-License-Identifier: GPL-3.0-or-later
// Izquierda de la barra (05 §2.1): entorno de esta pantalla y sus grupos, en el orden del mapa:
// Inicio, los elementos abiertos y Libre. El grupo activo se expande con sus escritorios. Cuánto detalle
// lleva lo dice «nivel», según lo que quepa hasta la isla (05 §2.5); lo que ni así cabe, tras un «+N».
import QtQuick
import Quickshell.Hyprland
import qs.comun
import qs.controles

Row {
    id: r
    property var mapa
    property string pantalla
    property int nivel: 0
    property real lugarLibre: 0           // lo que hay hasta la isla
    spacing: Medidas.entre
    readonly property var lugar: mapa.lugar || ({ tipo: "inicio" })
    readonly property int k: mapa.indice || 0
    readonly property int ent: mapa.entorno || 1
    readonly property string nombreEntorno: Estado.entorno(ent).nombre || ""
    readonly property var grupos: Medidas.lista(mapa.grupos)
    readonly property var anchos: Medidas.izquierda.map(d => Medidas.ladoIzquierdo(mapa, nombreEntorno, d))
    readonly property var detalle: Medidas.izquierda[nivel]
    readonly property var recorte: Medidas.recorte(mapa, nombreEntorno, detalle, lugarLibre)
    // un grupo por su nombre: en punto o tras el «+N», la sigla sola no dice cuál es
    function nombreDe(g) { const x = Estado.elementoEn(ent, g.posicion); return g.posicion === 0 ? Idioma.t("Libre") : (x ? x.nombre : String(g.sigla || "").toUpperCase()) }
    function irAlGrupo(g) {   // «Li»: cada pantalla vuelve a su Libre, sin quitarle a la otra el que tiene (06 §5)
        Estado.quitarHover("grupo")
        if (g.posicion === 0) Estado.hypr("AUNORI.escritorios.ir_libre('" + pantalla + "')")
        else Estado.ir(Estado.id(k, ent, g.posicion, Medidas.lista(g.escritorios)[0] || 1))
    }

    function primero() { selector.forceActiveFocus() }
    MenuVidrio { id: menu; lado: "abajo" }   // clic derecho en un grupo: cerrarlo
    Entorno { id: selector; anchors.verticalCenter: parent.verticalCenter; entorno: r.ent; pantalla: r.pantalla; detalle: r.detalle }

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
        model: r.grupos.length
        Grupo {
            required property int index
            readonly property var modelData: r.grupos[index] || ({ posicion: -1, sigla: "", escritorios: [], apps: [] })
            visible: r.recorte.ocultos.indexOf(index) < 0
            readonly property var el: Estado.elementoEn(r.ent, modelData.posicion)
            anchors.verticalCenter: parent.verticalCenter
            // cada grupo con su color, para reconocerlo de un vistazo; Libre e Inicio, neutros
            neutro: modelData.posicion === 0 || !el
            c1: el ? Tema.mezcla(Tema.elemento(el.color), Tema.acento, 0.18) : Tema.acento
            c2: el ? Tema.mezcla(Tema.elemento(el.color), Tema.acento2, 0.35) : Tema.acento2
            // con más escritorios de los que caben, los de alrededor del que está a la vista
            datos: activo && r.recorte.hasta < 99 ? Object.assign({}, modelData, { escritorios: Medidas.lista(modelData.escritorios).slice(r.recorte.desde, r.recorte.hasta),
                                                                                    apps: Medidas.lista(modelData.apps).slice(r.recorte.desde, r.recorte.hasta) }) : modelData
            detalle: r.detalle
            activo: Medidas.esActivo(r.lugar, modelData)
            actual: activo ? r.lugar.escritorio : 0
            onEncima: dentro => Estado.hoverBarra("grupo", dentro, r.pantalla, { posicion: modelData.posicion, x: mapToItem(null, width / 2, 0).x })
            onIr: r.irAlGrupo(modelData)
            onEscritorio: n => { Estado.quitarHover("grupo"); Estado.ir(Estado.id(r.k, r.ent, modelData.posicion, n)) }
            onNuevo: { Estado.quitarHover("grupo"); Estado.hypr("AUNORI.escritorios.nuevo()") }
            onMenuPedido: {
                Estado.quitarHover("grupo")
                // los valores de ahora: la cápsula se rehace por índice y podría ser otro grupo al pulsar
                const pos = modelData.posicion, ent = r.ent, k = r.k
                const nombre = r.nombreDe(modelData), este = modelData
                const ops = [{ texto: Idioma.t("Ir a {nombre}", { nombre: nombre }), icono: "carpeta", hacer: () => r.irAlGrupo(este) }]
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
    Item {   // los que no caben: cuántos son y, con un clic, cuáles
        id: tras
        visible: r.recorte.ocultos.length > 0
        anchors.verticalCenter: parent.verticalCenter
        width: Medidas.tras(r.recorte.ocultos.length); height: 30
        activeFocusOnTab: visible
        function abrir() {
            const ps = r.recorte.ocultos.map(i => r.grupos[i]).filter(g => g)
            menu.abrir(tras, ps.map(g => ({ texto: r.nombreDe(g), icono: "carpeta", hacer: () => r.irAlGrupo(g) })))
        }
        Keys.onReturnPressed: abrir()
        Keys.onSpacePressed: abrir()
        AnilloFoco { mostrar: tras.activeFocus }
        Toque { pulsado: zt.pressed }
        Rectangle { anchors.fill: parent; radius: height / 2; color: Tema.alfa(Tema.tinte, zt.containsMouse || menu.visible ? 0.16 : 0.08)
                    Behavior on color { MovColor { clave: "hover" } } }
        Texto { anchors.centerIn: parent; text: "+" + r.recorte.ocultos.length; estilo: "control"; font.weight: 700; tabular: true; color: Tema.textoFuerte }
        MouseArea { id: zt; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: tras.abrir() }
    }
}
