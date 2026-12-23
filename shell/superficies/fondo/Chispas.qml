// SPDX-License-Identifier: GPL-3.0-or-later
// El velo y las chispas de «¿Qué haremos hoy?» sobre el fondo (05 §19): todo lo pinta un shader
// (shaders/chispas.frag); aquí solo se suavizan, unas 60 veces por segundo, el puntero (que aparta
// las chispas y deja estela), cuánto rodean la tarjeta elegida y la marea de su color. Se pinta a
// la resolución lógica (no a la de los píxeles físicos) y solo existe mientras dura la llegada.
import QtQuick
import qs.comun

Item {
    id: c
    property string pantalla: ""
    readonly property bool viva: Llegada.velo > 0.001 || Llegada.chispasVivas
    visible: viva

    property real t: 0
    property real rx: -9999; property real ry: -9999; property real rs: 0
    property real junta: 0
    property real tinte: 0
    property real cx: 0; property real cy: 0; property real cw: 0; property real ch: 0
    property real chispas: 0
    property double _antes: 0

    function acercar(k, dt) { return 1 - Math.pow(1 - k, dt) }
    function paso() {
        const ahora = Date.now(), dt = Math.min(3, (ahora - (_antes || ahora)) / 16.667)
        _antes = ahora
        t = Llegada.ahora()
        // el puntero: solo en esta pantalla, y no mientras se entra
        const r = Llegada.raton, aqui = r.pantalla === c.pantalla && r.dentro && Llegada.tEntrar < 0
        if (aqui && rs < 0.01) { rx = r.x; ry = r.y }
        if (aqui) { const q = acercar(0.09, dt); rx += (r.x - rx) * q; ry += (r.y - ry) * q }
        rs += ((aqui ? 1 : 0) - rs) * acercar(aqui ? 0.07 : 0.025, dt)
        // rodear la tarjeta: entra en 1.4 s y se suelta en 1 s; la tarjeta se sigue si cambia
        const enEsta = Llegada.pantalla === c.pantalla
        junta = Math.max(0, Math.min(1, junta + (Llegada.junta && enEsta ? dt * 16.667 / 1400 : -dt * 16.667 / 1000)))
        tinte = Math.max(0, Math.min(1, tinte + (Llegada.tinte && enEsta ? 1 : -1) * dt * 16.667 / 1400))
        const R = Llegada.rect
        if (junta <= 0.001 || cw === 0) { cx = R.x; cy = R.y; cw = R.width; ch = R.height }
        else { const q = acercar(0.12, dt); cx += (R.x - cx) * q; cy += (R.y - cy) * q; cw += (R.width - cw) * q; ch += (R.height - ch) * q }
        chispas += ((Llegada.chispasVivas && Llegada.conChispas ? 1 : 0) - chispas) * acercar(0.05, dt)
    }
    // sin chispas (Modo lite, movimiento reducido, ahorro) solo queda el velo, que no necesita reloj
    Timer { interval: 16; repeat: true; running: c.viva && (Llegada.conChispas || c.chispas > 0.001); onRunningChanged: c._antes = 0; onTriggered: c.paso() }

    ShaderEffect {
        id: s
        anchors.fill: parent
        property size tam: Qt.size(width, height)
        property real t: c.t
        property real celda: Math.max(38.08, Math.sqrt(width * height / 1100))   // ~1100 chispas, no más
        property real velo: Llegada.velo
        property real chispas: c.chispas
        property real junta: c.junta
        property real tinte: c.tinte
        property real tEntrar: Llegada.tEntrar
        property vector4d raton: Qt.vector4d(c.rx, c.ry, c.rs, 0)
        property vector4d rect: Qt.vector4d(c.cx, c.cy, c.cw, c.ch)
        property vector4d origen: Qt.vector4d(Llegada.origen.x, Llegada.origen.y, 0, 0)
        property color colBase: Tema.acento
        property color colEnt: Llegada.colEnt
        property color colBrillo: Tema.brilloFin
        property color colVelo: Tema.velo
        fragmentShader: Qt.resolvedUrl("shaders/chispas.frag.qsb")
        // sin shaders (una máquina virtual sin aceleración): el velo solo, sin chispas
        visible: status !== ShaderEffect.Error
        layer.enabled: true
        layer.smooth: true
        layer.textureSize: Qt.size(Math.ceil(width), Math.ceil(height))
    }
    Rectangle { anchors.fill: parent; visible: s.status === ShaderEffect.Error; color: Tema.velo; opacity: 0.5 * Llegada.velo }
}
