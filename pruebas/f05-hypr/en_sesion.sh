#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# F5 en la sesión real (sin Hyprland anidado). Recorre el mapa (06 §3–4) y las teclas con
# AUNORI.atajos.correr, como si se pulsaran, en los entornos 9 y 8 del mapa, que nadie usa: nunca
# toca las ventanas de la persona. Solo cierra las kitty que abrió (por su dirección) y al final
# vuelve al lugar donde estaba la persona. Sin la configuración de Aunori activa, se salta.
set -uo pipefail
AUNORI_DIR="$(cd "$(dirname "$0")/../.." && pwd)"
export HYPRLAND_INSTANCE_SIGNATURE="${HYPRLAND_INSTANCE_SIGNATURE:-$(ls -t "$XDG_RUNTIME_DIR/hypr/" 2>/dev/null | head -1)}"
if [ -z "$HYPRLAND_INSTANCE_SIGNATURE" ] || [ "$(readlink -f "${XDG_CONFIG_HOME:-$HOME/.config}/hypr")" != "$AUNORI_DIR/hypr" ]; then
    echo "En sesión: Hyprland de Aunori no está activo, se salta."; exit 0
fi
# Mueve las pantallas de verdad: solo cuando se pide, para no correrla con la persona usando el equipo
if [ "${AUNORI_EN_SESION:-0}" != 1 ]; then
    echo "En sesión: se salta (mueve tus pantallas). Para correrla sin usar el equipo: AUNORI_EN_SESION=1"; exit 0
fi
ventanas() { hyprctl clients -j | python3 -I -c 'import json,sys;print(" ".join(c["address"] for c in json.load(sys.stdin)))'; }
ANTES=" $(ventanas) "
# sin la lista de antes, toda ventana parecería de la prueba: mejor no correr
if ! hyprctl clients -j | python3 -I -c 'import json,sys; json.load(sys.stdin)' 2>/dev/null; then
    echo "En sesión: no pude leer las ventanas abiertas, se salta para no cerrar ninguna tuya."; exit 1
fi
DONDE=$(hyprctl activeworkspace -j | python3 -I -c 'import json,sys;print(json.load(sys.stdin)["id"])')
ENT_ANTES=$(( (DONDE % 200000) / 1000 )); [ "$ENT_ANTES" -ge 1 ] || ENT_ANTES=1
mia() { case "$ANTES" in *" $1 "*) return 1 ;; *) return 0 ;; esac; }
# Cerrar la ventana activa solo si la abrió la prueba
cerrar() {
    local a; a=$(hyprctl activewindow -j | python3 -I -c 'import json,sys;print(json.load(sys.stdin).get("address",""))' 2>/dev/null)
    if [ -n "$a" ] && mia "$a"; then hyprctl eval "hl.dispatch(hl.dsp.window.close({ window = 'address:$a' }))" >/dev/null; fi
    sleep 1.5
}
limpiar() {
    for a in $(ventanas); do
        mia "$a" && hyprctl eval "hl.dispatch(hl.dsp.window.close({ window = 'address:$a' }))" >/dev/null
    done
    sleep 1; hyprctl eval "AUNORI.escritorios.entorno_cambiar($ENT_ANTES)" >/dev/null; sleep 0.6
    hyprctl eval "AUNORI.escritorios.ir($DONDE)" >/dev/null
}
trap limpiar EXIT
bien=0; total=0
ev() { hyprctl eval "$1" >/dev/null; sleep "${2:-0.7}"; }
tecla() { ev "AUNORI.atajos.correr('$1')" "${2:-1.2}"; }
kitty() { hyprctl dispatch 'hl.dsp.exec_cmd("kitty")' >/dev/null; sleep 1.8; }
lugar() { hyprctl activeworkspace -j | python3 -I -c 'import json,sys;w=json.load(sys.stdin);print(w["id"],w["name"])'; }
es() { total=$((total + 1)); local v; v=$(lugar); if [ "$v" = "$2" ]; then bien=$((bien + 1)); else echo "  falla: $1 → «$v», esperaba «$2»"; fi; }
# Libre es común a todos los entornos: sus números dependen de lo que la persona tenga abierto
es_libre() { total=$((total + 1)); local v; v=$(lugar); case "$v" in 19999[0-9][0-9]\ libre-*) bien=$((bien + 1)) ;; *) echo "  falla: $1 → «$v», esperaba Libre" ;; esac; }
n_libres() { hyprctl workspaces -j | python3 -I -c 'import json,sys;print(sum(1 for w in json.load(sys.stdin) if 1999991 <= w["id"] <= 1999999))'; }
cumple() { total=$((total + 1)); if eval "$2"; then bien=$((bien + 1)); else echo "  falla: $1"; fi; }

# los ids esperados son los de la pantalla principal (k = 0): el foco va ahí primero
ev 'hl.dispatch(hl.dsp.focus({ monitor = AUNORI.pantallas.principal()[1].name }))' 0.6
# los grupos de prueba (entornos 8 y 9) que quedaron «abiertos» de otra corrida no cuentan
ev 'for g in pairs(AUNORI.escritorios.abiertos) do local e = tonumber(g:match("^%-?%d+:(%-?%d+):")); if e == 8 or e == 9 then AUNORI.escritorios.abiertos[g] = nil end end' 0.3
ev 'AUNORI.escritorios.entorno_cambiar(9)' 1;              es "entorno de prueba: su Inicio" "9001 inicio"
tecla rol-terminal 2;                                     es_libre "Super+K desde Inicio abre en Libre"
n1=$(hyprctl clients -j | grep -c '"class": "kitty"'); tecla rol-terminal
cumple "Super+K con kitty enfocada abre otra" '[ "$(hyprctl clients -j | grep -c "\"class\": \"kitty\"")" = "$((n1 + 1))" ]'
cerrar                                                    # la segunda, para seguir como antes
tecla inicio; kitty;                                      es_libre "red de seguridad: de Inicio a Libre"
NL=$(n_libres)
ev 'AUNORI.escritorios.escritorio(9)';                    es "Super+9 crea el siguiente, no el 9" "$((1999990 + NL + 1)) libre-$((NL + 1))"
kitty; tecla siguiente;                                   es_libre "Super+→ en bucle"
ev 'AUNORI.escritorios.abrir_grupo(9,3,"prueba")';        es "abrir un grupo: su Inicio" "9030 prueba-inicio"
kitty;                                                    es "lo que se abre en su Inicio va al 1" "9031 prueba-1"
ev 'AUNORI.escritorios.paso(-1)';                         es "Super+Ctrl+← del 1: su Inicio" "9030 prueba-inicio"
ev 'AUNORI.escritorios.paso(1)';                          es "Super+Ctrl+→ de su Inicio: el 1" "9031 prueba-1"
ev 'AUNORI.escritorios.grupo_paso(1)';                    es_libre "grupo siguiente: Libre"
ev 'AUNORI.escritorios.grupo_paso(-1)';                   es "grupo anterior" "9031 prueba-1"
cerrar;                                                   es "grupo vacío vuelve a su Inicio" "9030 prueba-inicio"
# Super+Shift+←/→: en el borde pasa al escritorio de al lado; tras el último crea uno
ev 'AUNORI.escritorios.abrir_grupo(9,4,"mueve")';         es "grupo para mover" "9040 mueve-inicio"
kitty; kitty
# Hyprland pone la nueva a un lado u otro según el puntero: se enfoca la de la derecha, la del borde
ev 'local ws = hl.get_active_workspace(); local der; for _, w in ipairs(hl.get_workspace_windows(ws.id) or {}) do if not der or w.at.x > der.at.x then der = w end end; if der then hl.dispatch(hl.dsp.focus({ window = "address:" .. der.address })) end' 0.4
tecla mover-right 1.2;                                    es "Super+Shift+→ en el borde: escritorio nuevo" "9042 mueve-2"
tecla mover-left 1.2;                                     es "Super+Shift+← en el borde: vuelve al anterior" "9041 mueve-1"
tecla mover-right 1.2
tecla mover-right 1.2;                                    es "sola en el último: no crea otro" "9042 mueve-2"
hayprueba() { [ -n "$(hyprctl clients -j | python3 -I -c 'import json,sys;print(" ".join(c["address"] for c in json.load(sys.stdin) if c["workspace"]["id"] in (9040,9041,9042)))')" ]; }
ev 'local a = AUNORI.escritorios.aqui(); if a and a.d and a.d.e == 9 and a.d.p == 4 then AUNORI.atajos.correr("cerrar-grupo") end' 1
cumple "Super+Ctrl+Q una vez solo pregunta" hayprueba
sleep 4.5   # la pregunta caduca: la siguiente vuelve a preguntar
# solo si seguimos en el entorno de prueba 9: nunca cerrar un grupo de la persona
ev 'local a = AUNORI.escritorios.aqui(); if a and a.d and a.d.e == 9 and a.d.p == 4 then AUNORI.atajos.correr("cerrar-grupo"); AUNORI.atajos.correr("cerrar-grupo") end' 2;                                     es "Super+Ctrl+Q cierra el grupo: al Inicio del entorno" "9001 inicio"
cumple "y sus ventanas" '[ -z "$(hyprctl clients -j | python3 -I -c "import json,sys;print(\" \".join(c[\"address\"] for c in json.load(sys.stdin) if c[\"workspace\"][\"id\"] in (9040,9041,9042)))")" ]'
# (renumerar Libre no se prueba aquí: es común y tiene las ventanas de la persona)
ev 'AUNORI.escritorios.entorno_cambiar(8)';               es "otro entorno: otra franja" "8001 inicio"
hyprctl dispatch 'hl.dsp.focus({workspace=5})' >/dev/null; sleep 1.2; es "fuera del mapa vuelve a Inicio" "8001 inicio"
v0=$(wpctl get-volume @DEFAULT_AUDIO_SINK@); tecla silenciar 1
cumple "Super+F1 silencia" 'wpctl get-volume @DEFAULT_AUDIO_SINK@ | grep -q MUTED'
tecla silenciar 1
cumple "Super+F1 otra vez quita el silencio" '[ "$(wpctl get-volume @DEFAULT_AUDIO_SINK@)" = "$v0" ]'
cumple "submapa de captura" 'hyprctl eval "AUNORI.atajos.captura(true)" >/dev/null && [ "$(hyprctl submap)" = "aunori-captura" ] && hyprctl eval "AUNORI.atajos.captura(false)" >/dev/null'
cumple "datos en caliente" '"$AUNORI_DIR/motor/bin/aunori" hypr generar | grep -q "en caliente"'
cumple "atajos.json contra 09 §5.6" 'python3 -I "$AUNORI_DIR/pruebas/f05-hypr/revisar_atajos.py" "${XDG_CACHE_HOME:-$HOME/.cache}/aunori/atajos.json"'
cumple "Hyprland responde" 'timeout 3 hyprctl version -j >/dev/null'

echo "En sesión: $bien de $total."
[ "$bien" -eq "$total" ]
