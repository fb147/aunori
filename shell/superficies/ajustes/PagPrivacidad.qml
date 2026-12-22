// SPDX-License-Identifier: GPL-3.0-or-later
// Ajustes › Privacidad y seguridad.
import QtQuick
import qs.comun
import qs.controles

Pagina {
    id: p
    titulo: Idioma.t("Privacidad y seguridad")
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
        Fila { aj: p.aj; clave: "bloquear"; titulo: Idioma.t("Bloquear tras")
               detalle: p.en.bloquear !== undefined && [5, 10, 15, 30, 0].indexOf(p.en.bloquear) < 0 ? Idioma.t("Ahora: {n} min · Pide tu contraseña después de no usarlo", { n: p.en.bloquear }) : Idioma.t("Pide tu contraseña después de no usarlo")
               disponible: !!p.est.inactividad_activa; modulo: "reposo"; detenido: p.falta("reposo") === ""; motivo: detenido ? Idioma.t("su servicio está detenido") : p.moduloNombre("reposo")
            Segmentado { readonly property var v: [5, 10, 15, 30, 0]; opciones: [Idioma.t("5 min"), Idioma.t("10 min"), Idioma.t("15 min"), Idioma.t("30 min"), Idioma.t("Nunca")]
                         actual: v.indexOf(p.en.bloquear)
                         onElegido: i => p.hacer(["energia", "inactividad", "bloquear", v[i] ? String(v[i]) : "nunca"], "bloquear") } }
        Fila { aj: p.aj; clave: "recientes"; titulo: Idioma.t("Recientes y portapapeles")
               detalle: p.recientesBorrados ? Idioma.t("Borrados.") : Idioma.t("Borra la lista de archivos recientes y el historial del portapapeles")
            Boton { mini: true; tipo: "peligro"; texto: p.confirmarRecientes ? Idioma.t("¿Seguro? Toca otra vez") : Idioma.t("Borrar")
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
        Fila { aj: p.aj; clave: "cortafuegos"; titulo: Idioma.t("Cortafuegos")
               detalle: p.est.cortafuegos
                   ? Idioma.t("Activo ({fw}): bloquea las conexiones que no pediste", { fw: p.est.cortafuegos })
                   : Idioma.t("Apagado. Al activarlo bloquea las conexiones que no pediste")
            // con aunori-raiz y ufw, de una vez; si falta algo, en una terminal
            Boton { mini: true; visible: !p.est.cortafuegos
                    readonly property bool yaMismo: p.est.cortafuegos_instalado === "ufw" && p.est.raiz_disponible !== false
                    texto: yaMismo ? Idioma.t("Activar") : Idioma.t("Activar…")
                    onPulsado: p.hacer(yaMismo ? ["priv", "cortafuegos-activar"] : ["sis", "preparar", "cortafuegos"], "cortafuegos") } }
    }
}
