// SPDX-License-Identifier: GPL-3.0-or-later
// Banco de prueba del muelle (05 §8): lo dibuja sin ventana a la vista con apps y juegos inventados, a varios anchos
// y con la lupa en las orillas y en medio, y mide que nada se salga ni se pierda. Lo corre
// pruebas/f06-barras/muelle.sh. «AUNORI_MUELLE_FOTO=archivo» guarda una hoja con los casos típicos.
import QtQuick
import Quickshell
import qs.comun
import qs.superficies.muelle

ShellRoot {
    FloatingWindow {
        id: w
        implicitWidth: 2600; implicitHeight: 200
        color: Tema.fondo
        Item {
            id: lienzo; width: 2600; height: 120
            Rectangle { anchors.fill: parent; color: Tema.mezcla(Tema.fondo, Tema.acento, 0.12) }
            CuerpoMuelle { id: muelle; height: 120; width: anchoPantalla; pantalla: "prueba"; mapa: ({ entorno: 1, lugar: { tipo: "libre" } }) }
        }
        function apps(n, juegos) { return Array.from({ length: n }, (_, i) => juegos ? { id: "", nombre: "Juego " + i, app: "", juego: { id: "j" + i, nombre: "Juego " + i, icono: "applications-games" } }
                                                                                       : { id: "", nombre: "App " + i, app: "app" + i, clave: "app" + i }) }
        readonly property var pruebas: {
            const l = []
            for (const ancho of [800, 1024, 1280, 1366, 1920, 2560])
                for (const n of [0, 1, 6, 14, 20, 24, 30, 38, 60])
                    for (const x of [null, 0, 0.5, 1]) l.push({ ancho: ancho, n: n, x: x, tramo: n % 4 === 2 ? 3 : 0, juegos: n > 20 ? n - 12 : 0 })
            return l
        }
        property int i: -1
        property int malos: 0
        function medir(p) {
            const c = muelle.capsula, mal = [], total = p.n + p.tramo
            const l = c.x, r = c.x + c.width, orilla = p.x === null ? 10 : 0
            if (l < orilla - 0.5 || r > p.ancho - orilla + 0.5) mal.push("se sale: " + Math.round(l) + "…" + Math.round(r))
            if (muelle.visibles.length + muelle.resto.length !== total) mal.push("faltan: " + muelle.visibles.length + "+" + muelle.resto.length + " de " + total)
            if (muelle.u * 44 < 29.9) mal.push("íconos de " + (muelle.u * 44))
            if (p.x === null && Math.abs(c.width - muelle.anchoReposo) > 1.5) mal.push("calculado " + muelle.anchoReposo + ", se ve " + c.width)
            if (muelle.resto.length && muelle.u > 0.70) mal.push("esconde apps y todavía podía encoger")
            if (mal.length) { malos++; if (malos <= 10) console.log("MUELLE mal [" + JSON.stringify(p) + "] " + mal.join("; ")) }
        }
        function siguiente() {
            if (i >= 0) medir(pruebas[i])
            if (++i >= pruebas.length) { console.log("MUELLE " + pruebas.length + " casos, " + malos + " mal"); fotos.empezar(); return }
            poner(pruebas[i]); reloj.restart()
        }
        function poner(p) {
            muelle.anchoPantalla = p.ancho; muelle.apps = apps(p.n - p.juegos, false); muelle.juegos = apps(p.juegos, true); muelle.tramo = apps(p.tramo, false)
            muelle.mezcla = p.x === null ? 0 : 1
            muelle.punteroX = p.x === null ? 0 : (p.x - 0.5) * muelle.anchoReposo
        }
        Timer { id: reloj; interval: 20; onTriggered: w.siguiente() }
        Timer { interval: 700; running: true; onTriggered: w.siguiente() }
        QtObject {
            id: fotos
            readonly property var casos: [{ ancho: 1280, n: 5, x: null, tramo: 3, juegos: 0 }, { ancho: 1280, n: 26, x: null, tramo: 0, juegos: 18 }, { ancho: 1280, n: 26, x: 0.4, tramo: 0, juegos: 18 }, { ancho: 1280, n: 60, x: null, tramo: 0, juegos: 52 }]
            property int k: 0
            readonly property string donde: Quickshell.env("AUNORI_MUELLE_FOTO") || ""
            function empezar() { if (donde === "") Qt.quit(); else { w.poner(casos[0]); toma.restart() } }
        }
        Timer {
            id: toma; interval: 700
            onTriggered: lienzo.grabToImage(r => { r.saveToFile(fotos.donde.replace(".png", "-" + fotos.k + ".png")); if (++fotos.k >= fotos.casos.length) Qt.quit(); else { w.poner(fotos.casos[fotos.k]); toma.restart() } }, Qt.size(5200, 240))
        }
        Timer { interval: 40000; running: true; onTriggered: { console.log("MUELLE no terminó"); Qt.quit() } }
    }
}
