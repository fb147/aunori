// SPDX-License-Identifier: GPL-3.0-or-later
// Galería del asistente (05 §20): la tarjeta y la píldora en cada estado, con datos de mentira, sobre
// el fondo del tema. Para aprobar el diseño y para las pruebas visuales (pruebas/f18-asistente).
//   qs -p shell/galeria_asistente.qml
// Captura: AUNORI_GALERIA="paisaje,variante,minuto,archivo.png" (1400 × 2350); con
// QT_QPA_PLATFORM=offscreen no se ve ninguna ventana.
import QtQuick
import Quickshell
import qs.comun
import qs.superficies.fondo
import qs.superficies.asistente

ShellRoot {
    FloatingWindow {
        id: w
        title: "Aunori · galería del asistente"
        implicitWidth: 1400; implicitHeight: 2350
        color: Tema.fondo
        readonly property var captura: (Quickshell.env("AUNORI_GALERIA") || "").split(",")
        readonly property bool capturando: captura.length === 4

        function dato(x) {
            return Object.assign({ estado: "reposo", nombre: "Asistente", enPalabras: "", texto: "", decir: "", aviso: "",
                                   pasos: [], pendiente: [], nivel: 0, trabajando: false, dictando: false, oye: false, oyendo: true, cierre: 0, mirando: "", firme: false, oigo: false, seguro: 0, deshechos: ({}) }, x)
        }
        readonly property var casos: [
            dato({ estado: "escuchando", enPalabras: Idioma.t("Escuchando…"), nivel: 0.6, trabajando: true }),
            dato({ estado: "escuchando", sigue: true, enPalabras: Idioma.t("Te escucho…"), nivel: 0.3, trabajando: true, texto: "¿Qué hora es?", decir: "Son las diez y veinte." }),
            dato({ estado: "escuchando", oigo: true, sigue: true, enPalabras: Idioma.t("Te oigo…"), nivel: 0.7, trabajando: true, texto: "¿Y el viernes en la tarde me conviene llevar para",
                   seguro: 39, decir: "Mañana estará nublado, con 18 grados al mediodía y poca probabilidad de lluvia. Por la noche baja a 9, así que conviene llevar algo abrigador si vas a salir tarde." }),
            dato({ estado: "escuchando", oigo: true, enPalabras: Idioma.t("Te oigo…"), nivel: 0.5, trabajando: true }),
            dato({ estado: "pensando", oye: true, enPalabras: Idioma.t("Pensando… · puedes agregar algo"), texto: "¿Qué clima hace mañana?", trabajando: true }),
            dato({ estado: "escuchando", enPalabras: Idioma.t("Abriendo el micrófono…"), oyendo: false, trabajando: true }),
            dato({ estado: "escuchando", enPalabras: Idioma.t("Escuchando…"), nivel: 0.5, cierre: 0.6, trabajando: true, texto: "Baja el volumen de la música" }),
            dato({ estado: "transcribiendo", enPalabras: Idioma.t("Transcribiendo…"), texto: "Baja el volumen de la música", trabajando: true }),
            dato({ estado: "pensando", enPalabras: Idioma.t("Mirando tu pantalla…"), mirando: "x", texto: "Mira mi escritorio y dime qué falta", trabajando: true }),
            dato({ estado: "respuesta", enPalabras: "Claude Code · 3,1 s · " + Idioma.t("Vio tu pantalla"), texto: "Mira mi escritorio y dime qué falta", decir: "Tienes abierta la agenda y el editor; falta el informe." }),
            dato({ estado: "aprendiendo", enPalabras: Idioma.t("Aprendiendo cómo me llamas · {n} de {total}", { n: 2, total: 5 }), nivel: 0.5, trabajando: true, decir: "Di «Asistente» con tu voz normal." }),
            dato({ estado: "pensando", enPalabras: Idioma.t("Pensando…"), texto: "Abre la carpeta de Huerto y baja el brillo a la mitad", trabajando: true }),
            dato({ estado: "respuesta", enPalabras: "Claude Code · 3,1 s", texto: "Abre la carpeta de Huerto y baja el brillo a la mitad",
                   decir: "Listo: bajé el brillo al 50 % y abrí HUERTO.",
                   pasos: [{ orden: "aunori pantalla brillo 50", ok: true, mensaje: "Brillo: 50 %.", registro: "a1b2c3d4", deshacible: true },
                           { orden: "abrir ~/Trabajo/HUERTO", ok: true, mensaje: "Abierto: HUERTO.", registro: "", deshacible: false },
                           { orden: "aunori red conectar Casa", ok: false, mensaje: "No encuentro la red «Casa».", registro: "", deshacible: false }],
                   deshechos: ({}) }),
            dato({ estado: "confirmando", enPalabras: Idioma.t("¿Lo hago?"), texto: "Apaga el equipo", trabajando: true,
                   firme: true, pendiente: ["aunori sesion apagar — no se puede deshacer"] }),
            dato({ estado: "hablando", enPalabras: Idioma.t("Contestando… · habla y me callo"), texto: "¿Qué tengo mañana?", oye: true, nivel: 0.55, trabajando: true,
                   decir: "Mañana tienes dos cosas: la junta con el equipo a las 10 y entregar el informe." }),
            dato({ estado: "confirmando", enPalabras: Idioma.t("¿Lo hago?"), texto: "Escríbele al casero que ya deposité la renta", trabajando: true, oye: true, nivel: 0.2,
                   pendiente: ["Correo, sin destinatario\nRenta de enero\n\nHola:\n\nLe aviso que ya deposité la renta de enero. Quedo pendiente del recibo.\n\nSaludos."] }),
            dato({ estado: "reposo", aviso: Idioma.t("No escuché nada.") }),
            dato({ estado: "respuesta", enPalabras: Idioma.t("Al momento"), texto: "listo", guia: { id: "google", paso: 3, de: 7, abre: "web", texto: Idioma.t("En «Público», pulsa «Publicar app». Si se queda «En pruebas», Google bloquea el acceso (error 403) o corta el permiso a los 7 días."),
                   enlaces: [{ texto: "Calendar", url: "" }], copiar: ["https://github.com/fb147/aunori", "github.com"] } }),
            dato({ estado: "reposo", escribiendo: true, simFoco: true }),     // Super + Alt + Espacio, sin nada antes (13 §11.1)
            dato({ estado: "reposo", escribiendo: true, simFoco: true, teclas: true }),     // F1: qué se puede hacer con el teclado
            dato({ estado: "respuesta", enPalabras: "opencode · 4,2 s", texto: "¿Qué opinas de dividir el proyecto en dos fases?",
                   decir: "Me parece bien, con una condición: que la primera fase entregue algo que se pueda usar sola. Si la primera solo prepara terreno, nadie sabrá si va bien hasta el final. Propongo: fase 1, la bomba y el sensor de humedad con un horario fijo; fase 2, el horario que aprende del clima. Así riegas desde la primera semana y lo demás llega encima. ¿Lo anoto en la biografía del proyecto?" })
        ]

        Item {
            id: lienzo
            width: w.capturando ? 1400 : w.width; height: w.capturando ? 2350 : w.height
            Escena { anchors.fill: parent; vivo: false }
            // la luz de arriba en cada estado (05 §20), en vez de un borde de pantalla, nueve tramos
            Row {
                Repeater {
                    model: [["escuchando", 0, false], ["escuchando", 0, true], ["escuchando", 0.7, true], ["transcribiendo", 0, true],
                            ["pensando", 0, true], ["pensando", 0, true, true], ["hablando", 0, true], ["confirmando", 0, true], ["escuchando", 0, true, false, true]]
                    DibujoLuz { required property var modelData; width: lienzo.width / 9; mira: modelData[3] === true; oigo: modelData[4] === true; estado: modelData[0]; cierre: modelData[1]; oyendo: modelData[2]; nivel: 0.6 }
                }
            }
            Flow {
                x: 24; y: 88; width: parent.width - 48; spacing: 24
                Repeater {
                    model: w.casos
                    CuerpoAsistente { required property var modelData; d: modelData; verTeclas: modelData.teclas === true }
                }
                CuerpoAsistente { pildora: true; d: w.dato({ estado: "escuchando", enPalabras: Idioma.t("Dictando…"), nivel: 0.4, trabajando: true, dictando: true }) }
                CuerpoAsistente { pildora: true; d: w.dato({ estado: "escuchando", oigo: true, enPalabras: Idioma.t("Te oigo…"), nivel: 0.4, trabajando: true, texto: "baja un poco el volumen de la música" }) }
                CuerpoAsistente { pildora: true; d: w.dato({ estado: "pensando", enPalabras: Idioma.t("Pensando…"), texto: "qué hora es", trabajando: true }) }
                CuerpoAsistente { pildora: true; d: w.dato({ estado: "reposo", aviso: Idioma.t("Cambió la ventana: el dictado se pausó."), dictando: true }) }
            }
        }
        Timer {
            running: w.capturando && Tema.listo
            interval: Tema.tiempo("tema") * 2.5
            onTriggered: lienzo.grabToImage(r => { r.saveToFile(w.captura[3]); Qt.quit() })
        }
        Component.onCompleted: if (capturando) {
            Tema.paisaje = captura[0]; Tema.variante = parseInt(captura[1]); Tema.minutoFijo = parseInt(captura[2])
        }
    }
}
