#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Portabilidad del dotfile (10 §10): falla si en el repositorio, fuera de modulos/ y docs/,
# queda algo personal o propio de un equipo. Corre en cada instalación y antes de publicar.
# Solo lee lo que está en git (archivos versionados y los nuevos aún sin versionar).
set -uo pipefail
cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")/.." || exit 2

usuario="$(id -un)"
fallos=0

# Dónde se busca: todo menos modulos/, docs/ y esta misma prueba (que nombra los patrones).
donde=(-- . ':!modulos/' ':!docs/' ':!pruebas/portabilidad.sh')

revisar() {
    local nombre="$1" patron="$2"; shift 2                # y, si hace falta, lo que no se mira solo en esta
    local hallado
    hallado="$(git grep --untracked -n -I -P -e "$patron" "${donde[@]}" "$@" 2>/dev/null)"
    if [ -n "$hallado" ]; then
        printf '  FALLA %s (%s lugar(es)):\n' "$nombre" "$(printf '%s\n' "$hallado" | wc -l)"
        printf '%s\n' "$hallado" | cut -c1-160 | head -8 | sed 's/^/        /'
        fallos=$((fallos + 1))
    else
        printf '  OK    sin %s\n' "$nombre"
    fi
}

echo "Portabilidad de Aunori (08 §9):"
revisar "rutas /home/" '/home/'
# Si la cuenta se llama como una palabra que los documentos usan («prueba», «sol»…), se busca solo
# donde nombra a alguien (~cuenta, cuenta@…, /Users/cuenta); si no, en cualquier lugar.
if git grep -q -w -i -F -e "$usuario" -- docs/ 2>/dev/null; then
    revisar "la cuenta de quien construye («$usuario») como nombre" "(~|/Users/)\Q$usuario\E(?![A-Za-z0-9_-])|(?<![A-Za-z0-9_.-])\Q$usuario\E@"
else
    revisar "el nombre de la cuenta de quien construye («$usuario»)" "(?<![A-Za-z0-9_-])\Q$usuario\E(?![A-Za-z0-9_-])"
fi
revisar "pantallas escritas fijas (eDP-1, HDMI-A-1)" '\beDP-1\b|\bHDMI-A-1\b'
# en programas.json son nombres de apps que se pueden instalar, no carpetas
revisar "carpetas personales fijas" '(?i)(Nextcloud\d+|Dropbox|OneDrive|iCloud)' ':!plantillas/programas.json'
revisar "coordenadas" '(?i)"?\b(lat|lon|lng|latitud|longitud|latitude|longitude)\b"?\s*[:=]\s*-?\d{1,3}\.\d+|-?\b\d{1,3}\.\d{4,}\s*,\s*-?\d{1,3}\.\d{4,}\b'
revisar "secretos (llaves de Google: ya29., 1//…, GOCSPX-)" 'ya29\.[A-Za-z0-9_-]{10}|"1//[A-Za-z0-9_-]{10}|GOCSPX-[A-Za-z0-9_-]{6}'
revisar "direcciones de correo" '[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}\b'

if [ "$fallos" -eq 0 ]; then
    echo "Portabilidad: todo bien."
    exit 0
fi
echo "Portabilidad: $fallos patrón(es) con hallazgos."
exit 1
