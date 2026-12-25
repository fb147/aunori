// SPDX-License-Identifier: GPL-3.0-or-later
// El fondo de una pantalla (05 §18): capa de fondo (namespace aunori-fondo: sin animar ni
// desenfocar, 02 §4.2) con la escena. Cuando cambia el paso de la hora o el clima, la
// escena vieja se queda encima como foto y se desvanece en 4 s. El paisaje respira despacio solo
// mientras se ve (Inicio o un escritorio sin ventanas) y con «Fondo vivo» encendido. La
// pantalla principal guarda la escena en ~/.cache/aunori/fondo-actual.png para el bloqueo y SDDM.
// Al entrar a la sesión: escala 1.04 → 1 y velo 1 → 0 en 680 ms (04 §6.4).
import QtQuick
import Quickshell
import Quickshell.Wayland
import Quickshell.Hyprland
import qs.comun

PanelWindow {
    id: w
    required property var modelData
    screen: modelData
    WlrLayershell.layer: WlrLayer.Background
    WlrLayershell.namespace: "aunori-fondo"
    exclusionMode: ExclusionMode.Ignore
    anchors { top: true; bottom: true; left: true; right: true }
    color: Tema.fondo

    property bool quieto: false             // «qs ipc call fondo quieto <s>» (pruebas de reposo)
    readonly property var mapa: Estado.pantalla(modelData.name)
    readonly property bool enInicio: (mapa.lugar || {}).tipo === "inicio"
    readonly property bool principal: mapa.principal !== false       // sin mapa todavía, cualquiera sirve
    readonly property var monitor: Hyprland.monitors.values.find(m => m.name === modelData.name) || null
    readonly property bool aLaVista: enInicio || (!!monitor && !!monitor.activeWorkspace && monitor.activeWorkspace.toplevels.values.length === 0)
    // con dos pantallas, el fondo vivo solo se mueve en la que se usa (la del puntero o el foco):
    // la otra se queda quieta y vuelve a moverse, suave, al pasar a ella
    readonly property bool enUso: Quickshell.screens.length < 2 || !Hyprland.focusedMonitor || Hyprland.focusedMonitor.name === modelData.name
    // semilla del día: los detalles cambian cada día, no a cada rato
    readonly property int semilla: { const d = new Date(); return d.getFullYear() * 400 + d.getMonth() * 32 + d.getDate() }
    // lo que se pinta va «congelado»: cambia junto con la foto para el fundido
    property real sol: Tema.sol
    property string clima: Tema.clima
    property string estiloFondo: Tema.estiloFondo
    property string imagenFondo: Tema.fondoImagen
    property bool simple: Tema.simple
    readonly property string clave: Math.round(Tema.sol * 10) + "|" + Tema.clima + "|" + Tema.paisaje + "|" + Tema.temporada + "|" + Tema.estiloFondo + "|" + Tema.fondoImagen + "|" + Tema.simple

    // Atmósfera por entorno/elemento (opcional, de fábrica encendida): mezcla suave del color del lugar activo
    readonly property var _elemActivo: (mapa.lugar || {}).tipo === "grupo" ? Estado.elementoEn(mapa.entorno || 1, mapa.lugar.posicion) : null
    readonly property var _entActivo: Estado.entorno(mapa.entorno || 1)
    readonly property string _colorNom: (_elemActivo && _elemActivo.color) || (_entActivo && _entActivo.color) || ""
    property color tinteEnt: _colorNom ? Tema.elemento(_colorNom) : Tema.acento
    Behavior on tinteEnt { ColorAnimation { duration: Tema.tiempo("atmosfera"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") } }

    // para el vidrio del Modo lite: detrás de la escena, solo mientras se hace
    Borroso { id: borroso; escena: escena; pantalla: w.modelData.name }
    Timer { id: esmerilar; interval: 120; running: Tema.modoLite; onTriggered: borroso.hacer() }
    Connections { target: Tema; function onModoLiteChanged() { if (Tema.modoLite) esmerilar.restart(); else borroso.quitar() } }
    Item {
        id: lienzo
        anchors.fill: parent
        scale: 1
        Escena {
            id: escena
            anchors.fill: parent
            sol: w.sol; clima: w.clima; semilla: w.semilla
            estiloNombre: w.estiloFondo; imagenFondo: w.imagenFondo; simple: w.simple
            tinteEntorno: w.tinteEnt
            fuerzaTinte: Tema.atmosferaEntorno ? 1.0 : 0.0
            vivo: !w.quieto && !w.simple && w.aLaVista && w.enUso && !Latido.bloqueada && Jugando.id === "" && Tema.profundidad && Tema.nivel !== "ninguno" && Estado.energia.perfil !== "ahorro"   // con ahorro o juego, quieto
        }
        // la foto de la escena anterior, encima, que se desvanece
        ShaderEffectSource {
            id: foto
            anchors.fill: parent
            // la textura (una pantalla entera) solo existe durante el cambio y el fundido
            sourceItem: opacity > 0 || cambio.running ? escena : null
            live: false; hideSource: false
            opacity: 0
            visible: opacity > 0
        }
    }
    NumberAnimation { id: fundido; target: foto; property: "opacity"; from: 1; to: 0; duration: Tema.reducido ? Tema.tiempo("reducido") : Tema.tiempo("fondo")
                      easing.type: Easing.InOutQuad }
    // con un juego a la vista en esta pantalla, el cambio (y la foto para el bloqueo) espera a que se cierre
    readonly property bool conJuego: Jugando.enPantalla(modelData.name)
    property bool _pendiente: false
    function _cambiar() {
        cambio.restart()            // primero: con él corriendo, la foto vuelve a tener fuente
        foto.scheduleUpdate()       // la foto toma la escena tal como está ahora
    }
    onClaveChanged: { if (conJuego) _pendiente = true; else _cambiar() }
    onConJuegoChanged: if (!conJuego && _pendiente) { _pendiente = false; _cambiar() }
    Timer { id: cambio; interval: 60; onTriggered: { foto.opacity = 1; w.sol = Tema.sol; w.clima = Tema.clima; w.estiloFondo = Tema.estiloFondo; w.imagenFondo = Tema.fondoImagen; w.simple = Tema.simple; fundido.restart(); guardar.restart(); esmerilar.restart() } }

    // fondo-actual.png para SDDM y el bloqueo de respaldo (siempre a resolución completa para máxima nitidez)
    Timer { id: guardar; interval: 4500; onTriggered: w.exportar() }
    Component.onCompleted: guardar.start()
    function exportar() {
        if (!principal) return
        const ruta = (Quickshell.env("XDG_CACHE_HOME") || Quickshell.env("HOME") + "/.cache") + "/aunori/fondo-actual.png"
        escena.forzarAlta = true
        if (!escena.grabToImage(r => { r.saveToFile(ruta); escena.forzarAlta = false })) escena.forzarAlta = false
    }

    // Entrada a la sesión (04 §6.4): velo fondo 1 → 0 y escala 1.04 → 1, en 680 ms
    Rectangle {
        id: velo
        anchors.fill: parent
        color: Tema.fondo
        opacity: 1
        visible: opacity > 0
    }
    ParallelAnimation {
        running: true
        NumberAnimation { target: velo; property: "opacity"; to: 0; duration: Tema.tiempo("inicio_sesion"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") }
        NumberAnimation { target: lienzo; property: "scale"; from: 1.04; to: 1; duration: Tema.tiempo("inicio_sesion"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("entra") }
    }
}
