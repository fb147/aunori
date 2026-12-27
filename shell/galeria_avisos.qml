// SPDX-License-Identifier: GPL-3.0-or-later
// Banco de prueba de los avisos (05 §5): una app manda uno de baja urgencia y luego dos más, uno normal y uno efímero
// («Color copiado»). Se dibujan sus banners de verdad y se espera a que se vayan solos; después se borran del centro los
// que se quedaron. Escribe cuántos hay en cada sitio y si alguno pidió sonar. Lo corre pruebas/f08-paneles/avisos.sh en su propio bus de sesión, sin ventana a la vista ni sonido.
import QtQuick
import Quickshell
import qs.comun
import qs.superficies.avisos

ShellRoot {
    FloatingWindow {
        id: w
        implicitWidth: 460; implicitHeight: 500
        color: Tema.fondo
        function decir(que) { console.log("AVISOS " + que + " banners=" + Avisos.banners.length + " centro=" + Avisos.lista.map(x => x.titulo).join(",") + " memoria=" + Avisos.retenidos + " suena=" + (Avisos._ultimoSonido > 0)) }
        CuerpoBanners { id: cuerpo; pantalla: Quickshell.screens[0]; origen: Qt.point(px, py) }
        property bool vistos: false
        property real desde: 0
        property bool bajo: false
        function mandar(orden) { Quickshell.execDetached(["sh", "-c", orden]) }
        Connections { target: Avisos; function onBannersChanged() {
            if (Avisos.banners.length === 1 && !w.bajo) { w.bajo = true; w.decir("bajo"); w.mandar("notify-send -a Prueba 'Se queda' 'hasta borrarlo'; notify-send -a Prueba -t 1500 'Efímero' 'se va'") }
            if (Avisos.banners.length === 3 && !w.vistos) { w.vistos = true; w.desde = Date.now(); w.decir("llegaron") }
            if (Avisos.banners.length === 0 && w.vistos) { console.log("AVISOS cada uno a su hora=" + (Date.now() - w.desde < 8000)); solos.start() } } }
        Timer { interval: 300; running: true; onTriggered: w.mandar("notify-send -a Prueba -u low 'Callado' 'sin sonido'") }
        Timer { id: solos; interval: 400; onTriggered: { w.decir("solos"); Avisos.lista.slice().forEach(x => Avisos.borrar(x)); fin.start() } }
        Timer { id: fin; interval: 300; onTriggered: { w.decir("borrado"); Qt.quit() } }
        Timer { interval: 19000; running: true; onTriggered: { w.decir("tarde"); Qt.quit() } }
    }
}
