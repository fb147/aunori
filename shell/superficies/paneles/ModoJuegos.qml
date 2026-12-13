// SPDX-License-Identifier: GPL-3.0-or-later
// Modo juegos: pasar al núcleo de Easy Anti-Cheat (Fortnite y otros juegos con
// antitrampas) o volver al de trabajo. Cambiar es reiniciar: el motor cambia el orden de arranque
// (aunori-raiz «arranque») y reinicia cerrando las apps con cuidado. Lo abre la barra (en modo juegos),
// un lanzador con Easy Anti-Cheat abierto en modo trabajo, y Ajustes › Energía.
import QtQuick
import Quickshell.Widgets
import qs.comun
import qs.controles

Column {
    id: m
    spacing: 14
    readonly property var mj: Estado.modoJuegos || ({})
    readonly property bool activo: !!mj.activo
    property bool seguro: false                // reiniciar pide un segundo toque
    Timer { id: olvido; interval: 6000; onTriggered: m.seguro = false }
    function cambiar(juegos, reiniciar) {
        Estado.ordenLuego(["juegos", "modo", juegos ? "sí" : "no"].concat(reiniciar ? [] : ["sin-reiniciar"]).concat(["--confirmado"]),
            (ok, msg) => { if (!ok && msg) Avisos.propio(msg, "", null, "Modo juegos"); Estado.releerJuegos() })
        if (reiniciar === false) return
        Estado.panel = null
    }

    Row {
        spacing: 12
        Rectangle {
            width: 44; height: 44; radius: 14
            gradient: Gradient { GradientStop { position: 0; color: Tema.alfa(Tema.acento, 0.55) } GradientStop { position: 1; color: Tema.alfa(Tema.acento2, 0.45) } }
            Icono { anchors.centerIn: parent; nombre: "mando"; lado: 22; color: Tema.sobreAcento }
        }
        Column {
            anchors.verticalCenter: parent.verticalCenter
            Texto { text: "Modo juegos"; estilo: "titulo_panel"; color: Tema.textoFuerte }
            Texto { text: m.activo ? "Activo" : "Apagado: estás en modo trabajo"; estilo: "meta"; color: Tema.textoSecundario }
        }
    }

    Texto {
        width: parent.width; wrapMode: Text.WordWrap; estilo: "base"; color: Tema.textoSecundario
        text: m.activo
            ? "Fortnite y los juegos con Easy Anti-Cheat funcionan. Mientras dure no hay hibernación: al cerrar la tapa, el equipo se suspende."
              + (m.mj.fijo ? " Sigue así aunque reinicies, hasta que lo quites." : " Al reiniciar vuelves a modo trabajo.")
            : (Estado.juegosApp.startsWith("juego:") ? "Este juego usa Easy Anti-Cheat: solo abre en modo juegos. "
               : Estado.juegosApp ? "Este lanzador tiene juegos con Easy Anti-Cheat, como Fortnite, que solo abren en modo juegos. " : "")
              + "Modo juegos reinicia el equipo en el núcleo de Easy Anti-Cheat y se queda así hasta que lo quites desde la barra."
    }
    // cuáles de sus juegos lo piden, con su ícono
    readonly property var conEac: Estado.juegos.filter(j => j.eac)
    Flow {
        visible: m.conEac.length > 0; width: parent.width; spacing: 8
        Texto { text: m.activo ? "Ya abren:" : "Lo necesitan:"; estilo: "meta"; color: Tema.textoSecundario }
        Repeater {
            model: m.conEac.slice(0, 4)
            Row { required property var modelData; spacing: 6
                IconoImagen { width: 22; height: 22; source: Estado.iconoJuego(parent.modelData); anchors.verticalCenter: parent.verticalCenter }
                Texto { anchors.verticalCenter: parent.verticalCenter; text: parent.modelData.nombre; estilo: "meta"; font.weight: 600; color: Tema.textoFuerte } }
        }
    }
    Texto {
        visible: m.seguro; width: parent.width; wrapMode: Text.WordWrap; estilo: "meta"; color: Tema.textoFuerte
        text: "Se cierran tus apps con cuidado; si alguna pide guardar, no se reinicia."
    }

    Flow {
        width: parent.width; spacing: 8
        Boton {
            enabled: !!m.mj.disponible
            texto: m.seguro ? "Sí, reiniciar" : (m.activo ? "Volver a modo trabajo" : "Reiniciar en modo juegos")
            tipo: m.seguro ? "peligro" : "principal"
            onPulsado: if (m.seguro) { m.seguro = false; m.cambiar(!m.activo, true) } else { m.seguro = true; olvido.restart() }
        }
        Boton {
            visible: m.activo && !m.mj.fijo; tipo: "secundario"; texto: "Quedarme en modo juegos"
            onPulsado: m.cambiar(true, false)
        }
        Boton {
            visible: !m.activo && Estado.juegosApp !== ""; tipo: "secundario"; texto: "Abrir sin cambiar"
            onPulsado: { const a = Estado.juegosApp; Estado.juegosApp = ""; Estado.panel = null
                         if (a.startsWith("juego:")) Estado.orden(["juegos", "jugar", a.slice(6)]); else Estado.nueva(a) }
        }
    }
    Component.onDestruction: Estado.juegosApp = ""
}
