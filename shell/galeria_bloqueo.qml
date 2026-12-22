// SPDX-License-Identifier: GPL-3.0-or-later
// Banco de la pantalla de bloqueo: la dibuja sin bloquear nada, con una contraseña de mentira que nunca llega a PAM,
// a muchos tamaños y en todos sus estados, y mide que nada se encime ni se salga. Lo corre pruebas/f09-fondo/bloqueo.sh.
// «AUNORI_BLOQUEO_VER=estado» la deja a la vista en ese estado, sin medir (para mirarla en una pantalla de verdad).
import QtQuick
import Quickshell
import qs.comun
import qs.galeria
import qs.superficies.bloqueo

ShellRoot {
    id: g
    readonly property string ver: Quickshell.env("AUNORI_BLOQUEO_VER") || ""
    ClaveFalsa { id: falsa }
    LazyLoader { active: g.ver !== ""; source: "galeria/VerBloqueo.qml" }   // aparte: sin Wayland (el banco) ese tipo de ventana no existe

    LazyLoader {
        active: g.ver === ""
        FloatingWindow {
            id: w
            implicitWidth: 3840; implicitHeight: 2160
            color: Tema.fondo
            Item { id: marco; Bloqueo { id: v; anchors.fill: parent; clave: falsa; pantalla: "prueba" } }
            readonly property var tamanos: [[1280, 800], [1366, 768], [1024, 768], [1280, 720], [1600, 900], [1920, 1080], [2560, 1440], [3440, 1440], [1080, 1920], [3840, 2160]]
            readonly property var estados: ["", "puntos", "larga", "comprobando", "mal", "espera", "otra"]
            property int casos: 0
            property int malos: 0
            function caja(x) { const r = x.mapToItem(marco, Qt.rect(0, 0, x.width, x.height)); return { x: r.x, y: r.y, r: r.x + r.width, b: r.y + r.height } }
            function medir(caso) {
                casos++
                const enOtra = falsa.pantalla !== v.pantalla || !v.atenta, estan = v.piezas.filter(x => x.quien.visible && x.quien.opacity > 0.9).map(x => x.n)
                const mal = [], z = v.piezas.filter(x => x.quien.visible && x.quien.opacity > 0.01 && x.quien.height > 0).map(x => Object.assign({ n: x.n }, caja(x.quien)))
                z.forEach(a => { if (a.x < -0.5 || a.y < -0.5 || a.r > marco.width + 0.5 || a.b > marco.height + 0.5) mal.push(a.n + " se sale: " + [a.x, a.y, a.r, a.b].map(Math.round)) })
                for (let i = 0; i < z.length; i++) for (let k = i + 1; k < z.length; k++) {
                    const a = z[i], b = z[k]
                    if (a.x < b.r - 0.5 && b.x < a.r - 0.5 && a.y < b.b - 0.5 && b.y < a.b - 0.5) mal.push(a.n + " encima de " + b.n)
                }
                // en la pantalla que se usa está la tarjeta (y sus botones); en las demás, no: al volver, vuelve
                for (const n of ["tarjeta", "botones"]) if ((estan.indexOf(n) >= 0) === enOtra) mal.push(n + (enOtra ? " sobra" : " falta"))
                if (estan.indexOf("reloj") < 0 || (!v.minimo && estan.indexOf("aparatos") < 0)) mal.push("falta el reloj o los aparatos")
                if (mal.length) { malos++; if (malos <= 12) console.log("BLOQUEO mal [" + caso + "] " + mal.join("; ")) }
            }
            property int i: -1
            Timer {
                interval: 40; repeat: true; running: true
                onTriggered: {
                    const n = w.tamanos.length * w.estados.length * 2
                    if (w.i >= 0) w.medir([marco.width, marco.height, w.estados[w.i % w.estados.length] || "vacío", v.proximo ? "con agenda" : "sin agenda"].join(" "))
                    if (++w.i >= n) { stop(); console.log("BLOQUEO " + w.casos + " casos, " + w.malos + " mal"); Qt.quit(); return }
                    const t = w.tamanos[Math.floor(w.i / w.estados.length) % w.tamanos.length]
                    marco.width = t[0]; marco.height = t[1]
                    v.proximo = w.i >= n / 2 ? "15:59 · Un título de clase bastante más largo de lo normal" : ""
                    falsa.poner(w.estados[w.i % w.estados.length])
                }
            }
            Timer { interval: 40000; running: true; onTriggered: { console.log("BLOQUEO tarde"); Qt.quit() } }
        }
    }
}
