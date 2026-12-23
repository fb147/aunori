// SPDX-License-Identifier: GPL-3.0-or-later
// Memorias y discos externos conectados y sin abrir (05 §2.2). Latido avisa cuando cambia algo; aquí se pregunta al motor
// (aunori alm conectadas) y lo que acaba de llegar se ofrece en la isla: «Abrir Fotos». Lo que ya estaba al entrar no se
// anuncia. Ajustes › Almacenamiento las lista con su botón.
pragma Singleton
import QtQuick
import Quickshell

Singleton {
    id: m
    property var lista: []                 // [{ ruta, nombre, tam, cifrada }]
    property var _vistas: null             // null: todavía no se ha mirado
    function revisar() { espera.restart() }
    function abrir(x) { Estado.orden(["alm", "abrir", x.ruta]) }

    Timer { id: espera; interval: Tema.espera("asentar") * 2; onTriggered: if (!pide.pedir(["alm", "conectadas"])) restart() }   // el disco se anuncia antes que sus particiones
    Pedido {
        id: pide
        onRespuesta: (ok, mensaje, datos) => {
            if (!ok) return
            const hay = datos.memorias || [], antes = m._vistas
            m.lista = hay
            m._vistas = hay.map(x => x.ruta)
            const nueva = antes === null ? null : hay.find(x => antes.indexOf(x.ruta) < 0)
            if (nueva && Jugando.id === "")
                Estado.pildora(Idioma.t("Abrir {nombre}", { nombre: nueva.nombre }), { icono: nueva.cifrada ? "candado" : "carpeta", dura: Tema.espera("oferta"), hacer: () => m.abrir(nueva) })
        }
    }
}
