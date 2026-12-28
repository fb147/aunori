#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Pruebas de F18 (asistente, 13). Sin IA, sin micrófono y sin Whisper: cerebro simulado,
# audio sintético y un oído falso. AUNORI_PRUEBA_OIDO=1 agrega la ida y vuelta real piper → Whisper.
set -uo pipefail
cd "$(dirname "$0")/../.."
# No dependen entre sí (cada una en su carpeta temporal): corren a la vez y se muestran en orden. Varias miden tiempos:
# en un equipo de pocos hilos, todas juntas se estorbaban y fallaba una distinta cada vez. Van tantas como la mitad de sus hilos.
juntas=$(( $(nproc) / 2 )); [ "$juntas" -ge 1 ] || juntas=1
pruebas=(prueba.py prueba_voz.py prueba_conversar.py prueba_chalan.py prueba_opcionales.py prueba_manos.py prueba_encima.py prueba_atencion.py prueba_nombre.py prueba_cosas.py prueba_archivos.py prueba_equipo.py prueba_programas.py prueba_escrito.py prueba_guia.py prueba_oido.py prueba_apagar.py teclado.sh galeria.sh)
sal=$(mktemp -d)
for x in "${pruebas[@]}"; do
  while [ "$(jobs -rp | wc -l)" -ge "$juntas" ]; do sleep 0.1; done
  { case "$x" in *.py) python3 -I "pruebas/f18-asistente/$x" ;; *) bash "pruebas/f18-asistente/$x" ;; esac >"$sal/$x" 2>&1; echo $? >"$sal/$x.sale"; } &
done
wait
bien=0; total=${#pruebas[@]}
for x in "${pruebas[@]}"; do
  [ "$(cat "$sal/$x.sale")" = 0 ] && bien=$((bien + 1))
  cat "$sal/$x"
done
rm -rf "$sal"
echo
echo "F18: $bien de $total en verde."
[ "$bien" -eq "$total" ]
