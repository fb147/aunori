// SPDX-License-Identifier: GPL-3.0-or-later
// Ajustes › Notificaciones: No molestar, sonidos, recordatorios y qué apps pueden mostrar banners.
import QtQuick
import qs.comun
import qs.controles

Pagina {
    id: p
    titulo: "Notificaciones"
    explica: "Los avisos de una app silenciada van directo al centro de avisos, sin banner ni sonido."
    readonly property var silenciadas: Avisos.silenciadas
    readonly property string horario: (Estado.ajustes.avisos || {}).horario || ""
    readonly property var rec: Object.assign({ activos: true, eventos: 30, clases: 10, entregas: "08:00" }, Estado.ajustes.recordatorios || {})
    readonly property var apps: {
        const s = {}
        Avisos.lista.forEach(x => { if (x.app && x.app !== "Aunori") s[x.app] = true })
        silenciadas.forEach(a => s[a] = true)
        return Object.keys(s).sort()
    }
    Grupo {
        Fila { aj: p.aj; clave: "nm"; titulo: "No molestar"
               detalle: !Avisos.noMolestar ? "Los avisos llegan normalmente" : Avisos.noMolestarHasta ? "Activado hasta las " + Avisos.noMolestarHasta : "Activado hasta que lo apagues"
            Segmentado {
                readonly property var v: [["no"], ["hasta", "1h"], ["hasta", "mañana"], ["sí"]]
                opciones: ["Apagado", "1 hora", "Hasta mañana", "Siempre"]
                actual: {
                    if (!Avisos.noMolestar) return 0
                    if (!Avisos.noMolestarHasta || !Avisos._nm.hasta) return 3
                    const hrs = (new Date(Avisos._nm.hasta).getTime() - Date.now()) / 3600000
                    return hrs > 2 ? 2 : 1
                }
                onElegido: i => p.hacer(["avisos", "no-molestar"].concat(v[i]), "nm")
            } }
        // horario: cada día entra solo y sale solo; apagarlo a mano entre medio se respeta
        Fila { aj: p.aj; clave: "nm-horario"; titulo: "Programar"
               detalle: p.horario ? "Cada día de " + p.horario.replace("-", " a ") : "Solo cuando lo enciendas"
            Segmentado { opciones: ["A mano", "Cada día"]; actual: p.horario ? 1 : 0
                         onElegido: i => { if ((i === 1) !== (p.horario !== "")) p.hacer(["avisos", "no-molestar-horario", i ? (p.horario || "23:00-07:00") : "no"], "nm-horario") } } }
        Fila { aj: p.aj; clave: "nm-horas"; titulo: "Horas de silencio"; visible: p.horario !== ""
            Flow { width: Math.min(440, p.width - 60); spacing: 6
                Repeater { model: ["22:00-07:00", "23:00-07:00", "23:00-08:00", "00:00-08:00"]
                    Chip { required property string modelData; texto: modelData.replace("-", " a ")
                           elegido: modelData === p.horario
                           icono: elegido ? "hecho" : "luna"
                           onPulsado: p.hacer(["avisos", "no-molestar-horario", modelData], "nm-horas") } } } }
        Fila { aj: p.aj; clave: "sonido"; titulo: "Sonidos de los avisos"
               detalle: "También controla los sonidos de volumen y capturas; respeta No molestar"
            Interruptor { encendido: (Estado.ajustes.apariencia || {}).sonidos !== false
                          onCambiado: x => p.hacer(["apariencia", "sonidos", x ? "sí" : "no"], "sonido") } }
    }
    // recordatorios (motor/recordatorios.py): llegan con el color de su elemento y la insignia de su entorno
    Grupo {
        titulo: "Recordatorios"
        Fila { aj: p.aj; clave: "rec"; titulo: "Recordatorios"
               detalle: p.rec.activos ? "Antes de tus eventos, clases y entregas, con el color de su materia o proyecto" : "Apagados: no te avisa de nada de tu agenda"
            Interruptor { encendido: p.rec.activos
                          onCambiado: x => p.hacer(["recordatorios", "activos", x ? "sí" : "no"], "rec") } }
        Fila { aj: p.aj; clave: "rec-eventos"; titulo: "Eventos"; visible: p.rec.activos
               detalle: Estado.googleCalendario ? "Los de Google Calendar usan los recordatorios que tienen allá" : "Cuánto antes de que empiecen"
            Segmentado { readonly property var v: [10, 15, 30, 60]
                         opciones: ["10 min", "15 min", "30 min", "1 hora"]; actual: v.indexOf(p.rec.eventos)
                         onElegido: i => p.hacer(["recordatorios", "eventos", String(v[i])], "rec-eventos") } }
        Fila { aj: p.aj; clave: "rec-clases"; titulo: "Clases"; visible: p.rec.activos
               detalle: "Las de los horarios de tus materias"
            Segmentado { readonly property var v: [5, 10, 15]
                         opciones: ["5 min", "10 min", "15 min"]; actual: v.indexOf(p.rec.clases)
                         onElegido: i => p.hacer(["recordatorios", "clases", String(v[i])], "rec-clases") } }
        Fila { aj: p.aj; clave: "rec-entregas"; titulo: "Entregas"; visible: p.rec.activos
               detalle: "El día que se entregan, a esta hora"
            Segmentado { readonly property var v: ["07:00", "08:00", "09:00", "12:00"]
                         opciones: ["7:00", "8:00", "9:00", "12:00"]; actual: v.indexOf(p.rec.entregas)
                         onElegido: i => p.hacer(["recordatorios", "entregas", v[i]], "rec-entregas") } }
    }
    Grupo {
        titulo: "Apps que avisan"
        Fila { aj: p.aj; clave: "apps"; titulo: "Apps que avisan"
               detalle: p.apps.length ? "Apaga una para que no muestre banners" : "Aquí aparecen las apps cuando te avisen algo" }
        Repeater {
            model: p.apps
            Fila { required property string modelData; aj: p.aj; clave: "app-" + modelData; titulo: "· " + modelData
                Interruptor { encendido: p.silenciadas.indexOf(modelData) < 0
                              onCambiado: x => p.hacer(["apps", "avisos", modelData, x ? "sí" : "no"], "app-" + modelData) } }
        }
    }
}
