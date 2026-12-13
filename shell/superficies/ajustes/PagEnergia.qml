// SPDX-License-Identifier: GPL-3.0-or-later
// Ajustes › Energía: perfil, batería, inactividad, tapa/botón/hibernación y diario del reposo.
import QtQuick
import Quickshell.Io
import qs.comun
import qs.controles

Pagina {
    id: p
    titulo: "Energía"
    readonly property var en: p.est.energia || ({})
    readonly property var perfiles: ["ahorro", "equilibrado", "rendimiento"]
    readonly property bool hayInactividad: !!p.est.inactividad_activa
    readonly property var nd: p.est.no_dormir || ({})
    property string _despiertoTxt: ""
    readonly property bool ndActivo: p.nd.activo !== undefined ? !!p.nd.activo : (p._despiertoTxt !== "")
    readonly property string ndHasta: p.nd.hasta !== undefined ? String(p.nd.hasta || "") : p._despiertoTxt
    readonly property string ndDur: p.nd.duracion || ""
    readonly property var rc: p.est.reposo_config || ({})
    readonly property bool hayRaiz: !!p.est.raiz_disponible
    readonly property var diario: p.est.reposo_diario || []

    Process { id: leeDespierto; running: true
              command: ["sh", "-c", "systemctl --user -q is-active aunori-no-dormir && cat \"$XDG_RUNTIME_DIR/aunori/no-dormir-hasta\" 2>/dev/null"]
              stdout: StdioCollector { onStreamFinished: p._despiertoTxt = text.trim() } }
    Timer { interval: 15000; repeat: true; running: p.visible && p.ndActivo; onTriggered: if (p.aj) p.aj.leer() }

    component Minutos: Segmentado {
        id: s
        property string que
        property var valores: [5, 10, 15, 30, 0]
        opciones: valores.map(v => v ? v + " min" : "Nunca")
        actual: valores.indexOf(p.en[que])
        onElegido: i => p.hacer(["energia", "inactividad", que, valores[i] ? String(valores[i]) : "nunca"], que)
    }

    Grupo {
        Fila { aj: p.aj; clave: "perfil"; titulo: "Perfil de energía"; disponible: !!p.est.perfil; motivo: "falta power-profiles-daemon"
               detalle: (Estado.energia.texto ? Estado.energia.texto + ". " : "") + "Automático: decide según la batería, el entorno y la temperatura."
            Segmentado {
                readonly property bool juego: Estado.energia.perfil === "juego"
                opciones: juego ? ["Automático", "Ahorro", "Equilibrado", "Rendimiento", "Juego"]
                                : ["Automático", "Ahorro", "Equilibrado", "Rendimiento"]
                actual: juego ? 4 : (!Estado.energia.manual ? 0 : (p.perfiles.indexOf(Estado.energia.perfil) >= 0 ? 1 + p.perfiles.indexOf(Estado.energia.perfil) : -1))
                onElegido: i => {
                    if (i === 0) p.hacer(["energia", "automatico"], "perfil")
                    else if (i <= 3) p.hacer(["energia", "perfil", p.perfiles[i - 1]], "perfil")
                }
            } }
        Fila { aj: p.aj; clave: "bateria"; titulo: "Batería"; disponible: !!p.est.bateria; motivo: "este equipo no tiene batería"
               detalle: p.est.bateria ? p.est.bateria.carga + " % · " + (({ Charging: "Cargando", Discharging: "Con batería", Full: "Llena", "Not charging": "Conectado, sin cargar" })[p.est.bateria.estado] || "Batería") : "" }
        BarraDatos {
            visible: !!p.est.bateria
            x: 14; width: parent.width - 28
            valor: p.est.bateria ? Math.max(0, Math.min(1, p.est.bateria.carga / 100)) : 0
            estado: p.est.bateria ? (p.est.bateria.estado === "Charging" ? "cargando" : (p.est.bateria.carga <= 20 ? "bajo" : "")) : ""
        }
        Item { visible: !!p.est.bateria; width: 1; height: 8 }
    }
    Grupo {
        titulo: "Cuando no lo usas"
        Fila { aj: p.aj; clave: "despierto"; titulo: "No dormir"
               detalle: p.ndActivo ? (p.ndHasta && p.ndHasta !== "activo" ? "Despierto hasta las " + p.ndHasta + ": ni se atenúa ni se suspende" : "Despierto: ni se atenúa ni se suspende") : "Para una película o una descarga larga"
            Segmentado { opciones: ["No", "1 hora", "2 horas"]; readonly property var v: ["no", "1h", "2h"]
                         actual: !p.ndActivo ? 0 : (p.ndDur === "2h" ? 2 : p.ndDur === "1h" ? 1 : -1)
                         onElegido: i => p.hacer(["energia", "no-dormir", v[i]], "despierto") } }
        Fila { aj: p.aj; clave: "atenuar"; titulo: "Atenuar la pantalla"; disponible: p.hayInactividad; motivo: "instala el módulo «reposo» (./instalar --modulos reposo)"
               detalle: p.en.atenuar !== undefined && [2, 5, 9, 15, 0].indexOf(p.en.atenuar) < 0 ? "Actual: " + p.en.atenuar + " min" : ""
            Minutos { que: "atenuar"; valores: [2, 5, 9, 15, 0] } }
        Fila { aj: p.aj; clave: "pantalla"; titulo: "Apagar la pantalla"; disponible: p.hayInactividad; motivo: "instala el módulo «reposo»"
               detalle: p.en.pantalla !== undefined && [5, 11, 15, 30, 0].indexOf(p.en.pantalla) < 0 ? "Actual: " + p.en.pantalla + " min" : ""
            Minutos { que: "pantalla"; valores: [5, 11, 15, 30, 0] } }
        Fila { aj: p.aj; clave: "suspender"; titulo: "Suspender"
               detalle: (p.en.suspender !== undefined && [10, 15, 30, 60, 0].indexOf(p.en.suspender) < 0 ? "Actual: " + p.en.suspender + " min · " : "") + "Solo con batería; enchufado no se duerme"
               disponible: p.hayInactividad; motivo: "instala el módulo «reposo»"
            Minutos { que: "suspender"; valores: [10, 15, 30, 60, 0] } }
    }
    Grupo {
        titulo: "Tapa, botón e hibernación"
        Fila { aj: p.aj; clave: "tapa"; titulo: "Tapa de la laptop"
               disponible: p.hayRaiz && p.est.tiene_tapa !== false
               motivo: p.est.tiene_tapa === false ? "este equipo no tiene tapa" : "requiere aunori-raiz (./instalar --modulos raiz)"
               detalle: "Qué hace la laptop al cerrar la tapa sin pantalla externa"
            Segmentado { readonly property var v: ["suspender-hibernar", "suspender", "hibernar", "nada"]
                         opciones: ["Susp. + hib.", "Suspender", "Hibernar", "Nada"]
                         actual: v.indexOf(p.rc.tapa || "")
                         onElegido: i => p.hacer(["energia", "tapa", v[i]], "tapa") } }
        Fila { aj: p.aj; clave: "boton"; titulo: "Botón de encendido"
               disponible: p.hayRaiz; motivo: "requiere aunori-raiz (./instalar --modulos raiz)"
               detalle: "Mantenerlo pulsado 4 s siempre apaga"
            Segmentado { readonly property var v: ["hibernar", "suspender", "apagar", "nada"]
                         opciones: ["Hibernar", "Suspender", "Apagar", "Nada"]
                         actual: v.indexOf(p.rc.boton || "")
                         onElegido: i => p.hacer(["energia", "boton", v[i]], "boton") } }
        Fila { aj: p.aj; clave: "hibernar-tras"; titulo: "Hibernar tras"
               disponible: p.hayRaiz && !!p.rc.configurado_sleep
               motivo: !p.hayRaiz ? "requiere aunori-raiz" : "instala el módulo «hibernacion» (requiere swap en disco)"
               detalle: "Si está suspendido con batería, pasa a hibernar tras este tiempo" + (p.rc.hibernar_modo ? " · modo " + p.rc.hibernar_modo : "")
            Segmentado { readonly property var v: ["5", "10", "15", "30", "60"]
                         opciones: v.map(x => x + " min")
                         actual: v.indexOf(String(p.rc.hibernar_min || 0))
                         onElegido: i => p.hacer(["energia", "hibernar-tras", v[i]], "hibernar-tras") } }
    }
    Grupo {
        titulo: "Diario del reposo"
        Fila { aj: p.aj; clave: "reposo-diario"; titulo: "Diario del reposo"
               disponible: p.diario.length > 0; motivo: "aún no hay registros de suspensión o hibernación"
               detalle: "Últimas suspensiones e hibernaciones del equipo" }
        Repeater {
            model: p.diario.slice(0, 8)
            Fila {
                required property var modelData
                aj: p.aj; clave: ""
                titulo: "· " + (modelData.evento || "Reposo")
                        + (modelData.tipo ? " (" + ({ hibernate: "hibernar", suspend: "suspender", "suspend-then-hibernate": "suspender + hib." }[modelData.tipo] || modelData.tipo) + ")" : "")
                        + (modelData.ok === false ? " · falló" : "")
                detalle: ((modelData.hora || "").slice(0, 16).replace("T", " "))
                         + (modelData.duracion_s ? " · " + Math.max(1, Math.round(modelData.duracion_s / 60)) + " min" : "")
                         + (modelData.motivo ? " · " + modelData.motivo : "")
                         + (modelData.ok === false && modelData.gpu && modelData.gpu !== "bien" ? " · GPU: " + modelData.gpu : "")
            }
        }
    }
    // el núcleo de Easy Anti-Cheat; el cambio (con su reinicio) se hace en su panel
    Grupo {
        Fila { aj: p.aj; clave: "modo-juegos"; titulo: "Modo juegos"; disponible: Estado.modoJuegos.disponible !== false
               motivo: "falta el núcleo de Easy Anti-Cheat (se instala con eac-setup)"
               detalle: Estado.modoJuegos.activo ? "Activo: Fortnite y los juegos con antitrampas funcionan; sin hibernación"
                                                 : "Para Fortnite y juegos con Easy Anti-Cheat: reinicia en otro núcleo hasta que lo quites"
            Boton { mini: true; tipo: Estado.modoJuegos.activo ? "secundario" : "principal"
                    texto: Estado.modoJuegos.activo ? "Volver a modo trabajo…" : "Activar…"
                    onPulsado: { p.aj.cerrar(); Estado.alternarPanel("juegos") } } }
    }
}
