// SPDX-License-Identifier: GPL-3.0-or-later
// Banco de prueba de la barra (05 §2.5): la dibuja sin ventana a la vista con datos inventados, a muchos
// anchos y con muchas combinaciones de grupos, escritorios, apps, música y letra, y mide lo que se ve. Lo corre
// pruebas/f06-barras/barra.sh. «AUNORI_BARRA_FOTO=carpeta» guarda además una hoja con los casos típicos.
import QtQuick
import Quickshell
import qs.comun
import qs.superficies.barra

ShellRoot {
    FloatingWindow {
        id: w
        implicitWidth: 2600; implicitHeight: 1100
        color: Tema.fondo
        readonly property string foto: Quickshell.env("AUNORI_BARRA_FOTO") || ""
        Item {
            id: lienzo; width: 2600; height: 1100
            CuerpoBarra { id: barra; x: 10; y: 10; height: 40; width: 1268; pantalla: "prueba"; ventana: null }
        }
        readonly property var siglas: ["ALG", "FIS", "MDR", "WWW", "QUI", "HIS", "ING", "BIO", "EST", "GEO", "CAL", "LIT"]
        readonly property var clases: ["firefox", "kitty", "org.kde.dolphin", "code"]
        // grupos: cuántos · escritorios del activo · apps: por escritorio · activo: qué lugar
        function mapa(grupos, escritorios, apps, activo) {
            const gs = []
            for (let i = 0; i < grupos; i++) {
                const n = i === activo ? escritorios : 1 + i % 3
                gs.push({ posicion: i + 1, sigla: siglas[i % 12], escritorios: Array.from({ length: n }, (_, k) => k + 1),
                          apps: Array.from({ length: n }, () => clases.slice(0, apps)) })
            }
            gs.push({ posicion: 0, sigla: "Li", escritorios: [1], apps: [clases.slice(0, apps)] })
            return { nombre: "prueba", indice: 0, entorno: 1, grupos: gs,
                     lugar: activo < 0 ? { tipo: "inicio" } : { tipo: "grupo", posicion: activo + 1, escritorio: Math.max(1, Math.ceil(escritorios / 2)) } }
        }
        property int malos: 0
        property int casos: 0
        property var peores: ({})
        function medir(caso) {
            casos++
            const iz = barra.izquierda, isla = barra.isla, de = barra.derecha, mal = []
            const finIz = iz.x + iz.width, iniDe = de.x
            const l = (barra.width - isla.width) / 2, r = l + isla.width
            if (finIz > l - 4) mal.push("la izquierda llega a " + Math.round(finIz) + " y la isla empieza en " + Math.round(l))
            if (iniDe < r + 4) mal.push("la derecha empieza en " + Math.round(iniDe) + " y la isla termina en " + Math.round(r))
            if (iz.x < 0 || de.x + de.width > barra.width + 0.5) mal.push("se sale de la barra")
            // lo calculado y lo que se ve tienen que coincidir
            if (Math.abs(iz.width - iz.anchos[iz.nivel]) > 1.5 && iz.nivel < iz.anchos.length - 1) mal.push("izquierda: calculado " + iz.anchos[iz.nivel] + ", se ve " + iz.width)
            if (Math.abs(de.width - de.anchos[de.nivel]) > 1.5) mal.push("derecha: calculado " + de.anchos[de.nivel] + ", se ve " + de.width)
            if (Math.abs(isla.width - isla.anchos[isla.nivel]) > 1.5) mal.push("isla: calculado " + isla.anchos[isla.nivel] + ", se ve " + isla.width)
            // el grupo activo siempre está
            const activo = (barra.mapa.lugar || {}).tipo === "grupo"
            if (activo && !iz.children.some(c => c.activo === true && c.visible && c.datos && c.datos.posicion > 0)) mal.push("no se ve el grupo activo")
            peores["i" + isla.nivel + " l" + iz.nivel + " r" + de.nivel] = (peores["i" + isla.nivel + " l" + iz.nivel + " r" + de.nivel] || 0) + 1
            if (mal.length) { malos++; if (malos <= 12) console.log("BARRA mal [" + caso + "] " + mal.join("; ")) }
        }
        readonly property var pruebas: {
            const l = []
            for (const ancho of [708, 900, 948, 1012, 1268, 1354, 1524, 1908, 2548])
                for (const [g, e] of [[0, 1], [1, 1], [3, 5], [5, 3], [8, 9], [12, 4]])
                    for (const a of [0, 2, 3])
                        for (const activo of [-1, 0, g - 1]) if (activo < g && (activo >= 0 || a === 0)) l.push({ ancho: ancho, g: g, e: e, a: a, activo: activo })
            return l
        }
        property int i: 0
        Timer {   // la prueba pone el Modo lite (sin animaciones): con dos cuadros ya está todo en su lugar
            interval: 36; repeat: true; running: true
            onTriggered: {
                if (w.i > 0) { const p = w.pruebas[w.i - 1]; w.medir(p.ancho + " px, " + p.g + " grupos, " + p.e + " escritorios, " + p.a + " apps, activo " + p.activo) }
                if (w.i >= w.pruebas.length) {
                    stop()
                    console.log("BARRA " + w.casos + " casos, " + w.malos + " mal · niveles " + JSON.stringify(w.peores))
                    if (w.foto) hoja.start(); else Qt.quit()
                    return
                }
                const p = w.pruebas[w.i++]
                barra.width = p.ancho; barra.mapa = w.mapa(p.g, p.e, p.a, p.activo)
            }
        }
        Timer {
            id: hoja; interval: 60; repeat: true
            property int k: 0
            readonly property var casos: [[1268, 2, 3, 2, 0], [1268, 5, 3, 2, 1], [1268, 8, 5, 2, 3], [1268, 12, 9, 2, 5], [948, 5, 5, 2, 1], [708, 8, 9, 2, 3], [1908, 8, 9, 3, 2]]
            onTriggered: {
                if (k > 0) { const n = k - 1; stop(); barra.grabToImage(r => { r.saveToFile(w.foto + "/barra-" + n + ".png"); if (n + 1 >= casos.length) Qt.quit(); else hoja.start() }, Qt.size(barra.width * 2, 80)) }
                if (k >= casos.length) return
                const c = casos[k++]
                if (k === 1) { barra.width = c[0]; barra.mapa = w.mapa(c[1], c[2], c[3], c[4]) } else sig.c = c
            }
        }
        Timer { id: sig; property var c: null; interval: 40; onCChanged: restart(); onTriggered: { barra.width = c[0]; barra.mapa = w.mapa(c[1], c[2], c[3], c[4]) } }
        Timer { interval: 60000; running: true; onTriggered: { console.log("BARRA tarde"); Qt.quit() } }
    }
}
