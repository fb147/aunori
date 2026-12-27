# SPDX-License-Identifier: GPL-3.0-or-later
# modulos/comun.sh — funciones que comparten instalar, desinstalar y los módulos (10 §6–§9).
# Se carga con «. modulos/comun.sh»; no se ejecuta solo.

AUNORI_DIR="${AUNORI_DIR:-$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")/.." && pwd)}"
SIMULAR="${AUNORI_SIMULAR:-0}"
export AUNORI_DIR AUNORI_SIMULAR="$SIMULAR"

# La consola de texto (TERM=linux, donde se instala sobre un sistema sin escritorio) no trae estos signos en su letra:
# se cambian por los que sí tiene. Los acentos, «» y ¿¡ se ven bien.
consola() {
    local x="$*"
    if [ "${TERM:-}" = linux ]; then
        x="${x//✓/√}"; x="${x//✗/x}"; x="${x//⚠/!}"; x="${x//›/>}"; x="${x//→/->}"; x="${x//…/...}"; x="${x//—/-}"; x="${x//“/\"}"; x="${x//”/\"}"; x="${x//•/·}"
    fi
    printf '%s' "$x"
}

# Un texto a lo ancho de la pantalla, con sangría y sin partir palabras. «instalar» pone AUNORI_ANCHO si hay una
# pantalla; sin él (una bitácora, una prueba) sale en una sola línea.
plegar() {
    local sangria="$1" siguiente="$2" ancho="${AUNORI_ANCHO:-0}" parrafo linea palabra; shift 2
    while IFS= read -r parrafo || [ -n "$parrafo" ]; do
        if [ "$ancho" -lt 20 ] || [ $((${#sangria} + ${#parrafo})) -lt "$ancho" ]; then
            printf '%s%s\n' "$sangria" "$parrafo"
        else
            linea=""
            while IFS= read -r -d ' ' palabra || [ -n "$palabra" ]; do
                if [ -z "$linea" ]; then linea="$sangria$palabra"
                elif [ $((${#linea} + ${#palabra} + 1)) -lt "$ancho" ]; then linea+=" $palabra"
                else printf '%s\n' "$linea"; linea="$siguiente$palabra"; fi
            done <<<"$parrafo"
            printf '%s\n' "${linea%$'\n'}"
        fi
        sangria="$siguiente"
    done <<<"$(consola "$*")"
}
decir() { plegar '  ' '  ' "$*"; }
aviso() { plegar "  $(consola ⚠) " '    ' "$*" >&2; }
# Lo que escribe otra orden, con la misma sangría
sangrar() { local l; while IFS= read -r l || [ -n "$l" ]; do decir "$l"; done; }

# Orden de root: dice qué hace y lo corre con sudo (con --simular solo lo dice).
root() {
    if [ "$SIMULAR" = 1 ]; then
        printf '  %s\n' "$(t "[simular] sudo {cmd}" cmd="$*")"
        return 0
    fi
    sudo "$@"
}

# Orden de la cuenta (sin sudo): con --simular solo la dice.
hacer() {
    if [ "$SIMULAR" = 1 ]; then
        printf '  %s\n' "$(t "[simular] {cmd}" cmd="$*")"
        return 0
    fi
    "$@"
}

# ¿Tiene batería propia? (la de un ratón o un mando no cuenta)
tiene_bateria() {
    local d
    for d in /sys/class/power_supply/*; do
        [ "$(cat "$d/type" 2>/dev/null)" = Battery ] && [ "$(cat "$d/scope" 2>/dev/null)" != Device ] && return 0
    done
    return 1
}

# ¿El archivo de sistema ya es idéntico a la fuente? (para no pedir sudo de más)
igual() { [ -f "$2" ] && cmp -s "$1" "$2"; }

# La sesión que abre la entrada directa (02 §5.1): la de respaldo si la persona la eligió para el encendido; si no,
# «Aunori», que cae sola al respaldo; y sin el módulo «niri», Hyprland a secas.
sesion_directa() {
    if [ ! -x /usr/lib/aunori/entrar ]; then echo hyprland
    elif grep -qsx 'Session=aunori-respaldo' /etc/sddm.conf.d/zz-aunori.conf; then echo aunori-respaldo
    else echo aunori; fi
}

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

# ── Idiomas para el instalador y los módulos (usa idiomas/<código>.json vía Python) ──────
_idioma_py() {
    if command -v python3 >/dev/null 2>&1; then
        PYTHONPATH="$AUNORI_DIR/motor" python3 -B -m aunori.idioma "$@" 2>/dev/null && return 0
    fi
    return 1
}

# Traduce una cadena con variables con nombre: t "Hola, {n}" n=Ana
t() {
    local texto="$1"; shift
    if [ "${AUNORI_IDIOMA:-}" = "es" ] && [ $# -eq 0 ]; then
        printf '%s' "$texto"
        return 0
    fi
    _idioma_py t "$texto" "$@" || printf '%s' "$texto"
}

# Lo que un módulo crea o quita (su lista «archivos»), con lo que va tras « # » en el idioma de la persona.
mostrar_archivos() {
    local l
    while IFS= read -r l; do
        case "$l" in
            "") ;;
            *" # "*) printf '    %s (%s)\n' "${l%% # *}" "$(t "${l#* # }")" ;;
            *) printf '    %s\n' "$l" ;;
        esac
    done <"$AUNORI_DIR/modulos/$1/archivos"
}

# Plurales: tn <cantidad> "<singular>" "<plural>" [clave=valor…]
tn() {
    _idioma_py n "$@" || printf '%s' "$3"
}

# Metadato del idioma activo (sn, sN, si, no…)
idioma_meta() {
    _idioma_py meta "$1" || { [ "$1" = "sn" ] && printf '[S/n]' || printf '[s/N]'; }
}

# Una pregunta: sin saltar de renglón al final, para que la respuesta quede junto a ella
decir_junto() { local x; x="$(plegar '  ' '  ' "$*")"; printf '%s ' "$x" >&2; }

# Pregunta sí/no con «sí» por defecto (Enter acepta). Devuelve 0 si sí, 1 si no.
# Sin respuesta posible (sin terminal o fin de la entrada) es «no», como antes de los idiomas.
preguntar_sn() {
    local sn r
    sn="$(idioma_meta sn)"
    decir_junto "$1 $sn"
    read -r r || return 1
    [ -z "$r" ] && return 0
    if _idioma_py es-no "$r"; then return 1; fi
    return 0
}

# Pregunta sí/no con «no» por defecto (Enter cancela). Devuelve 0 si sí, 1 si no.
preguntar_sN() {
    local sn r
    sn="$(idioma_meta sN)"
    decir_junto "$1 $sn"
    read -r r || return 1
    [ -z "$r" ] && return 1
    _idioma_py es-si "$r"
}

# Exporta el idioma activo si no viene ya del entorno (p. ej. heredado de «instalar»).
if [ -z "${AUNORI_IDIOMA:-}" ]; then
    AUNORI_IDIOMA="$(_idioma_py activo || echo en)"
fi
export AUNORI_IDIOMA
