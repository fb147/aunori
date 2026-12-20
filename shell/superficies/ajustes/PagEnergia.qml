// SPDX-License-Identifier: GPL-3.0-or-later
// Ajustes › Energía: perfil, batería, inactividad, tapa/botón/hibernación y diario del reposo.
import QtQuick
import Quickshell.Io
import qs.comun
import qs.controles

Pagina {
    id: p
    titulo: Idioma.t("Energía")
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
        opciones: valores.map(v => v ? Idioma.t("{n} min", { n: v }) : Idioma.t("Nunca"))
        actual: valores.indexOf(p.en[que])
        onElegido: i => p.hacer(["energia", "inactividad", que, valores[i] ? String(valores[i]) : "nunca"], que)
    }

    Grupo {
        Fila { aj: p.aj; clave: "perfil"; titulo: Idioma.t("Perfil de energía"); disponible: !!p.est.perfil; motivo: Idioma.t("falta power-profiles-daemon")
               detalle: Estado.energia.texto ? Idioma.t("{texto}. Automático: decide según la batería, el entorno y la temperatura.", { texto: Estado.energia.texto }) : Idioma.t("Automático: decide según la batería, el entorno y la temperatura.")
            Segmentado {
                readonly property bool juego: Estado.energia.perfil === "juego"
                opciones: juego ? [Idioma.t("Automático"), Idioma.t("Ahorro de batería"), Idioma.t("Normal"), Idioma.t("Máximo rendimiento"), Idioma.t("Juego")]
                                : [Idioma.t("Automático"), Idioma.t("Ahorro de batería"), Idioma.t("Normal"), Idioma.t("Máximo rendimiento")]
                actual: juego ? 4 : (!Estado.energia.manual ? 0 : (p.perfiles.indexOf(Estado.energia.perfil) >= 0 ? 1 + p.perfiles.indexOf(Estado.energia.perfil) : -1))
                onElegido: i => {
                    if (i === 0) p.hacer(["energia", "automatico"], "perfil")
                    else if (i <= 3) p.hacer(["energia", "perfil", p.perfiles[i - 1]], "perfil")
                }
            } }
        Fila { aj: p.aj; clave: "bateria"; titulo: Idioma.t("Batería"); disponible: !!p.est.bateria; motivo: Idioma.t("este equipo no tiene batería")
               detalle: p.est.bateria ? Idioma.t("{carga} % · {estado}", { carga: p.est.bateria.carga, estado: ({ Charging: Idioma.t("Cargando"), Discharging: Idioma.t("Con batería"), Full: Idioma.t("Llena"), "Not charging": Idioma.t("Conectado, sin cargar") })[p.est.bateria.estado] || Idioma.t("Batería") }) : "" }
        BarraDatos {
            visible: !!p.est.bateria
            x: 14; width: parent.width - 28
            valor: p.est.bateria ? Math.max(0, Math.min(1, p.est.bateria.carga / 100)) : 0
            estado: p.est.bateria ? (p.est.bateria.estado === "Charging" ? "cargando" : (p.est.bateria.carga <= 20 ? "bajo" : "")) : ""
        }
        Item { visible: !!p.est.bateria; width: 1; height: 8 }
    }
    Grupo {
        titulo: Idioma.t("Cuando no lo usas")
        Fila { aj: p.aj; clave: "despierto"; titulo: Idioma.t("No dormir")
               detalle: p.ndActivo ? (p.ndHasta && p.ndHasta !== "activo" ? Idioma.t("Despierto hasta las {hora}: ni se atenúa ni se suspende", { hora: p.ndHasta }) : Idioma.t("Despierto: ni se atenúa ni se suspende")) : Idioma.t("Para una película o una descarga larga")
            Segmentado { opciones: [Idioma.t("No"), Idioma.t("1 hora"), Idioma.t("2 horas")]; readonly property var v: ["no", "1h", "2h"]
                         actual: !p.ndActivo ? 0 : (p.ndDur === "2h" ? 2 : p.ndDur === "1h" ? 1 : -1)
                         onElegido: i => p.hacer(["energia", "no-dormir", v[i]], "despierto") } }
        Fila { aj: p.aj; clave: "atenuar"; titulo: Idioma.t("Atenuar la pantalla"); disponible: p.hayInactividad; motivo: Idioma.t("instala el módulo «reposo» (./instalar --modulos reposo)")
               detalle: p.en.atenuar !== undefined && [2, 5, 9, 15, 0].indexOf(p.en.atenuar) < 0 ? Idioma.t("Actual: {n} min", { n: p.en.atenuar }) : ""
            Minutos { que: "atenuar"; valores: [2, 5, 9, 15, 0] } }
        Fila { aj: p.aj; clave: "pantalla"; titulo: Idioma.t("Apagar la pantalla"); disponible: p.hayInactividad; motivo: Idioma.t("instala el módulo «reposo»")
               detalle: p.en.pantalla !== undefined && [5, 11, 15, 30, 0].indexOf(p.en.pantalla) < 0 ? Idioma.t("Actual: {n} min", { n: p.en.pantalla }) : ""
            Minutos { que: "pantalla"; valores: [5, 11, 15, 30, 0] } }
        Fila { aj: p.aj; clave: "suspender"; titulo: Idioma.t("Suspender")
               detalle: p.en.suspender !== undefined && [10, 15, 30, 60, 0].indexOf(p.en.suspender) < 0 ? Idioma.t("Actual: {n} min · Solo con batería; enchufado no se duerme", { n: p.en.suspender }) : Idioma.t("Solo con batería; enchufado no se duerme")
               disponible: p.hayInactividad; motivo: Idioma.t("instala el módulo «reposo»")
            Minutos { que: "suspender"; valores: [10, 15, 30, 60, 0] } }
    }
    Grupo {
        titulo: Idioma.t("Tapa, botón e hibernación")
        Fila { aj: p.aj; clave: "tapa"; titulo: Idioma.t("Tapa de la laptop")
               disponible: p.hayRaiz && p.est.tiene_tapa !== false
               motivo: p.est.tiene_tapa === false ? Idioma.t("este equipo no tiene tapa") : Idioma.t("requiere aunori-raiz (./instalar --modulos raiz)")
               detalle: Idioma.t("Qué hace la laptop al cerrar la tapa sin pantalla externa")
            Segmentado { readonly property var v: ["suspender-hibernar", "suspender", "hibernar", "nada"]
                         opciones: [Idioma.t("Susp. + hib."), Idioma.t("Suspender"), Idioma.t("Hibernar"), Idioma.t("Nada")]
                         actual: v.indexOf(p.rc.tapa || "")
                         onElegido: i => p.hacer(["energia", "tapa", v[i]], "tapa") } }
        Fila { aj: p.aj; clave: "boton"; titulo: Idioma.t("Botón de encendido")
               disponible: p.hayRaiz; motivo: Idioma.t("requiere aunori-raiz (./instalar --modulos raiz)")
               detalle: Idioma.t("Mantenerlo pulsado 4 s siempre apaga")
            Segmentado { readonly property var v: ["hibernar", "suspender", "apagar", "nada"]
                         opciones: [Idioma.t("Hibernar"), Idioma.t("Suspender"), Idioma.t("Apagar"), Idioma.t("Nada")]
                         actual: v.indexOf(p.rc.boton || "")
                         onElegido: i => p.hacer(["energia", "boton", v[i]], "boton") } }
        Fila { aj: p.aj; clave: "hibernar-tras"; titulo: Idioma.t("Hibernar tras")
               disponible: p.hayRaiz && !!p.rc.configurado_sleep
               motivo: !p.hayRaiz ? Idioma.t("requiere aunori-raiz") : Idioma.t("instala el módulo «hibernacion» (requiere swap en disco)")
               detalle: p.rc.hibernar_modo ? Idioma.t("Si está suspendido con batería, pasa a hibernar tras este tiempo · modo {modo}", { modo: p.rc.hibernar_modo }) : Idioma.t("Si está suspendido con batería, pasa a hibernar tras este tiempo")
            Segmentado { readonly property var v: ["5", "10", "15", "30", "60"]
                         opciones: v.map(x => Idioma.t("{n} min", { n: x }))
                         actual: v.indexOf(String(p.rc.hibernar_min || 0))
                         onElegido: i => p.hacer(["energia", "hibernar-tras", v[i]], "hibernar-tras") } }
    }
    Grupo {
        titulo: Idioma.t("Diario del reposo")
        Fila { aj: p.aj; clave: "reposo-diario"; titulo: Idioma.t("Diario del reposo")
               disponible: p.diario.length > 0; motivo: Idioma.t("aún no hay registros de suspensión o hibernación")
               detalle: Idioma.t("Últimas suspensiones e hibernaciones del equipo") }
        Repeater {
            model: p.diario.slice(0, 8)
            Fila {
                required property var modelData
                readonly property string _tipoTxt: modelData.tipo ? ({ hibernate: Idioma.t("hibernar"), suspend: Idioma.t("suspender"), "suspend-then-hibernate": Idioma.t("suspender + hib.") }[modelData.tipo] || modelData.tipo) : ""
                readonly property string _evTxt: modelData.evento || Idioma.t("Reposo")
                aj: p.aj; clave: ""
                titulo: modelData.ok === false
                    ? (_tipoTxt ? Idioma.t("· {evento} ({tipo}) · falló", { evento: _evTxt, tipo: _tipoTxt }) : Idioma.t("· {evento} · falló", { evento: _evTxt }))
                    : (_tipoTxt ? Idioma.t("· {evento} ({tipo})", { evento: _evTxt, tipo: _tipoTxt }) : "· " + _evTxt)
                detalle: [
                    (modelData.hora || "").slice(0, 16).replace("T", " "),
                    modelData.duracion_s ? Idioma.t("{n} min", { n: Math.max(1, Math.round(modelData.duracion_s / 60)) }) : "",
                    modelData.motivo || "",
                    modelData.ok === false && modelData.gpu && modelData.gpu !== "bien" ? Idioma.t("GPU: {gpu}", { gpu: modelData.gpu }) : ""
                ].filter(x => x).join(" · ")
            }
        }
    }
    // el núcleo de Easy Anti-Cheat; el cambio (con su reinicio) se hace en su panel
    Grupo {
        Fila { aj: p.aj; clave: "modo-juegos"; titulo: Idioma.t("Modo juegos"); disponible: Estado.modoJuegos.disponible !== false
               motivo: Idioma.t("falta el núcleo de Easy Anti-Cheat (se instala con eac-setup)")
               detalle: Estado.modoJuegos.activo ? Idioma.t("Activo: Fortnite y los juegos con antitrampas funcionan; sin hibernación")
                                                 : Idioma.t("Para Fortnite y juegos con Easy Anti-Cheat: reinicia en otro núcleo hasta que lo quites")
            Boton { mini: true; tipo: Estado.modoJuegos.activo ? "secundario" : "principal"
                    texto: Estado.modoJuegos.activo ? Idioma.t("Volver a modo trabajo…") : Idioma.t("Activar…")
                    onPulsado: { p.aj.cerrar(); Estado.alternarPanel("juegos") } } }
    }
}
