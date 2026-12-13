// SPDX-License-Identifier: GPL-3.0-or-later
// Ajustes › Privacidad y seguridad.
import QtQuick
import qs.comun
import qs.controles

Pagina {
    id: p
    titulo: "Privacidad y seguridad"
    readonly property var en: p.est.energia || ({})
    property bool confirmarRecientes: false
    property bool recientesBorrados: false
    Timer { id: olvidaConfirmar; interval: 6000; onTriggered: p.confirmarRecientes = false }
    Timer { id: olvidaBorrados; interval: 4000; onTriggered: p.recientesBorrados = false }

    Connections {
        target: p.aj; ignoreUnknownSignals: true
        function onHecha(clave, ok) { if (clave === "recientes" && ok) { p.recientesBorrados = true; olvidaBorrados.restart() } }
    }

    Grupo {
        Fila { aj: p.aj; clave: "bloquear"; titulo: "Bloquear tras"
               detalle: (p.en.bloquear !== undefined && [5, 10, 15, 30, 0].indexOf(p.en.bloquear) < 0 ? "Ahora: " + p.en.bloquear + " min · " : "") + "Pide tu contraseña después de no usarlo"
               disponible: !!p.est.inactividad_activa; motivo: "instala el módulo «reposo»"
            Segmentado { readonly property var v: [5, 10, 15, 30, 0]; opciones: ["5 min", "10 min", "15 min", "30 min", "Nunca"]
                         actual: v.indexOf(p.en.bloquear)
                         onElegido: i => p.hacer(["energia", "inactividad", "bloquear", v[i] ? String(v[i]) : "nunca"], "bloquear") } }
        Fila { aj: p.aj; clave: "recientes"; titulo: "Recientes y portapapeles"
               detalle: p.recientesBorrados ? "Borrados." : "Borra la lista de archivos recientes y el historial del portapapeles"
            Boton { mini: true; tipo: "peligro"; texto: p.confirmarRecientes ? "¿Seguro? Toca otra vez" : "Borrar"
                    onPulsado: {
                        if (p.confirmarRecientes) {
                            p.confirmarRecientes = false
                            olvidaConfirmar.stop()
                            p.hacer(["priv", "recientes"], "recientes")
                        } else {
                            p.confirmarRecientes = true
                            olvidaConfirmar.restart()
                        }
                    } } }
        // solo activación (Aunori nunca apaga el cortafuegos por seguridad)
        Fila { aj: p.aj; clave: "cortafuegos"; titulo: "Cortafuegos"
               detalle: p.est.cortafuegos
                   ? "Activo (" + p.est.cortafuegos + "): bloquea las conexiones que no pediste"
                   : (p.est.cortafuegos_instalado === "ufw"
                       ? "Apagado. Puedes activarlo aquí (requiere tu contraseña)"
                       : p.est.cortafuegos_instalado === "firewalld"
                           ? "Apagado (firewalld). Actívalo en una terminal: sudo systemctl enable --now firewalld"
                           : "Apagado o no instalado (sudo pacman -S ufw)")
            Boton { mini: true; texto: "Activar"
                    visible: !p.est.cortafuegos && p.est.cortafuegos_instalado === "ufw"
                    enabled: p.est.raiz_disponible !== false
                    onPulsado: p.hacer(["priv", "cortafuegos-activar"], "cortafuegos") } }
    }
}
