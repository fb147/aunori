#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# El aviso que se va solo de la esquina se queda en el centro de avisos (05 §5), y al borrarlo de ahí se suelta. Con los
# banners de verdad, en su propio bus de sesión y con ajustes de fábrica: ni ventana a la vista, ni sonido, ni nada de la persona.
set -uo pipefail
cd "$(dirname "$0")/../.."
if [ -z "${WAYLAND_DISPLAY:-}" ] || ! command -v qs >/dev/null || ! command -v dbus-run-session >/dev/null || ! command -v notify-send >/dev/null; then
    echo "Avisos: sin sesión gráfica o sin lo necesario, se salta."; exit 0
fi
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
sal=$(QT_QPA_PLATFORM=offscreen AUNORI_SIN_SISTEMA=1 XDG_CONFIG_HOME="$T/config" XDG_STATE_HOME="$T/state" \
      timeout 25 dbus-run-session --config-file=pruebas/bus_limpio.conf -- qs -p shell/galeria_avisos.qml 2>&1)
mal=0
hay() { grep -qF -- "AVISOS $2" <<<"$sal" || { mal=$((mal + 1)); echo "  falla: $1"; }; }
hay "los dos salen en la esquina" "llegaron banners=2"
hay "al irse solos, el normal se queda en el centro y el efímero no" "solos banners=0 centro=Se queda memoria=1"
hay "borrado del centro, no queda en memoria" "borrado banners=0 centro= memoria=0"
[ "$mal" -eq 0 ] || grep -E "AVISOS|ERROR|TypeError" <<<"$sal" | head -8
echo "Avisos: $([ "$mal" -eq 0 ] && echo "se quedan en el centro hasta borrarlos, bien" || echo "$mal con fallas")."
[ "$mal" -eq 0 ]
