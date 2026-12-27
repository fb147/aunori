// SPDX-License-Identifier: GPL-3.0-or-later
// Aunori: punto de entrada del shell (02 §4.1). Una instancia de cada superficie por pantalla:
// cada pantalla es independiente (06 §5). Lo corre el servicio aunori-shell (qs -c aunori).
import QtQuick
import Quickshell
import Quickshell.Hyprland
import Quickshell.Io
import qs.comun
import "comun/revisor.js" as Revisor
import qs.superficies.fondo
import qs.superficies.inicio
import qs.superficies.barra
import qs.superficies.muelle
import qs.superficies.lateral
import qs.superficies.entornos
import qs.superficies.formulario
import qs.superficies.vista
import qs.superficies.avisos
import qs.superficies.paneles
import "superficies/menu"
import qs.superficies.indicador
import qs.superficies.apagado
import qs.superficies.buscador
import qs.superficies.permiso
import qs.superficies.pantallas
import qs.superficies.captura
import qs.superficies.tarjeta
import qs.superficies.editor
import qs.superficies.ajustes
import qs.superficies.bienvenida
import qs.superficies.hoy
import qs.superficies.reposo
import qs.superficies.asistente
import Quickshell.Services.Polkit

ShellRoot {
    id: raiz
    settings.watchFiles: Quickshell.env("AUNORI_EN_VIVO") === "1"   // solo al desarrollar (11 §1): a media actualización cargaría una mezcla
    // el juego en primer plano y el latido sensorial (cargador, USB, sonido de llegada) viven desde el arranque
    readonly property string juegoEnFrente: Jugando.id
    readonly property bool _latido: Latido.activo
    // Revisor de diseño: textos que se salen, se cortan o se enciman, en lo que está a la vista
    function ventanasDelShell() {
        const vs = []
        const juntar = o => { if (!o) return; if (o.item !== undefined) { juntar(o.item); return }
                              if (o.instances !== undefined) { for (const x of o.instances) juntar(x); return }
                              if (o.contentItem !== undefined) vs.push(o) }
        for (const o of [sup1, sup2, sup3, sup4, supMenu, sup5, sup6, sup7, sup8, sup9, sup10, sup11, supLite, sup12, sup13, sup14, sup15, sup16, sup17, sup18, supVistaCaptura, sup19, sup21, sup22, sup23, sup24, sup25, supAjustes]) juntar(o)
        return vs
    }
    // cuadros dibujados por cada ventana: «en reposo, nada se mueve» (01 §15) se comprueba contándolos
    property var _cuadros: []
    property double _cuadrosDesde: 0
    Canal {
        target: "revisor"
        function todo(): string {
            return JSON.stringify(Revisor.revisar(raiz.ventanasDelShell(), Tema.vidrioLite))
        }
        // «empezar» y, unos segundos después, «leer»: cuántos cuadros dibujó cada ventana visible
        function cuadros(accion: string): string {
            for (const c of raiz._cuadros) { try { c.w.frameSwapped.disconnect(c.f) } catch (x) { } }
            const leidos = raiz._cuadros.map(c => ({ ventana: c.nombre, pantalla: c.pantalla, porSegundo: Math.round(c.n / Math.max(0.001, (Date.now() - raiz._cuadrosDesde) / 1000) * 10) / 10 }))
            raiz._cuadros = []
            if (accion !== "empezar") return JSON.stringify(leidos.filter(c => c.porSegundo > 0 || accion === "todas").sort((a, b) => b.porSegundo - a.porSegundo))
            const lista = []
            for (const v of raiz.ventanasDelShell()) {
                const w = v.visible && v.contentItem ? v.contentItem.Window.window : null
                if (!w) continue
                const c = { w: w, n: 0, nombre: String(v).split("(")[0].split("_QML")[0], pantalla: v.screen ? v.screen.name : "" }
                c.f = () => { c.n++ }
                w.frameSwapped.connect(c.f)
                lista.push(c)
            }
            raiz._cuadros = lista; raiz._cuadrosDesde = Date.now()
            return JSON.stringify({ ventanas: lista.length })
        }
        // para recorrer la bienvenida sin aplicarla
        function bienvenida(paso: int): void { if (paso < 0) { Estado.bienvenida = ""; return } Estado.bienvenida = Estado.pantallaFoco; Estado.bienvenidaIr = paso }
    }
    // Canal 3 (02 §2): lo que piden Hyprland, el motor y la terminal
    Canal {
        target: "barra"
        function foco(): void { Estado.focoBarra = Hyprland.focusedMonitor ? Hyprland.focusedMonitor.name : "" }
        function soltar(): void { Estado.focoBarra = "" }
    }
    Canal {
        target: "muelle"
        function foco(): void { Estado.focoMuelle = Hyprland.focusedMonitor ? Hyprland.focusedMonitor.name : "" }
        function soltar(): void { Estado.focoMuelle = "" }
    }
    Canal {
        target: "shell"
        // Paneles de la barra; uno que no existe lo dice en vez de quedarse callado
        function bienvenida(): void { Estado.bienvenida = Estado.pantallaFoco }
        // cuenta atrás en la isla, con aviso y sonido al terminar (lo usan los atajos propios y la terminal)
        function temporizador(segundos: int, titulo: string): void { if (segundos > 0) Cuenta.poner(segundos, titulo); else Cuenta.quitar() }
        function ofrecerRecorrido(): void { Estado.ofrecerRecorrido = true }
        function recorrido(paso: int): void { if (paso > 0) { Estado.recorrido = paso } else if (paso < 0) Estado.recorrido = 0; else Estado.recorrer() }   // −1 lo cierra
        function alternar(panel: string): void { if (Estado.paneles.indexOf(panel) >= 0) Estado.alternarPanel(panel); else Estado.falta(panel) }
        function abrir(panel: string): void {
            if (panel === "salir") { panel = "apagado"; Estado.apagadoMarca = "salir" }   // Super + Shift + Q: el menú, con «Cerrar sesión» marcado
            if (Estado.paneles.indexOf(panel) < 0) { Estado.falta(panel); return }
            if (Estado.modosBuscador.indexOf(panel) >= 0) { Estado.abrirPanel(panel); return }
            if (panel === "ajustes") { Estado.abrirAjustes(Estado.ajustesVentana && supAjustes.item ? supAjustes.item.pagina : ""); return }
            if (panel === "elemento") {   // el del grupo donde estás; otra vez, la cierra
                const p = Estado.pantalla(Estado.pantallaFoco), x = p.lugar && p.lugar.tipo === "grupo" ? Estado.elementoEn(p.entorno, p.lugar.posicion) : null
                if (Estado.tarjeta) Estado.tarjeta = null; else if (x) Estado.tarjeta = { id: x.id, pantalla: Estado.pantallaFoco }; else Estado.pildora(Idioma.t("Entra a un elemento para ver su tarjeta."))
                return
            }
            if (panel === "apagado" ? !Estado.apagado : (!Estado.panel || Estado.panel.nombre !== panel)) Estado.alternarPanel(panel)
        }
        // Ajustes en una página (y una fila): «qs ipc call shell ajustes bt ""» — los avisos
        function ajustes(pagina: string, fila: string): void { Estado.abrirAjustes(pagina, fila) }
        function desenfoque(hay: bool): void { Tema.desenfoque = hay }   // lo dice Hyprland (03 §5.1)
        function cerrar(panel: string): void { if (!panel || panel === "pantallas") Estado.pantallasModo = ""; if (!panel || panel === "apagado") Estado.apagado = ""; if (!panel || Estado.modosBuscador.indexOf(panel) >= 0) Estado.buscador = null; if (!panel || panel === "ajustes") Estado.ajustesVentana = null; if (Estado.panel && (!panel || Estado.panel.nombre === panel)) Estado.panel = null }
    }
    Canal {   // el motor avisa del brillo (y de cuál pantalla); el volumen se sigue aquí mismo
        target: "indicador"
        function brillo(salida: string, valor: int): void { Brillo.dijo(salida, valor); Estado.indicar("brillo", valor) }
        function volumen(valor: int): void { Estado.indicar("volumen", valor) }
        function teclado(valor: int): void { Estado.indicar("teclado", valor) }
    }
    Canal {   // las teclas de volumen, silencio, micrófono y brillo: aquí mismo, sin lanzar nada (07 §5)
        target: "teclas"
        function volumen(paso: int): void { Sonido.paso(paso) }
        function silencio(): void { Sonido.callar() }
        function microfono(): void { Microfono.callar() }
        function brillo(paso: int): void { Brillo.paso(paso) }
        function medios(orden: string): void { Medios.orden(orden) }
    }
    // Volumen: cualquier cambio de la salida (teclas, otra app) muestra el indicador, salvo que el
    // Centro de control esté abierto (su deslizador ya lo dice) o el shell recién haya arrancado.
    Timer { id: arranque; interval: 2500; running: true }
    Binding { target: Tema; property: "juegoEncima"; value: Jugando.enPantalla(Estado.pantallaFoco) }
    Connections { target: Teclado; function onCambio(nombre) { Estado.pildora(Idioma.t("Teclado: {nombre}", { nombre: nombre })) } }
    Connections {
        target: Sonido.audio
        function onVolumeChanged() { avisarVolumen() }
        function onMutedChanged() { avisarVolumen() }
    }
    function huecosPildora(json) {   // los {huecos} de una píldora de Hyprland; {} si no hay o no se entiende
        let d = null
        try { d = JSON.parse(json || "{}") } catch (e) { }
        if (!d || typeof d !== "object" || Array.isArray(d)) return {}
        if (d.pantalla) d.pantalla = Monitores.nombre(d.pantalla)
        return d
    }
    function avisarVolumen() {
        const a = Sonido.audio
        if (!a || arranque.running || (Estado.panel && Estado.panel.nombre === "centro")) return
        Estado.indicar("volumen", Math.round(a.volume * 100), a.muted)
    }
    Canal {   // el motor pide confirmar un modo de pantalla (05 §14)
        target: "pantallas"
        function confirmar(anterior: string, segundos: int): void { Estado.pantallasConfirmar = { anterior: anterior, segundos: segundos } }
        function cerrar(): void { Estado.pantallasConfirmar = null }   // ya se contestó por otro lado (al asistente)
    }
    Canal {   // el motor avisa de capturas y grabaciones
        target: "captura"
        function lista(archivo: string): void {   // la vista previa, en vez de un aviso
            Avisos.sonar("camera-shutter")
            Grabacion.hecha = null; Estado.capturaHecha = ""
            Estado.capturaHecha = archivo
        }
        function ocultar(): void { Estado.capturaHecha = ""; Asistente.oculta = true }   // lo del shell no sale en la captura
        function grabando(): void { Grabacion.revisar() }
    }
    // Super + Alt + Espacio: el cuadro para escribirle; otra vez, lo suelta (13 §11.1)
    Canal { target: "asistente"; function escribir(): void { if (Asistente.escribiendo) Asistente.dejarDeEscribir(); else Asistente.escribir(true) } }
    Canal {
        target: "juegos"   // un lanzador con Easy Anti-Cheat pide el modo juegos
        function ofrecer(app: string): void { Estado.ofrecerJuegos(app) }
        function releer(): void { Estado.releerJuegos() }
    }
    Canal {
        target: "isla"
        function pildora(texto: string): void { Estado.pildora(texto) }   // ya traducida (motor)
        function ofrecer(que: string): void { let x = null; try { x = JSON.parse(que) } catch (e) { } Copiado.ofrecer(x) }   // lo que se copió (05 §2.2)
        // desde Hyprland: la frase en español es la clave y los datos van aparte, en JSON
        function pildoraCon(clave: string, datos: string): void { Estado.pildora(Idioma.t(clave, raiz.huecosPildora(datos))) }
        function pildoraN(n: int, singular: string, plural: string, datos: string): void {
            Estado.pildora(Idioma.n(n, singular, plural, raiz.huecosPildora(datos)))
        }
        function mayus(): void { Latido.revisarMayus() }
        function dormir(): void { Latido.dormir() }          // lo llaman los ganchos del módulo «reposo»
        function despertar(): void { Latido.despertar() }
        function penumbra(si: bool): void { Latido.penumbra = si }   // y este, hypridle: está por bloquearse
        function bloqueo(que: string): void { Latido.bloqueo(que) }   // poniendo · puesto · abriendo · abierto
        function sonido(nombre: string): void { Avisos.sonar(nombre) }
    }
    Canal {
        target: "avisos"
        function breve(texto: string): void { Estado.aviso(texto) }
        function conPagina(texto: string, pagina: string): void { Avisos.propio(texto, Idioma.t("Abrir Ajustes"), () => Estado.abrirAjustes(pagina)) }
        function conCarpeta(texto: string, ruta: string): void { Avisos.propio(texto, Idioma.t("Abrir carpeta"), () => Abrir.cosa(ruta)) }
        function ofrecerTraslado(que: string, pantalla: string, kOrig: int, kDest: int): void {
            Avisos.propio(Idioma.t("¿Pasar {que} a {pantalla}?", { que: que, pantalla: Monitores.nombre(pantalla) }), Idioma.t("Pasar todo"), () => Estado.hypr("AUNORI.escritorios.pasar_entorno(nil, " + kOrig + ", " + kDest + ")"), Idioma.t("Pantalla conectada"))
        }
        function descartar(): void { Avisos.banners.slice().forEach(x => Avisos.descartar(x)) }   // quitar los banners (siguen en el centro)
        function borrarDe(app: string): void { Avisos.lista.filter(x => x.app === app).forEach(x => Avisos.borrar(x)) }   // los avisos de una app, del todo (pruebas)
        function borrarTodo(): void { Avisos.borrarTodo() }   // como «Borrar todo» del centro, con su Deshacer
        function estado(): string { return JSON.stringify({ banners: Avisos.banners.length, cola: Avisos.cola.length, centro: Avisos.lista.length, retenidos: Avisos.retenidos }) }   // cuántos hay en cada sitio
    }
    Canal {   // Super + Tab (submapa de Hyprland): la vista solo muestra y marca
        target: "vista"
        function abrir(): void { Estado.vistaElegido = 0; Estado.vista = Estado.pantallaFoco }
        function elegir(n: int): void { Estado.vistaElegido = n }
        function cerrar(): void { Ordenes.deHyprland(() => Estado.vista = "") }
    }
    Canal {   // Super + Alt + ↑/↓ (submapa de Hyprland): la barra lateral marca y abre
        target: "lateral"
        function mover(direccion: string): void {
            if (!Estado.lateral) Estado.lateral = Estado.pantallaFoco
            Estado.lateralMover(direccion === "arriba" ? -1 : 1)
        }
        function confirmar(): void { Estado.lateralConfirmar(); cerrar() }
        function cerrar(): void { Ordenes.deHyprland(() => Estado.lateral = "") }
    }
    Canal {   // Alt + Tab (submapa de Hyprland): la tira solo muestra y marca
        target: "ventanas"
        function abrir(direcciones: string): void { Estado.ventanasLista = direcciones.split(",").filter(x => x); Estado.ventanas = Estado.pantallaFoco }
        function elegir(direccion: string): void { Estado.ventanaElegida = direccion }
        function cerrar(): void { Ordenes.deHyprland(() => Estado.ventanas = "") }
    }
    Canal {   // Super + Ctrl + ↑/↓: el cambio ya ocurrió; el selector solo lo muestra un momento
        target: "entornos"
        function mostrar(n: int): void { Estado.mostrarSelector(n) }
    }
    Canal {   // Super + E (09 §2.1): entra o sale del modo editar de Inicio
        target: "inicio"
        function editar(): void { Estado.editar("", "") }
        function pestana(nombre: string): void { Estado.editar("", nombre) }
        function salir(): void { Estado.salirEditor() }
    }
    Canal {   // tarjeta del elemento (05 §7)
        target: "tarjeta"
        function abrir(id: string): void { Estado.tarjeta = { id: id, pantalla: Estado.pantallaFoco } }
        function cerrar(): void { Estado.tarjeta = null }
    }
    Canal {   // formularios de entornos y elementos (06 §6.3)
        target: "formulario"
        function abrir(tipo: string, id: string): void { Estado.formulario = { tipo: tipo, id: id, pantalla: Estado.pantallaFoco } }
        function cerrar(): void { Estado.formulario = null }
    }

    // el fondo vivo, quieto un rato: las pruebas de reposo miden el shell sin él (el fondo solo
    // anima a la vista y cuesta ~2 % de CPU con la pantalla interna; se mide aparte)
    property bool fondoQuieto: false
    Timer { id: soltarFondo; onTriggered: raiz.fondoQuieto = false }
    Canal {
        target: "fondo"
        function quieto(segundos: int): void { raiz.fondoQuieto = segundos > 0; soltarFondo.interval = Math.max(1, segundos) * 1000; if (segundos > 0) soltarFondo.restart() }
    }
    Variants { id: sup1
        model: Quickshell.screens
        Fondo { quieto: raiz.fondoQuieto }
    }
    Variants { id: sup2
        model: Quickshell.screens
        Inicio { quieto: raiz.fondoQuieto }
    }
    Variants { id: sup3
        model: Quickshell.screens
        Barra {}
    }
    Variants { id: sup4
        model: Quickshell.screens
        Muelle {}
    }
    Variants { id: supMenu
        model: Quickshell.screens
        Menu {}
    }
    // Carga diferida con margen de salida: las superficies poco usadas no ocupan RAM/VRAM en reposo,
    // pero conservan intacta su animación de cierre antes de descargarse.
    // «_retener» sigue en verdadero desde que se pidió: al soltar y volver a pedir en el mismo
    // instante (una captura nueva sobre la vista previa) nunca se descarga a medias
    component SuperficieDiferida: LazyLoader {
        id: ld
        property bool pedir: false
        property int gracia: 550                 // lo que dura su salida, con margen
        property bool _retener: false
        property Timer _gracia: Timer { interval: ld.gracia; onTriggered: ld._retener = false }
        active: pedir || _retener
        onPedirChanged: if (pedir) { _retener = true; _gracia.stop() } else _gracia.restart()
        Component.onCompleted: if (pedir) _retener = true
    }
    SuperficieDiferida {
        id: sup5
        pedir: Estado.editando !== ""
        Variants { model: Quickshell.screens; Editor {} }
    }
    LazyLoader {
        id: supAjustes
        active: !!Estado.ajustesVentana
        Ajustes {}
    }
    Variants { id: sup6
        model: Quickshell.screens
        Lateral {}
    }
    Variants { id: sup7
        model: Quickshell.screens
        Selector {}
    }
    Variants { id: sup8
        model: Quickshell.screens
        Vista {}
    }
    Variants { id: sup9
        model: Quickshell.screens
        Ventanas {}
    }
    // las poco usadas se crean al pedirse (01 §15: memoria del shell): ~60 MB de RAM y 50 de gráfica
    SuperficieDiferida { id: sup10; gracia: 1200
        pedir: Estado.formulario !== null
        Variants { model: Quickshell.screens; Formulario {} }
    }
    Variants { id: sup11
        model: Quickshell.screens
        Paneles {}
    }
    Variants { id: supLite; model: Tema.modoLite ? Quickshell.screens : []; Colgadas {} }   // 03 §6.6
    Variants { id: sup12; model: Quickshell.screens; Banners {} }
    Variants { id: sup13
        model: Quickshell.screens
        Indicador {}
    }
    Variants { id: sup14
        model: Quickshell.screens
        Apagado {}
    }
    Variants { id: sup15
        model: Quickshell.screens
        Buscador {}
    }
    // Agente de permisos (05 §14): uno solo; el diálogo sale en la pantalla con el foco
    PolkitAgent { id: polkit }
    SuperficieDiferida { id: sup16; gracia: 1200
        pedir: !!polkit.flow && !polkit.flow.isCompleted
        Variants { model: Quickshell.screens; Permiso { flujo: polkit.flow } }
    }
    SuperficieDiferida { id: sup17; gracia: 1200
        pedir: Estado.pantallasModo !== "" || !!Estado.pantallasConfirmar
        Variants { model: Quickshell.screens; Pantallas {} }
    }
    SuperficieDiferida { id: sup18; gracia: 1200
        pedir: Estado.captura !== ""
        Variants { model: Quickshell.screens; BarraCaptura {} }
    }
    // el asistente (05 §20): su tarjeta solo existe mientras se ve; en reposo, nada
    SuperficieDiferida { id: supAsistente; gracia: 700
        pedir: Asistente.mostrar
        Variants { model: Quickshell.screens; TarjetaAsistente {} }
    }
    SuperficieDiferida { id: supLuzAsistente; gracia: 700   // y su luz, solo mientras trabaja
        pedir: Asistente.conLuz
        Variants { model: Quickshell.screens; LuzAsistente {} }
    }
    SuperficieDiferida { id: supVistaCaptura; gracia: 1200
        pedir: Estado.capturaHecha !== ""
        Variants { model: Quickshell.screens; VistaCaptura {} }
    }
    SuperficieDiferida { id: sup19; gracia: 1200
        pedir: !!Estado.tarjeta
        Variants { model: Quickshell.screens; Tarjeta {} }
    }
    SuperficieDiferida {
        id: sup21
        pedir: Estado.bienvenida !== ""
        Variants { model: Quickshell.screens; Bienvenida {} }
    }
    SuperficieDiferida {
        id: sup22
        pedir: Estado.recorrido > 0
        Variants { model: Quickshell.screens; Recorrido {} }
    }
    SuperficieDiferida {
        id: sup23
        pedir: Estado.ofrecerRecorrido
        Variants { model: Quickshell.screens; Oferta {} }
    }
    SuperficieDiferida {
        id: sup24
        pedir: Estado.ofrecerApoyo
        Variants { model: Quickshell.screens; Apoyo {} }
    }
    SuperficieDiferida {
        id: supPenumbra
        pedir: Latido.penumbra || Latido.velo
        Variants { model: Quickshell.screens; Penumbra {} }
    }
    // «¿Qué haremos hoy?» (05 §19): solo vive mientras la llegada está activa (incluye su fundido de salida)
    LazyLoader {
        id: sup25
        active: Llegada.fase !== ""
        Variants { model: Quickshell.screens; Hoy {} }
    }
}
