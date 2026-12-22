#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# La pantalla de bloqueo sin bloquear nada (04 §6.3): se dibuja sin ventana a la vista, a diez tamaños (de 1024 × 768
# a 3840 × 2160, y uno vertical), en todos sus estados y con títulos largos, y se mide que nada se encime ni se salga.
# Tres estilos de reloj, con música y la letra al 140 %. La contraseña es de mentira: nunca llega a PAM.
set -uo pipefail
cd "$(dirname "$0")/../.."
if [ -z "${WAYLAND_DISPLAY:-}" ] || ! command -v qs >/dev/null || ! command -v dbus-run-session >/dev/null || ! python3 -c 'from gi.repository import Gio' 2>/dev/null; then
    echo "Bloqueo: sin sesión gráfica o sin lo necesario, se salta."; exit 0
fi
casa=$(mktemp -d); trap 'rm -rf "$casa"' EXIT
probar() {   # nombre · letra (%) · estilo · música (sí|no)
    local h="$casa/$1" sal
    mkdir -p "$h/.config/aunori" "$h/.cache/aunori"
    python3 tema/generar_paletas.py --tablas "$h/.cache/aunori/paletas" >/dev/null 2>&1 || cp -r "${XDG_CACHE_HOME:-$HOME/.cache}/aunori/paletas" "$h/.cache/aunori/"
    python3 tema/generar_iconos.py "$h/.cache/aunori/iconos" >/dev/null
    printf '{"version":1,"apariencia":{"paisaje":"mar","lite":true,"bloqueo":"%s"},"accesibilidad":{"texto":%s}}' "$3" "$2" >"$h/.config/aunori/ajustes.json"
    sal=$(HOME="$h" XDG_CONFIG_HOME="$h/.config" XDG_CACHE_HOME="$h/.cache" XDG_STATE_HOME="$h/.state" QT_QPA_PLATFORM=offscreen AUNORI_SIN_SISTEMA=1 \
          MUSICA="$4" timeout 60 dbus-run-session --config-file=pruebas/bus_limpio.conf -- bash -c '
              [ "$MUSICA" = sí ] && { python3 -I pruebas/f06-barras/musica_falsa.py & m=$!; }
              qs -p shell/galeria_bloqueo.qml 2>&1; [ -n "${m:-}" ] && kill "$m"' 2>&1 | sed 's/\x1b\[[0-9;]*m//g')
    grep -E "BLOQUEO mal|TypeError|ReferenceError|Binding loop|is not a type|unavailable" <<<"$sal" | sort -u | head -8 | sed "s/^/  $1: /"
    grep -oE "BLOQUEO [0-9]+ casos.*" <<<"$sal" | sed "s/^BLOQUEO/Bloqueo ($1):/"
    grep -q "BLOQUEO [0-9]* casos, 0 mal" <<<"$sal" && ! grep -qE "TypeError|ReferenceError|Binding loop" <<<"$sal"
}
mal=0; ps=()
probar clasico 100 clasico no & ps+=($!)
probar minimo-con-musica 100 minimo sí & ps+=($!)
probar espacial-letra-grande 140 espacial sí & ps+=($!)
for p in "${ps[@]}"; do wait "$p" || mal=$((mal + 1)); done
[ "$mal" -eq 0 ]
