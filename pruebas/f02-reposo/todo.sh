#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Pruebas automáticas de F2 (13, 08 §10): sin sudo y sin dormir el equipo.
# Las físicas (diez ciclos, la funda, la tapa, batería al 5 %) se hacen a mano.
set -uo pipefail
R="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")/../.." && pwd)"
total=0 bien=0
correr() {
    total=$((total + 1))
    printf '\n\033[1m%s\033[0m\n' "$1"; shift
    if "$@"; then bien=$((bien + 1)); fi
}
correr "aunori-raiz: acciones de reposo" python3 -I -B "$R/pruebas/f02-reposo/raiz_reposo.py"
correr "diario del reposo" python3 -I -B "$R/pruebas/f02-reposo/diario.py"
# Solo los módulos que este equipo instaló (instalacion.json): en uno sin NVIDIA o sin batería,
# el instalador ni los ofrece
instalados=" $(python3 -I -c 'import json, os, pathlib
p = pathlib.Path(os.environ.get("XDG_CONFIG_HOME") or pathlib.Path.home() / ".config") / "aunori" / "instalacion.json"
try: print(" ".join(json.loads(p.read_text()).get("modulos", [])))
except Exception: pass' 2>/dev/null) "
for m in raiz nvidia hibernacion reposo guardian; do
    if [[ "$instalados" == *" $m "* ]]; then
        correr "módulo $m" "$R/modulos/$m/probar"
    else
        printf '\n\033[1mmódulo %s\033[0m\n  —     no está instalado en este equipo: se salta\n' "$m"
    fi
done
correr "portabilidad" "$R/pruebas/portabilidad.sh"
printf '\nF2: %s de %s en verde.\n' "$bien" "$total"
[ "$bien" -eq "$total" ]
