#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# El menú de una app en la bandeja (05 §2.3), con una app falsa en su propio bus de sesión y sin ventana a
# la vista: se leen sus opciones, se entra a un submenú y lo elegido le llega a la app.
set -uo pipefail
cd "$(dirname "$0")/../.."
if [ -z "${WAYLAND_DISPLAY:-}" ] || ! command -v qs >/dev/null || ! command -v dbus-run-session >/dev/null || ! python3 -c 'from gi.repository import Gio' 2>/dev/null; then
    echo "Bandeja: sin sesión gráfica o sin lo necesario, se salta."; exit 0
fi
# Un bus sin servicios que arrancar: el de siempre despertaría el portal del escritorio, que ahí se cae al salir
bus=$(mktemp); trap 'rm -f "$bus"' EXIT
cat >"$bus" <<'FIN'
<!DOCTYPE busconfig PUBLIC "-//freedesktop//DTD D-Bus Bus Configuration 1.0//EN" "http://www.freedesktop.org/standards/dbus/1.0/busconfig.dtd">
<busconfig><type>session</type><listen>unix:tmpdir=/tmp</listen><policy context="default"><allow send_destination="*" eavesdrop="true"/><allow eavesdrop="true"/><allow own="*"/></policy></busconfig>
FIN
probar() {   # lo que se elige (con |) · lo que debe salir…
    local pasos="$1" sal mal=0; shift
    sal=$(QT_QPA_PLATFORM=offscreen AUNORI_BANDEJA="$pasos" timeout 25 dbus-run-session --config-file="$bus" -- bash -c \
          'python3 -I pruebas/f06-barras/app_falsa.py & p=$!; qs -p shell/galeria_bandeja.qml 2>&1; sleep 0.3; kill $p' 2>&1)
    for x in "$@"; do
        if ! grep -qF -- "$x" <<<"$sal"; then mal=$((mal + 1)); echo "  falla ($pasos): falta $x"; grep -E "BANDEJA|ELEGIDO|ERROR|TypeError" <<<"$sal" | head -6; fi
    done
    return "$mal"
}
probar "Abrir la app" '["Abrir la app","",false,false],"-",["Silenciar","hecho",false,false],["Estado","",false,true],["Sin permiso","",true,false],["Salir","",false,false]' \
       "ELEGIDO _Abrir la app" "BANDEJA fin" &
a=$!
probar "Estado|<b>Ausente</b>" '["Atrás","atras",false,false],"-",["Disponible","",false,false],["<b>Ausente</b>","",false,false]' "ELEGIDO <b>Ausente</b>" &
b=$!
probar "Estado|Atrás|Salir" "ELEGIDO Salir" "BANDEJA fin" &
c=$!
mal=0
for p in $a $b $c; do wait $p || mal=$((mal + $?)); done
echo "Bandeja: $([ "$mal" -eq 0 ] && echo "menú, submenú y lo elegido, bien" || echo "$mal con fallas")."
[ "$mal" -eq 0 ]
