#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# La barra cuando no cabe todo (05 §2.5): se dibuja sin ventana a la vista, con grupos, escritorios y apps
# inventados, a nueve anchos (de 720 a 2560 px), y se mide que nada se encime, que nada se salga y que lo
# calculado sea lo que se ve. Aparte, con música y seis apps en la bandeja, y con la letra al 140 %.
#   barra.sh [CARPETA]   guarda además fotos de los casos típicos
set -uo pipefail
cd "$(dirname "$0")/../.."
if [ -z "${WAYLAND_DISPLAY:-}" ] || ! command -v qs >/dev/null || ! command -v dbus-run-session >/dev/null || ! python3 -c 'from gi.repository import Gio' 2>/dev/null; then
    echo "Barra: sin sesión gráfica o sin lo necesario, se salta."; exit 0
fi
casa=$(mktemp -d); trap 'rm -rf "$casa"' EXIT
cat >"$casa/bus.conf" <<'FIN'
<!DOCTYPE busconfig PUBLIC "-//freedesktop//DTD D-Bus Bus Configuration 1.0//EN" "http://www.freedesktop.org/standards/dbus/1.0/busconfig.dtd">
<busconfig><type>session</type><listen>unix:tmpdir=/tmp</listen><policy context="default"><allow send_destination="*" eavesdrop="true"/><allow eavesdrop="true"/><allow own="*"/></policy></busconfig>
FIN
probar() {   # nombre · letra (%) · apps en la bandeja · música (sí|no)
    local h="$casa/$1" sal
    mkdir -p "$h/.config/aunori" "$h/.cache/aunori" "${FOTOS:-$h}/$1"
    python3 tema/generar_paletas.py --tablas "$h/.cache/aunori/paletas" >/dev/null 2>&1 || cp -r "${XDG_CACHE_HOME:-$HOME/.cache}/aunori/paletas" "$h/.cache/aunori/"
    python3 tema/generar_iconos.py "$h/.cache/aunori/iconos" >/dev/null
    printf '{"version":1,"apariencia":{"paisaje":"bosque","lite":true},"accesibilidad":{"texto":%s}}' "$2" >"$h/.config/aunori/ajustes.json"
    sal=$(HOME="$h" XDG_CONFIG_HOME="$h/.config" XDG_CACHE_HOME="$h/.cache" XDG_STATE_HOME="$h/.state" QT_QPA_PLATFORM=offscreen AUNORI_SIN_SISTEMA=1 \
          AUNORI_BARRA_FOTO="${FOTOS:+$FOTOS/$1}" BANDEJA="$3" MUSICA="$4" timeout 90 dbus-run-session --config-file="$casa/bus.conf" -- bash -c '
              p=(); for ((i = 0; i < BANDEJA; i++)); do python3 -I pruebas/f06-barras/app_falsa.py & p+=($!); done
              [ "$MUSICA" = sí ] && { python3 -I pruebas/f06-barras/musica_falsa.py & p+=($!); }
              qs -p shell/galeria_barra.qml 2>&1; [ ${#p[@]} -gt 0 ] && kill "${p[@]}"' 2>&1 | sed 's/\x1b\[[0-9;]*m//g')
    grep -E "BARRA mal|TypeError|ReferenceError|Binding loop" <<<"$sal" | sort -u | head -8 | sed "s/^/  $1: /"
    grep -oE "BARRA [0-9]+ casos.*" <<<"$sal" | sed "s/^BARRA/Barra ($1):/"
    grep -q "BARRA [0-9]* casos, 0 mal" <<<"$sal" && ! grep -qE "TypeError|ReferenceError|Binding loop" <<<"$sal"
}
FOTOS="${1:-}"; mal=0; ps=()
probar normal 100 0 no & ps+=($!)
probar llena 100 6 sí & ps+=($!)
probar letra-grande 140 6 sí & ps+=($!)
for p in "${ps[@]}"; do wait "$p" || mal=$((mal + 1)); done
[ "$mal" -eq 0 ]
