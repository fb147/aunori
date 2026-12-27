#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# El instalador en un equipo que no tiene nada (10 §7), sin instalar: con un pacman de mentira que, como el de verdad, sale
# con error cuando un paquete no está en los repositorios (lo de AUR) o cuando falta algo. Cada uso, juntos, ninguno, en
# los dos idiomas, y las cinco preguntas contestadas en una terminal de 80 columnas.
set -uo pipefail
cd "$(dirname "$0")/../.."
d=$(mktemp -d); trap 'rm -rf "$d"' EXIT
mkdir "$d/bin"; cat > "$d/bin/pacman" <<'P'
#!/usr/bin/env bash
aur=" visual-studio-code-bin papirus-folders epic-games-launcher-bin "
case "$1" in
    -T) shift; printf '%s\n' "$@"; exit 127 ;;
    -Si) shift; r=0; for x in "$@"; do [ "$x" = -- ] && continue; if [[ "$aur" == *" $x "* ]]; then r=1; else printf 'Name            : %s\n' "$x"; fi; done; exit $r ;;
    *) exit 1 ;;
esac
P
chmod +x "$d/bin/pacman"
unset XDG_CONFIG_HOME XDG_STATE_HOME XDG_DATA_HOME XDG_CACHE_HOME AUNORI_IDIOMA HYPRLAND_INSTANCE_SIGNATURE
bien=0; total=0
mira() {   # nombre · lo que debe decir, separado por «|» · salida · código
    local falta="" x; total=$((total + 1))
    IFS='|' read -r -a pide <<<"$2"; for x in "${pide[@]}"; do grep -qF -- "$x" "$3" || falta+=" «$x»"; done
    if [ "$4" = 0 ] && [ -z "$falta" ] && ! grep -qE "Se detuvo|Stopped at|Traceback|unbound|sin asignar" "$3"; then bien=$((bien + 1)); else echo "falla: $1 (código $4)${falta:+, no dice$falta}"; tail -n 6 "$3" | sed 's/^/    /'; fi
}
corre() { mkdir -p "$d/$1"; HOME="$d/$1" PATH="$d/bin:$PATH" timeout 60 ./instalar --simular "${@:2}" </dev/null >"$d/$1.txt" 2>&1; echo $? >"$d/$1.sale"; }
juntas() { while [ "$(jobs -rp | wc -l)" -ge 4 ]; do sleep 0.1; done; }
for u in estudiar oficina programar jugar foto ninguno estudiar,jugar estudiar,oficina,programar,jugar,foto; do for i in es en; do juntas; corre "$u-$i" --idioma $i --usos $u & done; done
if command -v script >/dev/null; then
    mkdir "$d/preguntas"
    (for r in "1 4" "" ""; do sleep 0.3; printf '%s\n' "$r"; done; sleep 12) |
        HOME="$d/preguntas" PATH="$d/bin:$PATH" TERM=linux timeout 60 script -qec "stty cols 80 rows 40; ./instalar --simular --idioma es" /dev/null >"$d/preguntas.txt" 2>&1 &
fi
wait
for i in es en; do
    [ $i = es ] && fin="Simulación terminada" || fin="Dry run finished"
    for x in "estudiar|libreoffice-fresh|hunspell" "oficina|libreoffice-fresh" "programar|visual-studio-code-bin" "jugar|juegos" "foto|gimp|kdenlive|obs-studio" "ninguno|okular|zen-browser-bin" "estudiar,jugar|libreoffice-fresh|juegos" "estudiar,oficina,programar,jugar,foto|libreoffice-fresh|visual-studio-code-bin|juegos|gimp"; do
        u=${x%%|*}; mira "$u ($i)" "${x#*|}|$fin" "$d/$u-$i.txt" "$(cat "$d/$u-$i.sale")"
    done
done
grep -q "libreoffice\|visual-studio\|gimp" "$d/ninguno-es.txt" && { echo "falla: «ninguno» instala de más"; total=$((total + 1)); }
if [ -s "$d/preguntas.txt" ]; then
    mira "las preguntas" "¿Para qué la vas a usar?|¿Instalar lo recomendado?|Nori, el asistente|ya no hay más preguntas|Usos: estudiar jugar" "$d/preguntas.txt" 0
    total=$((total + 1)); sed -n '/ya no hay más preguntas/,$p' "$d/preguntas.txt" | grep -qE '\[(S/n|s/N)\]' && echo "falla: después de la última pregunta hay otra" || bien=$((bien + 1))
fi
# Los módulos corren después de la última pregunta: ninguno puede hacer otra (pacman y paru, siempre con «--noconfirm»)
total=$((total + 1)); preguntan=$(sed -E 's/"\$\(t ".*//' modulos/*/instalar | grep -E '(pacman|paru) +(-S[yu]*|-R[a-z]*) ' | grep -v -- '--noconfirm')
if [ -z "$preguntan" ]; then bien=$((bien + 1)); else echo "falla: un módulo se detendría a preguntar:"; echo "$preguntan" | sed 's/^/    /'; fi
echo "Instalador: $bien de $total bien."
[ "$bien" = "$total" ]
