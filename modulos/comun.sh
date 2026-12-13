# SPDX-License-Identifier: GPL-3.0-or-later
# modulos/comun.sh — funciones que comparten instalar, desinstalar y los módulos (10 §6–§9).
# Se carga con «. modulos/comun.sh»; no se ejecuta solo.

AUNORI_DIR="${AUNORI_DIR:-$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")/.." && pwd)}"
SIMULAR="${AUNORI_SIMULAR:-0}"
export AUNORI_DIR AUNORI_SIMULAR="$SIMULAR"

decir() { printf '  %s\n' "$*"; }
aviso() { printf '  ⚠ %s\n' "$*" >&2; }

# Orden de root: dice qué hace y lo corre con sudo (con --simular solo lo dice).
root() {
    if [ "$SIMULAR" = 1 ]; then
        printf '  [simular] sudo %s\n' "$*"
        return 0
    fi
    sudo "$@"
}

# Orden de la cuenta (sin sudo): con --simular solo la dice.
hacer() {
    if [ "$SIMULAR" = 1 ]; then
        printf '  [simular] %s\n' "$*"
        return 0
    fi
    "$@"
}

# ¿El archivo de sistema ya es idéntico a la fuente? (para no pedir sudo de más)
igual() { [ -f "$2" ] && cmp -s "$1" "$2"; }

# Áreas del motor que usa el instalador antes de enlazar la orden «aunori» en ~/.local/bin.
# Uso: motor_aunori <instalacion|hardware> <args…> [--json]
# Imprime el mensaje (o el resultado completo en JSON) y sale con 1 si la acción no fue bien.
motor_aunori() {
    python3 -I -B -c '
import importlib, json, sys
sys.path.insert(0, sys.argv[1])
area, args = sys.argv[2], sys.argv[3:]
if area not in ("instalacion", "hardware"):
    sys.exit(f"motor_aunori: área desconocida «{area}»")
como_json = "--json" in args
args = [a for a in args if a != "--json"]
r = importlib.import_module("aunori." + area).despachar(args, "cli")
print(json.dumps(r.como_dict(), ensure_ascii=False) if como_json else r.mensaje)
sys.exit(0 if r.ok else 1)
' "$AUNORI_DIR/motor" "$@"
}
