// SPDX-License-Identifier: GPL-3.0-or-later
// Ajustes › Sonido: por dónde suena y con qué escucha, volumen, micrófono, cada app y los sonidos del sistema. Los
// aparatos y sus nombres son los del Centro de control (Sonido y Microfono), para que los dos digan lo mismo.
import QtQuick
import Quickshell
import qs.comun
import qs.controles

Pagina {
    id: p
    titulo: Idioma.t("Sonido")
    explica: Idioma.t("Elige por dónde suena y por dónde escucha el equipo.")
    readonly property var sal: Sonido.salida
    readonly property var ent: Microfono.entrada
    Component.onCompleted: Sonido.leer()

    Grupo {
        titulo: Idioma.t("Salida")
        Fila { aj: p.aj; clave: "salida"; titulo: Idioma.t("Suena por"); disponible: Sonido.hay; motivo: Idioma.t("no hay bocinas ni audífonos conectados")
               detalle: Sonido.nombreDe(p.sal) }
        Repeater {
            model: Sonido.salidas.filter(x => !p.sal || x.nodo !== p.sal.name)   // las otras, para cambiar
            Fila { required property var modelData; aj: p.aj; clave: "salida-" + modelData.nodo; titulo: "· " + modelData.nombre
                Boton { mini: true; tipo: "secundario"; texto: Idioma.t("Usar"); onPulsado: p.hacer(["sonido", "salida", modelData.id], "salida-" + modelData.nodo) } }
        }
        Fila { aj: p.aj; clave: "volumen"; titulo: Idioma.t("Volumen"); disponible: Sonido.hay; motivo: Idioma.t("no hay salida de sonido")
            Deslizador { width: 260; tipo: "volumen"; minimo: 0; maximo: 100; paso: 1; conRueda: false
                         valor: Math.min(100, Sonido.volumen)
                         onCambiado: v => { Estado.deslizando(); if (Sonido.hay) p.sal.audio.volume = Math.max(0, Math.min(1, v / 100)) }
                         onSoltado: (v, a) => p.hacer(["sonido", "vol", String(Math.round(v)), "--antes=" + Math.round(a)], "volumen") } }
        Fila { aj: p.aj; clave: "silenciar"; titulo: Idioma.t("Silenciar"); disponible: Sonido.hay; motivo: Idioma.t("no hay salida de sonido")
            Interruptor { encendido: Sonido.mudo; onCambiado: x => p.hacer(["sonido", "silenciar", x ? "sí" : "no"], "silenciar") } }
    }
    Grupo {
        titulo: Idioma.t("Entrada")
        Fila { aj: p.aj; clave: "entrada"; titulo: Idioma.t("Escucha con"); disponible: Microfono.hay; motivo: Idioma.t("no hay micrófono")
               detalle: Sonido.nombreDe(p.ent) }
        Repeater {
            model: Sonido.entradas.filter(x => !p.ent || x.nodo !== p.ent.name)
            Fila { required property var modelData; aj: p.aj; clave: "entrada-" + modelData.nodo; titulo: "· " + modelData.nombre
                Boton { mini: true; tipo: "secundario"; texto: Idioma.t("Usar"); onPulsado: p.hacer(["sonido", "entrada", modelData.id], "entrada-" + modelData.nodo) } }
        }
        Fila { aj: p.aj; clave: "mic"; titulo: Idioma.t("Silenciar el micrófono"); disponible: Microfono.hay; motivo: Idioma.t("no hay micrófono")
               detalle: Microfono.mudo ? Idioma.t("Silenciado: ninguna app te oye") : ""
            Interruptor { encendido: Microfono.mudo; onCambiado: x => p.hacer(["sonido", "microfono", x ? "sí" : "no"], "mic") } }
        Fila { aj: p.aj; clave: "vol-entrada"; titulo: Idioma.t("Volumen del micrófono"); disponible: Microfono.hay; motivo: Idioma.t("no hay micrófono")
               detalle: Idioma.t("Qué tan fuerte te oyen; 100 % es lo normal")
            Deslizador { width: 260; tipo: "volumen"; icono: Microfono.mudo ? "microfono-mudo" : "microfono"; minimo: 0; maximo: 150; paso: 1; conRueda: false
                         valor: Math.min(150, Microfono.volumen)
                         onCambiado: v => { Estado.deslizando(); if (Microfono.hay) p.ent.audio.volume = Math.max(0, Math.min(1.5, v / 100)) }
                         onSoltado: (v, a) => p.hacer(["sonido", "vol-entrada", String(Math.round(v)), "--antes=" + Math.round(a)], "vol-entrada") } }
        Fila { aj: p.aj; clave: "prueba-mic"; titulo: Idioma.t("Prueba el micrófono"); detalle: Idioma.t("Habla y mira si se mueve"); disponible: Microfono.hay && !Microfono.mudo
               motivo: Microfono.hay ? Idioma.t("está silenciado") : Idioma.t("no hay micrófono")
            Vumetro { width: 260; nodo: p.ent; activo: p.visible } }
    }
    Grupo {
        titulo: Idioma.t("Cada app")
        Fila { aj: p.aj; clave: "apps"; titulo: Idioma.t("Volumen de cada app"); detalle: Sonido.apps.length ? Idioma.t("Solo cambia el de esa app") : Idioma.t("Ninguna app está sonando ahora") }
        Repeater {
            model: ScriptModel { values: Sonido.apps; objectProp: "nombre" }
            Fila { id: filaApp; required property var modelData; aj: p.aj; titulo: "· " + modelData.nombre
                readonly property var uno: modelData.nodos[0]
                Deslizador { width: 260; tipo: "volumen"; imagen: Sonido.imagenDe(modelData.orden); conRueda: false
                             valor: filaApp.uno && filaApp.uno.audio ? Math.min(100, Math.round(filaApp.uno.audio.volume * 100)) : 0
                             onCambiado: v => { Estado.deslizando(); Sonido.ponerApp(modelData, v / 100) } } }
        }
    }
    Grupo {
        Fila { aj: p.aj; clave: "sonidos"; titulo: Idioma.t("Sonidos del sistema"); detalle: Idioma.t("Avisos, volumen y capturas; respetan No molestar")
            Interruptor { encendido: (Estado.ajustes.apariencia || {}).sonidos !== false
                          onCambiado: x => p.hacer(["apariencia", "sonidos", x ? "sí" : "no"], "sonidos") } }
    }
}
