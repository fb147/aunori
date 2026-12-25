// SPDX-License-Identifier: GPL-3.0-or-later
// El fondo de luz: shaders/luz.frag. Orbes de color, estelas de seda y el sol que
// cruza el cielo con la hora (de noche, la luna y unas pocas estrellas); encima, el aliento del
// tema (Ámbar brasas, Flor pétalos, Bosque rayos entre las hojas, Mar la marea). Mientras se ve, el tiempo
// avanza 30 veces por segundo y todo se mueve con periodos de minutos; tapado, quieto.
// El viento (03 §6.5): casi siempre calma, con muy pocas partículas. Cada uno a cuatro minutos llega
// algo distinto: caen o suben muchas (hojas), corre el viento, o no pasa nada; al abrirse una ventana, a
// veces, un soplo corto. Sin rachas: la vista previa de un tema y «¿Qué haremos hoy?» (siempre llenas).
import QtQuick
import Quickshell.Hyprland
import qs.comun

ShaderEffect {
    id: s
    property real sol: Tema.sol
    property string clima: Tema.clima
    property int semillaDia: 1
    property bool vivo: true
    property int minuto: Tema.minuto
    property string estiloNombre: Tema.estiloFondo
    property bool serenoActivo: Tema.modoSereno
    property color tinteEntorno: Tema.acento
    property real fuerzaTinte: 0
    // el aliento del tema (03 §6.5). Al cambiar de tema no se funde aquí: el fondo ya cruza
    // la escena vieja con la nueva (Fondo.qml)
    property string paisaje: Tema.paisaje
    readonly property int _aliento: ({ tierra: 0, pradera: 1, bosque: 2, mar: 3 })[paisaje] ?? -1
    property real pBrasas: _aliento === 0 ? 1 : 0
    property real pPetalos: _aliento === 1 ? 1 : 0
    property real pRayos: _aliento === 2 ? 1 : 0
    property real pMarea: _aliento === 3 ? 1 : 0

    property real t: (semillaDia % 13) * 37.0

    // ── el viento ──
    property bool rachas: true
    property real _rafaga: 0
    readonly property real rafaga: rachas ? _rafaga : 1   // cuántas partículas del aliento se ven
    property real viento: 0                     // cuánto sopla ahora (0–1)
    property real desvio: 0                     // lo que ya empujó: crece solo mientras sopla
    readonly property bool _conRachas: rachas && vivo && visible && !Tema.reducido && Tema.nivel !== "ninguno"
    property double _ultima: 0
    property real _r: 0; property real _v: 0; property int _dura: 0
    function _racha(r, v, dura) {
        if (racha.running) return
        _r = r; _v = v; _dura = dura; _ultima = Date.now()
        racha.restart()
    }
    function _azar(a, b) { return a + Math.random() * (b - a) }
    Timer {   // la próxima: entre 1 y 3.2 veces «racha»; cuatro de cada diez, hojas; tres, viento; tres, nada
        id: proxima
        running: s._conRachas
        interval: Tema.espera("racha") * s._azar(0.5, 1.6)   // la primera llega antes
        onTriggered: {
            const d = Tema.espera("racha_dura") * s._azar(0.6, 1.4), x = Math.random()
            if (x < 0.40) s._racha(1, 0.18, d)
            else if (x < 0.70) s._racha(0.55, 1, d)
            interval = Tema.espera("racha") * s._azar(1, 3.2)
            restart()
        }
    }
    Connections {   // al abrirse una ventana, a veces, un soplo corto (nunca dos seguidos)
        target: Hyprland
        enabled: s._conRachas
        function onRawEvent(ev) {
            if (ev.name === "openwindow" && Date.now() - s._ultima > 25000 && Math.random() < 0.5)
                s._racha(0.6, 0.5, Tema.espera("racha_dura") * 0.4)
        }
    }
    SequentialAnimation {
        id: racha
        paused: running && !s.vivo && s.ritmo <= 0.001   // quieto el fondo, la racha espera donde iba
        ParallelAnimation {
            NumberAnimation { target: s; property: "_rafaga"; to: s._r; duration: Tema.tiempo("racha_sube"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
            NumberAnimation { target: s; property: "viento"; to: s._v; duration: Tema.tiempo("racha_sube"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
        }
        PauseAnimation { duration: s._dura }
        ParallelAnimation {
            NumberAnimation { target: s; property: "_rafaga"; to: 0; duration: Tema.tiempo("racha_baja"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
            NumberAnimation { target: s; property: "viento"; to: 0; duration: Tema.tiempo("racha_baja"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
        }
    }
    // avanza 30 veces por segundo según el reloj real: a 8 por segundo las cintas
    // saltaban unos 4 px y se veía entrecortado; a 30, cada paso es de un píxel o menos y se ve
    // continuo. A 60 la gráfica gastaba 11 W más que quieto; a 30, unos 4
    // Al dejar de verse (otra pantalla, una ventana encima) no se congela de golpe: el paso se
    // frena en «atmosfera» y luego se detiene del todo; al volver, arranca igual de suave
    property real ritmo: vivo ? 1 : 0
    Behavior on ritmo { NumberAnimation { duration: Tema.tiempo("atmosfera"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") } }
    property double _antes: 0
    Timer {
        interval: 33; repeat: true; running: s.visible && (s.vivo || s.ritmo > 0.001)
        onRunningChanged: s._antes = Date.now()
        onTriggered: {
            const ahora = Date.now()
            const dt = Math.min((ahora - s._antes) / 1000, 0.1) * s.ritmo
            s.t = (s.t + dt) % 40000
            if (s.viento > 0.001) s.desvio = (s.desvio + dt * s.viento * 0.075) % 40000
            s._antes = ahora
        }
    }

    property size tam: Qt.size(width, height)
    // el sol cruza de izquierda (7:00) a derecha (19:00); la luna, igual de noche
    readonly property real _hora: minuto / 60
    property real solX: 0.12 + 0.76 * Math.max(0, Math.min(1, (((noche > 0.5 ? _hora + 12 : _hora) % 24) - 7) / 12))
    property real solY: 0.78 - 0.56 * Math.max(0, Math.sin(Math.min(1, Math.abs(sol) / 55) * Math.PI / 2))
    property real noche: Tema._suave((6 - sol) / 12)
    property real crep: Tema._suave(1 - Math.abs(sol) / 6)
    property real gris: clima === "ninguno" ? 0 : (clima === "nublado" ? 0.45 : clima === "lluvia" ? 0.6 : clima === "tormenta" ? 0.75 : 0)
    property real semilla: (semillaDia % 97) * 1.375   // en octavos: comun.glsl
    property real fuerza: Tema.nivel === "ninguno" ? 0.55 : Tema.nivel === "suave" ? 0.8 : 1
    property real estilo: ({ seda: 0, velo: 1, flujo: 2, bruma: 3 })[estiloNombre] ?? 0
    property real climaTipo: clima === "ninguno" ? -1 : (clima === "tormenta" ? 3 : clima === "lluvia" ? 2 : clima === "nublado" ? 1 : (clima === "despejado" ? 0 : -1))
    property bool simple: Tema.simple
    property real calma: simple ? 1 : 0          // Modo simple (03 §6.7): solo el cielo y su luz difusa
    property real estiloAnt: 0
    property real trans: 1.0
    property real sereno: serenoActivo ? 1.0 : 0.0
    // Franja de la mañana (5:30–10:30, 0 el resto del día); el shader la recibe pero hoy no la usa
    property real manana: {
        const h = minuto / 60
        if (h <= 5.5 || h >= 10.5) return 0
        if (h < 7.0) return Tema._suave((h - 5.5) / 1.5)
        if (h > 9.0) return Tema._suave((10.5 - h) / 1.5)
        return 1
    }
    property real _estiloPrev: -1

    NumberAnimation {
        id: animEstilo
        target: s; property: "trans"; from: 0.0; to: 1.0
        duration: Tema.tiempo("cambio_estilo")
        easing.type: Easing.BezierSpline
        easing.bezierCurve: Tema.curva("calma")
        onFinished: s.estiloAnt = s.estilo
    }
    onEstiloChanged: {
        if (_estiloPrev < 0) {
            _estiloPrev = estilo
            estiloAnt = estilo
            trans = 1.0
            return
        }
        if (estilo === _estiloPrev) return
        if (s.vivo && s.visible && !Tema.reducido) {
            estiloAnt = _estiloPrev
            _estiloPrev = estilo
            animEstilo.restart()
        } else {
            _estiloPrev = estilo
            estiloAnt = estilo
            trans = 1.0
        }
    }
    Component.onCompleted: { _estiloPrev = estilo; estiloAnt = estilo; trans = 1.0 }
    readonly property real dia: 1 - noche
    // las miniaturas de los temas pasan la paleta de día de su tema; si no, la del tema actual
    property var paleta: null
    function k(n, d) { return s.paleta && s.paleta[n] ? Qt.color(s.paleta[n]) : d }
    readonly property color _fondo: k("fondo", Tema.fondo)
    readonly property color _velo: k("velo", Tema.velo)
    readonly property color _enc: k("encabezado", Tema.encabezado)
    readonly property color _a: k("acento", Tema.acento)
    readonly property color _a2: k("acento2", Tema.acento2)
    readonly property color _en: k("enlace", Tema.enlace)
    readonly property real _mt: Math.max(0, Math.min(0.28, fuerzaTinte * 0.22))
    readonly property color _base: Tema.mezcla(_fondo, _velo, 0.52)
    // mantiene el carácter oscuro incluso a mediodía para que la lectura sea siempre cómoda
    property color cielo0: Tema.mezcla(_base, _enc, 0.42 + 0.16 * dia)
    property color cielo1: Tema.mezcla(_base, _enc, 0.20)
    property color cielo2: Tema.mezcla(_base, _velo, 0.90)
    property color o1: _mt > 0 ? Tema.mezcla(_a, tinteEntorno, _mt) : _a
    property color o2: _mt > 0 ? Tema.mezcla(_a2, tinteEntorno, _mt * 0.85) : _a2
    property color o3: _en
    property color o4: Tema.mezcla(_a, k("visitado", Tema.visitado), 0.55)
    property color cinta1: Tema.mezcla(_mt > 0 ? Tema.mezcla(_a2, tinteEntorno, _mt * 0.7) : _a2, Tema.blanco, 0.25)
    property color cinta2: Tema.mezcla(_mt > 0 ? Tema.mezcla(_a, tinteEntorno, _mt * 0.8) : _a, _en, 0.35)
    property color sol_: Tema.mezcla(k("brillo_fin", Tema.brilloFin), Tema.blanco, 0.35)
    property color luna: Tema.mezcla(Tema.textoVivo, Tema.enlace, 0.12)
    property color calido: Tema.mezcla(Tema.aviso, Tema.error, 0.35)
    // cielo de los temas con aliento (03 §6.5): hondo arriba, encendido en el horizonte
    property color cArriba: Tema.mezcla(_fondo, _enc, 0.35)
    property color cMedio: _enc
    property color cHorizonte: Tema.mezcla(_enc, Tema.mezcla(_a, _a2, 0.25), 0.30)

    fragmentShader: Qt.resolvedUrl(Tema.modoLite ? "shaders/luz-quieta.frag.qsb" : "shaders/luz.frag.qsb")
}
