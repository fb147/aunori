#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# La tarjeta del asistente solo con el teclado (05 §20): fuera de pantalla, con teclas de mentira y programas falsos que
# apuntan lo que se les pide. No toca la sesión, el portapapeles ni el servicio. Sin sesión gráfica, qs o QtTest, se salta.
set -uo pipefail
cd "$(dirname "$0")/../.."
if [ -z "${WAYLAND_DISPLAY:-}" ] || ! command -v qs >/dev/null || [ ! -d /usr/lib/qt6/qml/QtTest ]; then
    echo "Teclado del asistente: sin con qué probarlo, se salta."; exit 0
fi
t=$(mktemp -d /tmp/aunori-f18-teclado-XXXXXX)
mkdir -p "$t/bin" "$t/run/aunori/asistente" "$t/casa"
for x in aunori-asistente aunori systemd-run hyprctl; do printf '#!/bin/sh\necho "%s $*" >>"%s/pedido"\n' "$x" "$t" >"$t/bin/$x"; chmod +x "$t/bin/$x"; done
touch "$t/pedido"
sale=$(env HOME="$t/casa" XDG_RUNTIME_DIR="$t/run" XDG_CONFIG_HOME="$t/casa/.config" XDG_CACHE_HOME="$t/casa/.cache" XDG_STATE_HOME="$t/casa/.state" \
       PATH="$t/bin:$PATH" QT_QPA_PLATFORM=offscreen QT_QPA_PLATFORMTHEME= AUNORI_IDIOMA=es timeout 20 qs -p shell/galeria_teclado_asistente.qml 2>&1)
mal=0
echo "$sale" | grep -E 'falla:|teclado:' | sed 's/.*\(  falla:\|teclado:\)/\1/'
echo "$sale" | grep -qE 'teclado: ([0-9]+) de \1$' || { mal=1; echo "$sale" | grep -E 'ERROR|WARN|FAIL' | head -8; }
for x in "aunori-asistente escrito listo" "aunori-asistente confirmar no" "aunori accion deshacer r1" "aunori-asistente leer" "aunori-asistente nuevo" "wl-copy" "aunori-asistente escrito ok"; do
    grep -qF -- "$x" "$t/pedido" || { mal=1; echo "  falla: no pidió «$x»"; }
done
[ "$mal" -eq 0 ] && rm -rf "$t" || { echo "  carpeta de la prueba: $t"; cat "$t/pedido" | cut -c1-120; }
exit "$mal"
