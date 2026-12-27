#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# F7 en la sesión real (sin Hyprland anidado): crea un entorno de prueba con un elemento (carpeta
# temporal), entra a su grupo con el motor, comprueba el nombre del escritorio, el arranque y el
# borde del elemento (06 §6.2), vuelve, y lo quita todo con Deshacer (no deja nada en la papelera).
# Al final la persona queda donde estaba. Sin la sesión de Aunori, se salta.
set -uo pipefail
AUNORI_DIR="$(cd "$(dirname "$0")/../.." && pwd)"
export HYPRLAND_INSTANCE_SIGNATURE="${HYPRLAND_INSTANCE_SIGNATURE:-$(ls -t "$XDG_RUNTIME_DIR/hypr/" 2>/dev/null | head -1)}"
bien=0; total=0
cumple() { total=$((total + 1)); if eval "$2"; then bien=$((bien + 1)); else echo "  falla: $1"; fi; }
if ! hyprctl eval 'return AUNORI and AUNORI.escritorios and 1' >/dev/null 2>&1 || ! systemctl --user is-active -q aunori-shell; then
    echo "F7 en sesión: sin la sesión de Aunori, se salta."; exit 0
fi
# Mueve las pantallas de verdad: solo cuando se pide, para no correrla con la persona usando el equipo
if [ "${AUNORI_EN_SESION:-0}" != 1 ]; then
    echo "F7 en sesión: se salta (mueve tus pantallas). Para correrla sin usar el equipo: AUNORI_EN_SESION=1"; exit 0
fi
lugar() { hyprctl activeworkspace -j | python3 -I -c 'import json,sys;print(json.load(sys.stdin)["name"])'; }
DONDE=$(hyprctl activeworkspace -j | python3 -I -c 'import json,sys;print(json.load(sys.stdin)["id"])')
# el entorno de la persona: de lo que guarda el motor (en Libre, el número de escritorio no lo dice)
ENT=$(cat "${XDG_STATE_HOME:-$HOME/.local/state}/aunori/entorno" 2>/dev/null || echo $(( (DONDE % 200000) / 1000 )))
T=$(mktemp -d)
ANTES=" $(hyprctl clients -j | python3 -I -c 'import json,sys;print(" ".join(c["address"] for c in json.load(sys.stdin)))') "

# los nombres esperados son los de la pantalla principal: el foco va ahí primero
hyprctl eval 'hl.dispatch(hl.dsp.focus({ monitor = AUNORI.pantallas.principal().name }))' >/dev/null; sleep 0.6
CREADO=$(aunori entorno crear vacia "Prueba F7" --json | python3 -I -c 'import json,sys;print(json.load(sys.stdin)["datos"]["registro"])')
AGREGADO=$(aunori elemento agregar "Prueba F7" "Radio" PRB Jade "$T/Radio" --json | python3 -I -c 'import json,sys;print(json.load(sys.stdin)["datos"]["registro"])')
ARRANQUE=$(aunori elemento arranque prb "kitty --title aunori-prueba-f7" --json | python3 -I -c 'import json,sys;print(json.load(sys.stdin)["datos"]["registro"])')
cumple "el mapa llega a Hyprland" '[ -n "$(grep -o "sigla = \"PRB\"" ~/.cache/aunori/hypr/datos.lua)" ]'
cumple "grupo ir entra al grupo del elemento" 'aunori grupo ir prb >/dev/null && [ "$(lugar)" = "PRB-1" ]'
sleep 2
cumple "su arranque se abrió ahí" 'hyprctl clients -j | python3 -I -c "import json,sys;sys.exit(0 if any(c[\"title\"]==\"aunori-prueba-f7\" and c[\"workspace\"][\"name\"]==\"PRB-1\" for c in json.load(sys.stdin)) else 1)"'
cumple "el borde toma el color del elemento" '! hyprctl getoption general:col.active_border | grep -q "$(python3 -I -c "import sys;sys.path.insert(0,\"$AUNORI_DIR/motor\");from aunori import hypr;print(hypr.armar()[\"colores\"][\"borde_activo\"][0][5:11])")"'
cumple "la barra lateral existe por pantalla" '[ "$(hyprctl layers -j | grep -c "\"namespace\": \"aunori-lateral\"")" -eq "$(hyprctl monitors -j | python3 -I -c "import json,sys;print(len(json.load(sys.stdin)))")" ]'
cumple "su carpeta con su «CONTEXTO Radio.md»" '[ -f "$T/Radio/CONTEXTO Radio.md" ]'
# el Inicio solo se dibuja a la vista: con una ventana delante, su capa no está (a propósito)
cumple "cerrar el grupo cierra sus ventanas y vuelve a Inicio" 'aunori grupo cerrar prb >/dev/null && sleep 1 && [ "$(lugar)" = "inicio" ] && hyprctl layers -j | grep -q "\"namespace\": \"aunori-inicio\""'
cumple "deshacer la creación antes que lo de después se rechaza" '! aunori accion deshacer "$CREADO" >/dev/null 2>&1'
cumple "deshacer en orden quita el entorno y su elemento" 'aunori accion deshacer "$ARRANQUE" >/dev/null && aunori accion deshacer "$AGREGADO" >/dev/null && aunori accion deshacer "$CREADO" >/dev/null; ! aunori entorno listar | grep -q "Prueba F7"'
rmdir "$HOME/Prueba F7" 2>/dev/null   # la carpeta vacía que el entorno de prueba dejó en la raíz
aunori entorno entrar "$ENT" >/dev/null 2>&1; hyprctl eval "AUNORI.escritorios.ir($DONDE)" >/dev/null; sleep 0.6
cumple "queda donde estaba" '[ "$(hyprctl activeworkspace -j | python3 -I -c "import json,sys;print(json.load(sys.stdin)[\"id\"])")" = "$DONDE" ]'
# por si algo falló a la mitad: solo las ventanas que abrió la prueba
for a in $(hyprctl clients -j | python3 -I -c 'import json,sys;print(" ".join(c["address"] for c in json.load(sys.stdin) if c["title"]=="aunori-prueba-f7"))'); do
    case "$ANTES" in *" $a "*) ;; *) hyprctl eval "hl.dispatch(hl.dsp.window.close({ window = 'address:$a' }))" >/dev/null ;; esac
done
rm -rf "$T"
echo "F7 en sesión: $bien de $total."
[ "$bien" -eq "$total" ]
