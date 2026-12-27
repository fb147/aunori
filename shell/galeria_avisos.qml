// SPDX-License-Identifier: GPL-3.0-or-later
// Banco de prueba de los avisos (05 §5): una app manda dos, uno normal y uno efímero («Color copiado»). Se dibujan
// sus banners de verdad y se espera a que se vayan solos; después se borra del centro el que se quedó. Escribe cuántos
// hay en cada sitio. Lo corre pruebas/f08-paneles/avisos.sh en su propio bus de sesión, sin ventana a la vista ni sonido.
import QtQuick
import Quickshell
import qs.comun
import qs.superficies.avisos

ShellRoot {
    FloatingWindow {
        id: w
        implicitWidth: 400; implicitHeight: 400
        color: Tema.fondo
        function decir(que) { console.log("AVISOS " + que + " banners=" + Avisos.banners.length + " centro=" + Avisos.lista.map(x => x.titulo).join(",") + " memoria=" + Avisos.retenidos) }
        Column {                    // lejos de la esquina: ahí empieza el puntero, y encima de un banner detiene su reloj
            x: 20; y: 60
            Repeater { model: Avisos.banners
                Banner { required property var modelData; aviso: modelData; width: 360 } }
        }
        property bool vistos: false
        Connections { target: Avisos; function onBannersChanged() {
            if (Avisos.banners.length === 2 && !w.vistos) { w.vistos = true; w.decir("llegaron") }
            if (Avisos.banners.length === 0 && w.vistos) solos.start() } }
        Timer { interval: 300; running: true; onTriggered: Quickshell.execDetached(["sh", "-c", "notify-send -a Prueba 'Se queda' 'hasta borrarlo'; notify-send -a Prueba -t 1500 'Efímero' 'se va'"]) }
        Timer { id: solos; interval: 400; onTriggered: { w.decir("solos"); Avisos.lista.slice().forEach(x => Avisos.borrar(x)); fin.start() } }
        Timer { id: fin; interval: 300; onTriggered: { w.decir("borrado"); Qt.quit() } }
        Timer { interval: 15000; running: true; onTriggered: { w.decir("tarde"); Qt.quit() } }
    }
}
