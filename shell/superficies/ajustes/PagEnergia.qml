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
    readonly property bool hayInactividad: !!p.est.inactividad_activa
    readonly property var nd: p.est.no_dormir || ({})
    property string _despiertoTxt: ""
    readonly property bool ndActivo: p.nd.activo !== undefined ? !!p.nd.activo : (p._despiertoTxt !== "")
    readonly property string ndHasta: p.nd.hasta !== undefined ? String(p.nd.hasta || "") : p._despiertoTxt
    readonly property string ndDur: p.nd.duracion || ""
    readonly property var rc: p.est.reposo_config || ({})
    readonly property bool hayRaiz: !!p.est.raiz_disponible
    readonly property var diario: p.est.reposo_diario || []
    readonly property bool hayBateria: !!p.est.bateria
    readonly property bool inactividadParada: p.falta("reposo") === ""
    readonly property string sinInactividad: inactividadParada ? Idioma.t("su servicio está detenido") : p.moduloNombre("reposo")

    Process { id: leeDespierto; running: true
              command: ["sh", "-c", "systemctl --user -q is-active aunori-no-dormir && cat \"$XDG_RUNTIME_DIR/aunori/no-dormir-hasta\" 2>/dev/null"]
              stdout: StdioCollector { onStreamFinished: p._despiertoTxt = text.trim() } }
    Timer { interval: 15000; repeat: true; running: p.visible && p.ndActivo; onTriggered: if (p.aj) p.aj.leer() }

    component Minutos: Segmentado {
        id: s
        property string que
        property var valores: [5, 10, 15, 30, 0]
        opciones: valores.map(v => v ? Idioma.t("{n} min", { n: v }) : Idioma.t("Nunca"))
        actual: valores.indexOf(p.en[que.replace("-", "_")])
        onElegido: i => p.hacer(["energia", "inactividad", que, valores[i] ? String(valores[i]) : "nunca"], que)
    }

    Grupo {
        Fila { aj: p.aj; clave: "perfil"; titulo: Idioma.t("Perfil de energía"); disponible: !!p.est.perfil; motivo: Idioma.t("falta power-profiles-daemon")
               detalle: Estado.energia.texto ? Idioma.t("{texto}. Automático: decide según la batería, el entorno y la temperatura.", { texto: Estado.energia.texto }) : Idioma.t("Automático: decide según la batería, el entorno y la temperatura.")
            PerfilEnergia { automatico: true; onPedir: o => p.hacer(o, "perfil") } }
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
        Fila { aj: p.aj; clave: "atenuar"; titulo: Idioma.t("Atenuar la pantalla"); disponible: p.hayInactividad; modulo: "reposo"; detenido: p.inactividadParada; motivo: p.sinInactividad
               detalle: p.en.atenuar !== undefined && [2, 5, 9, 15, 0].indexOf(p.en.atenuar) < 0 ? Idioma.t("Actual: {n} min", { n: p.en.atenuar }) : ""
            Minutos { que: "atenuar"; valores: [2, 5, 9, 15, 0] } }
        Fila { aj: p.aj; clave: "pantalla"; titulo: Idioma.t("Apagar la pantalla"); disponible: p.hayInactividad; modulo: "reposo"; detenido: p.inactividadParada; motivo: p.sinInactividad
               detalle: p.en.pantalla !== undefined && [5, 11, 15, 30, 0].indexOf(p.en.pantalla) < 0 ? Idioma.t("Actual: {n} min", { n: p.en.pantalla }) : ""
            Minutos { que: "pantalla"; valores: [5, 11, 15, 30, 0] } }
        // sin batería, el que cuenta es «enchufado»: hay una sola fila y es ese
        Fila { aj: p.aj; clave: "suspender"; titulo: Idioma.t("Suspender")
               detalle: !p.hayBateria ? Idioma.t("De fábrica, nunca: así no se corta una descarga") : p.en.suspender !== undefined && [10, 15, 30, 60, 0].indexOf(p.en.suspender) < 0 ? Idioma.t("Actual: {n} min · Solo con batería", { n: p.en.suspender }) : Idioma.t("Solo con batería")
               disponible: p.hayInactividad; modulo: "reposo"; detenido: p.inactividadParada; motivo: p.sinInactividad
            Minutos { que: p.hayBateria ? "suspender" : "suspender-enchufado"; valores: p.hayBateria ? [10, 15, 30, 60, 0] : [15, 30, 60, 120, 0] } }
        Fila { aj: p.aj; clave: "suspender-enchufado"; titulo: Idioma.t("Suspender enchufado"); visible: p.hayBateria
               detalle: Idioma.t("De fábrica, nunca: así no se corta una descarga")
               disponible: p.hayInactividad; modulo: "reposo"; detenido: p.inactividadParada; motivo: p.sinInactividad
            Minutos { que: "suspender-enchufado"; valores: [15, 30, 60, 120, 0] } }
    }
    Grupo {
        titulo: Idioma.t("Tapa, botón e hibernación")
        Fila { aj: p.aj; clave: "tapa"; titulo: Idioma.t("Tapa de la laptop")
               disponible: p.hayRaiz && p.est.tiene_tapa !== false
               modulo: p.est.tiene_tapa === false ? "" : p.falta("raiz")
               motivo: p.est.tiene_tapa === false ? Idioma.t("este equipo no tiene tapa") : p.moduloNombre("raiz")
               detalle: Idioma.t("Qué hace la laptop al cerrar la tapa sin pantalla externa")
            Segmentado { readonly property var v: ["suspender-hibernar", "suspender", "hibernar", "nada"]
                         opciones: [Idioma.t("Susp. + hib."), Idioma.t("Suspender"), Idioma.t("Hibernar"), Idioma.t("Nada")]
                         actual: v.indexOf(p.rc.tapa || "")
                         onElegido: i => p.hacer(["energia", "tapa", v[i]], "tapa") } }
        Fila { aj: p.aj; clave: "boton"; titulo: Idioma.t("Botón de encendido")
               disponible: p.hayRaiz; modulo: p.falta("raiz"); motivo: p.moduloNombre("raiz")
               detalle: Idioma.t("Mantenerlo pulsado 4 s siempre apaga")
            Segmentado { readonly property var v: ["hibernar", "suspender", "apagar", "nada"]
                         opciones: [Idioma.t("Hibernar"), Idioma.t("Suspender"), Idioma.t("Apagar"), Idioma.t("Nada")]
                         actual: v.indexOf(p.rc.boton || "")
                         onElegido: i => p.hacer(["energia", "boton", v[i]], "boton") } }
        Fila { aj: p.aj; clave: "hibernar-tras"; titulo: Idioma.t("Hibernar tras")
               disponible: p.hayBateria && p.hayRaiz && !!p.rc.configurado_sleep
               modulo: p.hayBateria ? p.falta(p.hayRaiz ? "hibernacion" : "raiz") : ""
               motivo: !p.hayBateria ? Idioma.t("este equipo no tiene batería") : modulo ? p.moduloNombre(modulo) : Idioma.t("hace falta una partición de intercambio (swap) tan grande como la memoria")
               detalle: p.rc.hibernar_modo ? Idioma.t("Si está suspendido con batería, pasa a hibernar tras este tiempo · modo {modo}", { modo: p.rc.hibernar_modo }) : Idioma.t("Si está suspendido con batería, pasa a hibernar tras este tiempo")
            Segmentado { readonly property var v: ["5", "10", "15", "30", "60"]
                         opciones: v.map(x => Idioma.t("{n} min", { n: x }))
                         actual: v.indexOf(String(p.rc.hibernar_min || 0))
                         onElegido: i => p.hacer(["energia", "hibernar-tras", v[i]], "hibernar-tras") } }
    }
    Grupo {
        titulo: Idioma.t("Diario del reposo")
        Fila { aj: p.aj; clave: "reposo-diario"; titulo: Idioma.t("Diario del reposo")
               disponible: p.diario.length > 0 || p.falta("guardian") === ""; modulo: p.falta("guardian"); motivo: p.moduloNombre("guardian")
               detalle: p.diario.length > 0 ? Idioma.t("Las últimas veces que el equipo durmió, y cómo volvió")
                                            : Idioma.t("Aquí verás cada vez que el equipo duerma, y cómo volvió") }
        Repeater {
            model: p.diario
            Fila {
                required property var modelData
                aj: p.aj; clave: ""
                titulo: modelData.titulo
                detalle: Idioma.fechaCorta(modelData.hora) + " · " + Tema.horaDe(modelData.hora.slice(11, 16)) + " · " + modelData.detalle
                         + (modelData.fallas.length ? "\n" + modelData.fallas.join("; ") : "")
                Icono { nombre: modelData.hibernado ? "hibernar" : "luna"; lado: 18; color: modelData.bien ? Tema.textoSecundario : Tema.aviso } }
        }
    }
    // el núcleo de Easy Anti-Cheat; el cambio (con su reinicio) se hace en su panel
    Grupo {
        Fila { aj: p.aj; clave: "modo-juegos"; titulo: Idioma.t("Modo juegos"); disponible: Estado.modoJuegos.disponible !== false
               preparar: Estado.modoJuegos.preparable ? "nucleo-juegos" : ""
               motivo: Idioma.t("falta el núcleo para Easy Anti-Cheat, de CachyOS")
               detalle: Estado.modoJuegos.activo ? Idioma.t("Activo: Fortnite y los juegos con antitrampas funcionan; sin hibernación")
                                                 : Idioma.t("Para Fortnite y juegos con Easy Anti-Cheat: reinicia en otro núcleo hasta que lo quites")
            Boton { mini: true; tipo: Estado.modoJuegos.activo ? "secundario" : "principal"
                    texto: Estado.modoJuegos.activo ? Idioma.t("Volver a modo trabajo…") : Idioma.t("Activar…")
                    onPulsado: { p.aj.cerrar(); Estado.alternarPanel("juegos") } } }
    }
}
