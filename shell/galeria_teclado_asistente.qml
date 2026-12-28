// SPDX-License-Identifier: GPL-3.0-or-later
// La tarjeta del asistente solo con el teclado (05 §20), fuera de pantalla y con teclas de mentira: la corre
// pruebas/f18-asistente/teclado.sh. Lo que manda queda en el archivo que escribe el «aunori-asistente» falso.
import QtQuick
import QtTest
import Quickshell
import qs.comun
import qs.controles
import qs.superficies.asistente

ShellRoot {
    FloatingWindow {
        id: w
        implicitWidth: 480; implicitHeight: 700
        QtObject {
            id: d
            property string estado: "respuesta"; property string nombre: "Nori"; property string enPalabras: ""; property string texto: "abre Zen"
            property string decir: Array(40).fill("Una respuesta larga que no cabe.").join(" "); property string aviso: ""
            property var pasos: [{ orden: "x", ok: true, mensaje: "Volumen: 10 %", registro: "r1", deshacible: true }]
            property var pendiente: []; property real nivel: 0; property bool trabajando: false; property bool dictando: false; property bool oye: false
            property bool oyendo: true; property real cierre: 0; property string mirando: ""; property bool firme: false; property bool oigo: false; property int seguro: 0
            property var deshechos: ({}); property bool escribiendo: true; property var dichos: ["qué hora es", "abre Zen"]; property var guia: ({}); property int vez: 0
        }
        CuerpoAsistente { id: c; x: 20; y: 20; d: d }
        Timer { id: arranca; property bool ya: false; running: true; interval: 400; onTriggered: ya = true }
        TestCase {
            id: t
            when: arranca.ya
            function campo(i) { if (i instanceof Campo) return i; for (const h of i.children || []) { const r = campo(h); if (r) return r } return null }
            function foco() { return c.Window.activeFocusItem }
            property int bien: 0
            property int van: 0
            function es(que, si) { van++; if (si) bien++; else console.info("  falla:", que) }
            function tab(atras) { atras ? keyClick(Qt.Key_Backtab, Qt.ShiftModifier) : keyClick(Qt.Key_Tab) }
            function test_todo() {
                const q = campo(c)
                w.contentItem.Window.window.requestActivate(); wait(100)
                es("al abrirse, el cuadro tiene el teclado", q.foco && c.conTeclado)
                keyClick("h"); keyClick("i"); es("se escribe", q.texto === "hi")
                keyClick(Qt.Key_Up); es("↑ trae lo último", q.texto === "abre Zen")
                keyClick(Qt.Key_Up); keyClick(Qt.Key_Up); es("y se detiene en lo primero", q.texto === "qué hora es")
                keyClick(Qt.Key_Down); keyClick(Qt.Key_Down); es("↓ regresa a lo que se escribía", q.texto === "hi")
                keyClick(Qt.Key_Escape); es("Esc borra lo escrito, sin cerrar", q.texto === "" && q.foco)
                tab(); es("Tab va a un botón y la tarjeta conserva el teclado", !q.foco && c.conTeclado && foco() instanceof Boton)
                const uno = foco(); tab(); tab(true); es("Mayús + Tab regresa", foco() === uno)
                keyClick(Qt.Key_Escape); es("Esc en un botón regresa al cuadro", q.foco)
                tab(); keyClick("z"); es("escribir en un botón es escribirle", q.foco && q.texto === "z"); q.texto = ""
                tab(true); es("hacia atrás también sale del cuadro", c.conTeclado && !q.foco); keyClick(Qt.Key_Escape)
                keyClick(Qt.Key_F1); es("F1 enseña las teclas", c.verTeclas); keyClick(Qt.Key_Escape); es("y Esc las quita antes de cerrar", !c.verTeclas)
                d.guia = { id: "g", paso: 2, de: 5, abre: "web", texto: "Haz esto" }; wait(50)
                const vistos = []; for (let i = 0; i < 8; i++) { tab(); if (foco() instanceof Boton && !vistos.includes(foco().texto)) vistos.push(foco().texto) }
                es("Tab recorre los botones de la guía", ["Listo", "Atrás", "Dejar la guía"].every(x => vistos.includes(x)))
                while (!(foco() instanceof Boton && foco().texto === "Listo")) tab()
                keyClick(Qt.Key_Return); d.estado = "pensando"; d.vez++; wait(60)
                es("si el botón se apaga, el teclado vuelve al cuadro", q.foco)
                d.guia = ({}); d.estado = "confirmando"; d.pendiente = ["vaciar la papelera"]; wait(50)
                let n = 0; while (!(foco() instanceof Boton && foco().texto.startsWith("No")) && n++ < 9) tab()
                keyClick(Qt.Key_Return); es("la confirmación se contesta con Tab y Enter", n < 9)
                d.estado = "respuesta"; d.vez++; keyClick(Qt.Key_Escape); wait(50)
                keyClick(Qt.Key_Z, Qt.ControlModifier); keyClick(Qt.Key_R, Qt.ControlModifier); keyClick(Qt.Key_N, Qt.ControlModifier); keyClick(Qt.Key_C, Qt.ControlModifier)
                keyClick("o"); keyClick("k"); keyClick(Qt.Key_Return); es("Enter lo manda y limpia el cuadro", q.texto === "")
                wait(400)
                console.info("teclado:", bien, "de", van)
                Qt.quit()
            }
        }
    }
}
