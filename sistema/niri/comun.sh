# SPDX-License-Identifier: GPL-3.0-or-later
# Lo que comparten «respaldo» y «reparar» (02 §5.1): dónde está cada cosa y sus textos. Se carga con «.»; no se ejecuta.
D=/usr/share/aunori/respaldo
CFG="${XDG_CONFIG_HOME:-$HOME/.config}"
EST="${XDG_STATE_HOME:-$HOME/.local/state}/aunori"
RUN="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}/aunori-entrada"

hay() { command -v "$1" >/dev/null 2>&1; }

# Español si Aunori está en español; con los demás idiomas, inglés
_codigo="$(sed -n 's/.*"codigo"[: ]*"\([a-z]*\)".*/\1/p' "$CFG/aunori/ajustes.json" 2>/dev/null | head -n 1)"
[ "${_codigo:-${LANG:0:2}}" = es ] && ES=1 || ES=0
t() {       # t "{app} está bien" app=Hyprland
    local x="$1"; shift
    [ $ES = 1 ] || x="${EN[$x]:-$x}"
    local p
    for p in "$@"; do x="${x//\{${p%%=*}\}/${p#*=}}"; done
    printf '%s' "$x"
}

motivo() {        # por qué no abrió la última vez, según «entrar»
    case "$(sed -n 's/^motivo=//p' "$EST/entrada/estado" 2>/dev/null)" in
        hyprland-no-abre) t "Hyprland no abrió" ;;
        hyprland-se-cae) t "Hyprland se cerró al abrir" ;;
        hyprland-mudo) t "Hyprland no contestó" ;;
        interfaz) t "la interfaz de Aunori no abrió" ;;
        congelado) t "el equipo se apagó o se congeló antes de terminar de abrir" ;;
    esac
}
que_paso() {      # la misma razón, en una frase; nada si no se sabe
    local x; x="$(motivo)"
    [ -z "$x" ] || t "Lo que pasó: {que} ({cuando})." que="$x" cuando="$(sed -n 's/^cuando=\(.*\)T\(.....\).*/\1 \2/p' "$EST/entrada/estado")"
}

# Una terminal suelta, sin la configuración de nadie: si esa es la que falla, esta abre igual
terminal() {      # <título> [orden…]
    local titulo="$1" x; shift
    if hay kitty; then
        exec kitty --config NONE --title "$titulo" --class aunori-respaldo -o font_family="JetBrainsMono Nerd Font" -o font_size=12 \
            -o background=#1c1611 -o foreground=#f7efe3 -o cursor=#daaa40 -o selection_background=#c96a35 -o window_padding_width=14 \
            -o color0=#1c1611 -o color1=#e0684e -o color2=#9fc46a -o color3=#daaa40 -o color4=#daaa40 -o color8=#a8957c -o color9=#f07a5f \
            -o color10=#b7da82 -o color11=#f2c25a -o color12=#f2c25a -o update_check_interval=0 -o enable_audio_bell=no -o remember_window_size=no -o confirm_os_window_close=0 "$@"
    fi
    for x in foot alacritty konsole gnome-terminal xterm; do
        hay "$x" || continue
        [ $# -gt 0 ] || exec "$x"
        case "$x" in foot) exec foot "$@" ;; gnome-terminal) exec gnome-terminal -- "$@" ;; *) exec "$x" -e "$@" ;; esac
    done
}

declare -A EN=(
    ["Apps"]="Apps"
    ["Terminal"]="Terminal"
    ["Archivos"]="Files"
    ["Navegador"]="Browser"
    ["Red"]="Network"
    ["Por cable"]="Wired"
    ["Sin red"]="No network"
    ["Sonido {volume} %"]="Sound {volume}%"
    ["Sin sonido"]="Muted"
    ["Batería {capacity} %"]="Battery {capacity}%"
    ["Cargando {capacity} %"]="Charging {capacity}%"
    ["Reparar Aunori"]="Repair Aunori"
    ["Volver a Aunori"]="Back to Aunori"
    ["Salir"]="Leave"
    ["Super + Espacio"]="Super + Space"
    ["Elegir una red"]="Choose a network"
    ["Clic: con o sin sonido. Rueda: más o menos"]="Click: mute or unmute. Wheel: up or down"
    ["Revisa qué falla y ofrece arreglarlo"]="Checks what is failing and offers to fix it"
    ["Cierra esta sesión y abre Aunori, sin volver a pedir la contraseña"]="Closes this session and opens Aunori, without asking for the password again"
    ["Buscar una app"]="Find an app"
    ["¿Qué quieres hacer?"]="What do you want to do?"
    ["Esta es la sesión de respaldo: un escritorio sencillo para reparar Aunori o trabajar mientras tanto."]="This is the fallback session: a simple desktop to repair Aunori or to work in the meantime."
    ["Tus archivos son los de siempre. Arriba están las apps; abajo, las ventanas que abras."]="Your files are the same as always. Your apps are at the top; the windows you open, at the bottom."
    ["Seguir trabajando aquí"]="Keep working here"
    ["Cerrar ventana"]="Close window"
    ["Bloquear"]="Lock"
    ["Suspender"]="Suspend"
    ["Cerrar sesión"]="Sign out"
    ["Reiniciar"]="Restart"
    ["Apagar"]="Shut down"
    ["Entendido"]="Got it"
    ["Hay algo abierto que quiere guardar. Ciérralo y vuelve a intentarlo."]="Something open wants to be saved. Close it and try again."
    ["No se pudo abrir la lista de redes: NetworkManager no está en marcha."]="The network list could not open: NetworkManager is not running."
    ["Intro para cerrar."]="Press Enter to close."
    ["Aunori no abrió dos veces seguidas. Esta es la sesión de respaldo: aquí puedes repararlo y seguir trabajando."]="Aunori failed to open twice in a row. This is the fallback session: you can repair it here and keep working."
    ["Lo que pasó: {que} ({cuando})."]="What happened: {que} ({cuando})."
    ["Hyprland no abrió"]="Hyprland did not open"
    ["Hyprland se cerró al abrir"]="Hyprland closed while opening"
    ["Hyprland no contestó"]="Hyprland did not answer"
    ["la interfaz de Aunori no abrió"]="Aunori's interface did not open"
    ["el equipo se apagó o se congeló antes de terminar de abrir"]="the computer turned off or froze before it finished opening"
    ["bien"]="fine"
    ["falla"]="fails"
    ["ojo"]="note"
    ["Hay espacio en el disco ({n} GB libres)"]="There is disk space ({n} GB free)"
    ["El disco está casi lleno (quedan {n} MB): así nada puede guardar ni abrir"]="The disk is almost full ({n} MB left): nothing can save or open like this"
    ["El núcleo en uso está completo"]="The running kernel is complete"
    ["El sistema se actualizó y falta reiniciar"]="The system was updated and needs a restart"
    ["Hay aceleración gráfica"]="There is graphics acceleration"
    ["No se ve ninguna tarjeta gráfica lista: puede ser su controlador. Prueba reiniciar y elegir el núcleo LTS en el menú de arranque"]="No graphics card is ready: it may be its driver. Try restarting and choosing the LTS kernel in the boot menu"
    ["{app} está bien"]="{app} is fine"
    ["{app} no está instalado"]="{app} is not installed"
    ["A {app} le faltan piezas: {lista}"]="{app} is missing parts: {lista}"
    ["{app} no arranca: {causa}"]="{app} does not start: {causa}"
    ["La configuración de Hyprland está bien"]="Hyprland's configuration is fine"
    ["La configuración de Hyprland tiene un error: {causa}"]="Hyprland's configuration has an error: {causa}"
    ["El código de Aunori está completo ({version})"]="Aunori's code is complete ({version})"
    ["No encuentro la carpeta de Aunori"]="Aunori's folder was not found"
    ["Archivos de Aunori cambiados o borrados: {n}"]="Aunori files changed or deleted: {n}"
    ["Los enlaces de Aunori están en su sitio"]="Aunori's links are in place"
    ["Este enlace de Aunori está roto o no está: {ruta}"]="This Aunori link is broken or missing: {ruta}"
    ["El motor de Aunori contesta"]="Aunori's engine answers"
    ["El motor de Aunori no contesta: {causa}"]="Aunori's engine does not answer: {causa}"
    ["Tus datos de Aunori se leen bien"]="Your Aunori data can be read"
    ["Este archivo de tus datos está dañado: {ruta}"]="This file of your data is damaged: {ruta}"
    ["Todo se ve bien."]="Everything looks fine."
    ["recomendado"]="recommended"
    ["Volver a intentar con Aunori"]="Try Aunori again"
    ["Actualizar el sistema"]="Update the system"
    ["Volver a instalar los programas que usa Aunori"]="Reinstall the programs Aunori uses"
    ["Volver a aplicar Aunori"]="Apply Aunori again"
    ["Buscar una versión más nueva de Aunori"]="Look for a newer version of Aunori"
    ["Antes, guardar aparte los archivos cambiados ({n}) y dejar los de Aunori como venían (vuelven con «git stash pop»). ¿Lo hago? [s/N] "]="First, set aside the changed files ({n}) and leave Aunori's as they came (\"git stash pop\" brings them back). Shall I? [y/N] "
    ["La próxima vez que entres se abrirá Aunori. Para volver a la pantalla de entrada: escribe «exit» y pulsa Ctrl + Alt + F1 (o F2)."]="Next time you sign in, Aunori will open. To go back to the login screen: type \"exit\" and press Ctrl + Alt + F1 (or F2)."
    ["Regresar a la versión anterior de Aunori ({version})"]="Go back to the previous version of Aunori ({version})"
    ["Liberar espacio (paquetes viejos que quedaron guardados)"]="Free up space (old packages that were kept)"
    ["Volver a una instantánea del sistema (cómo se hace)"]="Go back to a system snapshot (how to do it)"
    ["Flechas para moverte, q para salir"]="Arrow keys to move, q to leave"
    ["Ver el detalle de lo que falló"]="See the details of what failed"
    ["Elige un número y pulsa Intro: "]="Choose a number and press Enter: "
    ["Se corre: {orden}"]="Running: {orden}"
    ["Puede pedir tu contraseña."]="It may ask for your password."
    ["Listo."]="Done."
    ["No terminó: lo de arriba dice por qué."]="It did not finish: the text above says why."
    ["Intro para seguir."]="Press Enter to continue."
    ["¿Seguimos? [s/N] "]="Continue? [y/N] "
    ["Aunori pasa de {de} a {a}. Tus datos no se tocan. Si después usas «Actualizar Aunori», vuelve la versión nueva."]="Aunori goes from {de} to {a}. Your data is not touched. If you use \"Update Aunori\" later, the new version comes back."
    ["Hay cambios propios en los archivos de Aunori: no se regresó para no perderlos."]="Aunori's files have changes of your own: it did not go back, so as not to lose them."
    ["Una instantánea devuelve todo el sistema a como estaba un día; tus documentos no cambian."]="A snapshot takes the whole system back to how it was one day; your documents do not change."
    ["1. Reinicia y, en el menú de arranque, abre «Snapshots»."]="1. Restart and, in the boot menu, open \"Snapshots\"."
    ["2. Elige una de antes de que fallara y entra."]="2. Choose one from before it failed and start it."
    ["3. Si ahí todo funciona, acepta restaurarla cuando lo pregunte (o corre «limine-snapper-restore»)."]="3. If everything works there, accept restoring it when asked (or run \"limine-snapper-restore\")."
    ["Este sistema no toma instantáneas."]="This system does not take snapshots."
)
