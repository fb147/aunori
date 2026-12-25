#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Rendimiento (01 §6.4, 02 §7): cada orden del motor en menos de 100 ms (la lectura de todo Ajustes, 400); con la sesión abierta, el
# shell en reposo con menos de 1 % de CPU (20 s sin tocar nada, con el fondo vivo quieto), el fondo vivo a la vista con menos
# de 4 % y menos de 500 MB de memoria propia.
set -uo pipefail
cd "$(dirname "$0")/../.."
fallos=0
medir() {   # orden y máximo en ms
    local o="$1" max="$2" t0 ms
    t0=$(date +%s%N)
    for _ in 1 2 3 4 5; do motor/bin/aunori $o --json >/dev/null 2>&1; done
    ms=$(( ($(date +%s%N) - t0) / 5000000 ))
    if [ "$ms" -lt "$max" ]; then echo "  OK    aunori $o: $ms ms"; else echo "  FALLA aunori $o: $ms ms (máximo $max)"; fallos=$((fallos + 1)); fi
}
for o in "apariencia estado" "entorno listar" "accion catalogo" "apariencia luz fuerte --simular"; do medir "$o" 100; done
# La lectura de todo Ajustes junta unas 20 consultas al sistema, en paralelo: se abre una vez por visita
medir "ajustes estado" 400
pid=$(systemctl --user show -p MainPID --value aunori-shell 2>/dev/null)
if [ -n "$pid" ] && [ "$pid" != 0 ]; then
    # el fondo vivo anima a 30 pasos por segundo cuando se ve: el reposo se mide con él quieto,
    # y él aparte, con su propio máximo
    qs -c aunori ipc call fondo quieto 25 >/dev/null 2>&1; sleep 1
    qs -c aunori ipc call revisor cuadros empezar >/dev/null 2>&1
    t1=$(awk '{print $14 + $15}' "/proc/$pid/stat"); sleep 20; t2=$(awk '{print $14 + $15}' "/proc/$pid/stat")
    # en reposo, nada se dibuja (01 §15): solo la cápsula de Rendimiento, un cuadro cada 5 s
    cuadros=$(qs -c aunori ipc call revisor cuadros leer 2>/dev/null | python3 -I -c '
import json, sys
try:
    d = json.load(sys.stdin)
except ValueError:
    d = []
print(" ".join(f"{c["ventana"]}@{c["pantalla"]}:{c["porSegundo"]}" for c in d if c["porSegundo"] > 1) or "ok")')
    if [ "$cuadros" = ok ]; then echo "  OK    en reposo ninguna ventana dibuja más de 1 cuadro por segundo"; else echo "  FALLA en reposo se dibuja: $cuadros"; fallos=$((fallos + 1)); fi
    cpu=$(( (t2 - t1) * 1000 / (20 * $(getconf CLK_TCK)) ))   # décimas de %
    qs -c aunori ipc call fondo quieto 0 >/dev/null 2>&1; sleep 1
    # dos intentos, como en F6: justo después de otra fase (F15 abre la bienvenida) el primero puede caer
    # en lo que esa dejó andando; el segundo mide solo el fondo
    for intento in 1 2; do
        qs -c aunori ipc call revisor cuadros empezar >/dev/null 2>&1
        f1=$(awk '{print $14 + $15}' "/proc/$pid/stat"); sleep 10; f2=$(awk '{print $14 + $15}' "/proc/$pid/stat")
        fondo=$(( (f2 - f1) * 1000 / (10 * $(getconf CLK_TCK)) ))
        [ "$fondo" -lt 40 ] && break
    done
    # lo que respira va a pasos (30 por segundo), nunca a la frecuencia del monitor: un halo a 240 Hz gastaba 23 W de gráfica.
    # Hasta 70: con batería, el fondo al 75 % (Escena.qml, layer) dibuja dos cuadros por paso
    rapidas=$(qs -c aunori ipc call revisor cuadros leer 2>/dev/null | python3 -I -c '
import json, sys
try:
    d = json.load(sys.stdin)
except ValueError:
    d = []
print(" ".join(f"{c["ventana"]}@{c["pantalla"]}:{c["porSegundo"]}" for c in d if c["porSegundo"] > 70) or "ok")')
    if [ "$rapidas" = ok ]; then echo "  OK    sin tocar nada, ninguna ventana dibuja más de 70 cuadros por segundo"; else echo "  FALLA se dibuja sin parar: $rapidas"; fallos=$((fallos + 1)); fi
    if [ "$fondo" -lt 40 ]; then echo "  OK    con el fondo vivo (si se ve): $((fondo / 10)).$((fondo % 10)) % de CPU"; else echo "  FALLA con el fondo vivo: $((fondo / 10)).$((fondo % 10)) % de CPU (máximo 4 %)"; fallos=$((fallos + 1)); fi
    anon=$(awk '/^Pss_Anon:/{print int($2 / 1024)}' "/proc/$pid/smaps_rollup")
    if [ "$cpu" -lt 10 ]; then echo "  OK    shell en reposo: $((cpu / 10)).$((cpu % 10)) % de CPU"; else echo "  FALLA shell en reposo: $((cpu / 10)).$((cpu % 10)) % de CPU (máximo 1 %)"; fallos=$((fallos + 1)); fi
    if [ "$anon" -lt 500 ]; then echo "  OK    memoria propia del shell: $anon MB"; else echo "  FALLA memoria propia del shell: $anon MB (máximo 500)"; fallos=$((fallos + 1)); fi
else
    echo "  (sin aunori-shell en marcha: se salta la parte del shell)"
fi
echo "Rendimiento: $([ $fallos -eq 0 ] && echo 'todo bien' || echo "$fallos falla(s)")."
[ $fallos -eq 0 ]
