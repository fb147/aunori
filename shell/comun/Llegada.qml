// SPDX-License-Identifier: GPL-3.0-or-later
// «¿Qué haremos hoy?» (05 §19): el estado de la llegada a la sesión. Lo comparten la pantalla del
// selector (superficies/hoy), el fondo (velo, chispas y paralaje, 05 §18) y las superficies del
// escritorio, que se esconden mientras se elige (barra, muelle, lateral e Inicio: «vela»).
// Se decide una sola vez, al arrancar el shell, leyendo los archivos sin esperar (así el primer
// cuadro ya sabe): solo en una sesión nueva de Hyprland (la marca lleva la firma de la instancia y
// vive en XDG_RUNTIME_DIR: reiniciar el shell no la repite), con la bienvenida hecha y con «Elegir
// entorno al entrar» encendido (ajustes.primer_uso.llegada, de fábrica sí).
pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io

Singleton {
    id: l
    // "" (no está) · "llegada" (entra en escena) · "tarjetas" · "submenu" · "entrando" (ya se eligió)
    property string fase: ""
    readonly property bool activa: fase !== "" && fase !== "entrando"
    property bool prueba: false             // vista previa (qs ipc call llegada probar): se anima igual, no abre nada
    property string pantalla: ""            // donde salen las tarjetas (la del foco al llegar)
    property double t0: 0                   // Date.now() al empezar
    property double tEntrar: -1             // ms desde t0 en que se eligió
    // Para el fondo: el puntero, la tarjeta elegida y la onda al entrar (en px de la pantalla del selector)
    property var raton: ({ pantalla: "", x: 0, y: 0, dentro: false })
    property rect rect: Qt.rect(0, 0, 0, 0)
    property bool junta: false              // las chispas rodean la tarjeta elegida
    property bool tinte: false              // y toman su color
    property color colEnt: Tema.acento
    property point origen: Qt.point(0, 0)
    property bool chispasVivas: false       // hasta que la onda de entrar se apaga
    property real vela: 1                   // el escritorio: 0 mientras se elige
    property real velo: 0                   // el velo oscuro del fondo
    readonly property bool conChispas: !Tema.reducido && Tema.conEfectos && Estado.energia.perfil !== "ahorro"

    // Los tiempos (tema.json › llegada_ms). Con movimiento reducido: sin cascadas ni pausas, fundidos de 150 ms
    function ms(k) {
        if (Tema.reducido) return /_(paso|pausa)$/.test(k) ? 0 : Tema.tiempo("reducido")
        return (Tema.datos.llegada_ms || {})[k] || 0
    }
    function ahora() { return Date.now() - t0 }

    // ── Lo que se recuerda: el último entorno (lo escribe Hyprland) y si la última vez se eligió Libre ──
    readonly property string _run: (Quickshell.env("XDG_RUNTIME_DIR") || "/tmp") + "/aunori"
    readonly property string _state: (Quickshell.env("XDG_STATE_HOME") || Quickshell.env("HOME") + "/.local/state") + "/aunori"
    readonly property string _config: (Quickshell.env("XDG_CONFIG_HOME") || Quickshell.env("HOME") + "/.config") + "/aunori"
    readonly property string _marca: _run + "/llegada-" + (Quickshell.env("HYPRLAND_INSTANCE_SIGNATURE") || "sin-hyprland")
    FileView { id: fMarca; path: l._marca; blockLoading: true; printErrors: false }
    FileView { id: fAju; path: l._config + "/ajustes.json"; blockLoading: true; printErrors: false }
    FileView { id: fUltimo; path: l._state + "/entorno"; blockLoading: true; watchChanges: true; onFileChanged: reload(); printErrors: false }
    FileView { id: fLibre; path: l._state + "/llegada"; blockLoading: true; watchChanges: true; onFileChanged: reload(); printErrors: false }
    FileView { id: fGuardada; path: l._state + "/sesion-guardada.json"; blockLoading: true; watchChanges: true; onFileChanged: reload(); printErrors: false }
    readonly property var sesionGuardada: {
        try {
            const d = JSON.parse(fGuardada.text())
            return d && (d.ventanas || []).length > 0 ? d : null
        } catch (x) { return null }
    }
    // Abajo a la derecha: la sesión de respaldo, si a esta la abrió «entrar» (02 §5.1); si no, Plasma, si está
    // completo: su sesión también la trae una biblioteca de KDE que Aunori usa, y sin paneles no es un escritorio
    readonly property bool hayRespaldo: fEntrar.loaded
    FileView { id: fEntrar; path: (Quickshell.env("XDG_RUNTIME_DIR") || "/tmp") + "/aunori-entrada/pid"; blockLoading: true; printErrors: false }
    readonly property bool hayPlasma: fPlasma.loaded
    FileView { id: fPlasma; path: "/usr/share/plasma/shells/org.kde.plasma.desktop/metadata.json"; blockLoading: true; printErrors: false }

    // El entorno que se propone: la sesión guardada si la hay; si no, Libre o el último entorno
    function propuesta() {
        if (sesionGuardada) return "retomar"
        const n = parseInt((fUltimo.text() || "").trim())
        const libre = (fLibre.text() || "").trim().split(":")
        if (libre[0] === "libre" && (isNaN(n) || String(n) === (libre[1] || ""))) return "libre"
        const act = Estado.activos
        const e = act.find(x => x.numero === n) || act.find(x => x.id === Estado.entornoUltimo) || act[0]
        return e ? e.id : "libre"
    }

    Component.onCompleted: {
        let pu = {}
        try { pu = JSON.parse(fAju.text()).primer_uso || {} } catch (x) {}
        const yaVista = (fMarca.text() || "").trim() !== ""
        const toca = !yaVista && pu.hecho === true && pu.llegada !== false
        Quickshell.execDetached(["sh", "-c", 'mkdir -p "$1" && echo 1 > "$2"', "_", l._run, l._marca])
        if (toca) empezar(false)
        else if (!yaVista && sesionGuardada) Estado.orden(["sesion", "retomar"])
    }

    function empezar(prueba) {
        salida.stop(); fin.stop()
        fUltimo.reload(); fLibre.reload(); fGuardada.reload()
        l.prueba = prueba
        t0 = Date.now(); tEntrar = -1
        junta = false; tinte = false; rect = Qt.rect(0, 0, 0, 0)
        pantalla = ""
        vela = 0; velo = 1
        chispasVivas = conChispas
        fase = "llegada"
        lista.interval = ms("lista_pausa"); lista.restart()
    }
    Timer { id: lista; onTriggered: if (l.fase === "llegada") l.fase = "tarjetas" }

    // eleccion: { tipo: "retomar" } · { tipo: "libre" } · { tipo: "inicio", entorno } · { tipo: "elemento", entorno, elemento }
    function entrar(eleccion, ox, oy) {
        if (!activa) return
        tEntrar = ahora(); origen = Qt.point(ox, oy)
        fase = "entrando"
        tinte = false
        if (!prueba) {
            // elegir otra cosa no borra la sesión guardada: se reemplaza en la próxima salida
            hacer(eleccion)
            const n = eleccion.tipo === "libre" ? "libre:" + (Estado.pantalla(pantalla).entorno || "") : ""
            Quickshell.execDetached(["sh", "-c", 'mkdir -p "$1" && printf "%s" "$3" > "$2"', "_", l._state, l._state + "/llegada", n])
        }
        salida.restart()
        fin.interval = ms("chispas_fin_pausa"); fin.restart()
    }
    function hacer(x) {
        if (x.tipo === "retomar") { Estado.orden(["sesion", "retomar"]); return }
        if (x.tipo === "libre") { Estado.hypr("AUNORI.escritorios.ir(AUNORI.escritorios.id(0, 0, 0, 1))"); return }
        if (x.tipo === "elemento") { Estado.orden(["grupo", "empezar", x.elemento.id]); return }
        if (Estado.pantalla(pantalla).entorno === x.entorno.numero) Estado.hypr("AUNORI.escritorios.inicio()")
        else Estado.orden(["entorno", "entrar", x.entorno.id])
    }
    // La de respaldo se abre en el acto; Plasma se elige en la pantalla de entrada
    function aOtra() {
        if (prueba) { Avisos.propio(hayRespaldo ? Idioma.t("En la sesión de verdad, esto abriría la sesión de respaldo.")
                                                : Idioma.t("En la sesión de verdad, esto cerraría la sesión para elegir Plasma en la pantalla de entrada.")); return }
        fase = "entrando"
        Estado.orden(["sesion", hayRespaldo ? "respaldo" : "salir", "--confirmado"])
    }
    ParallelAnimation {
        id: salida
        NumberAnimation { target: l; property: "velo"; to: 0; duration: l.ms("velo"); easing.type: Easing.InOutQuad }
        SequentialAnimation {
            PauseAnimation { duration: l.ms("escritorio_pausa") }
            NumberAnimation { target: l; property: "vela"; to: 1; duration: l.ms("escritorio"); easing.type: Easing.BezierSpline; easing.bezierCurve: Tema.curva("calma") }
        }
    }
    Timer { id: fin; onTriggered: { l.chispasVivas = false; if (l.fase === "entrando") l.fase = "" } }

    Canal {
        target: "llegada"
        // vista previa sin abrir nada: «qs -c aunori ipc call llegada probar»
        function probar(): void { if (!l.activa) l.empezar(true) }
        function cerrar(): void { if (l.activa) { l.prueba = true; l.entrar({ tipo: "libre" }, 0, 0) } }
        function estado(): string { return l.fase }
    }
}
