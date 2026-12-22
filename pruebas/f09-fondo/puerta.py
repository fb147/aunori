#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""La puerta del bloqueo (08 §5.6), motor/bin/aunori-bloquear, con Hyprland, systemd y hyprlock de mentira: nunca
bloquea nada. Lo que se comprueba es que siempre termine bloqueado por un camino u otro, y que diga la verdad."""
import shutil
import subprocess
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
PUERTA = REPO / "motor/bin/aunori-bloquear"
malos = 0

# Cada programa falso apunta cómo lo llamaron en «log»; «tapada» existe cuando Hyprland ya tapa la sesión.
FALSOS = {
    "hyprctl": '''case "$*" in *locked*) if [ -e "$D/tapada" ]; then printf '\\n{\\n    "locked": true\\n}\\n'; else printf '\\n{\\n    "locked": false\\n}\\n'; fi ;; *) echo "hyprctl $*" >> "$D/log" ;; esac''',
    "systemctl": '''shift; [ "$1" = --quiet ] && shift
case "$1" in
  is-active) [ -e "$D/activo" ] ;;
  start) echo "start" >> "$D/log"; [ -e "$D/no-arranca" ] && exit 1; : > "$D/activo"; [ -e "$D/no-tapa" ] || (sleep 0.2; : > "$D/tapada") & ;;
  stop) echo "stop" >> "$D/log"; rm -f "$D/activo" ;;
esac''',
    "hyprlock": '''echo "hyprlock $*" >> "$D/log"; [ -e "$D/sin-hyprlock" ] && exit 1; : > "$D/tapada"; sleep 0.4; rm -f "$D/tapada"''',
}


def caso(nombre, marcas=(), args=(), espera=0.0):
    d = Path(tempfile.mkdtemp(prefix="aunori-puerta-"))
    (d / "bin").mkdir()
    (d / "cache/aunori").mkdir(parents=True)
    (d / "cache/aunori/hyprlock.conf").write_text("")
    for n, cuerpo in FALSOS.items():
        (d / "bin" / n).write_text("#!/bin/sh\n" + cuerpo + "\n")
        (d / "bin" / n).chmod(0o755)
    for m in marcas:
        (d / m).touch()
    (d / "log").touch()
    t = time.monotonic()
    r = subprocess.run([str(PUERTA), *args], env={"PATH": f"{d}/bin:/usr/bin", "D": str(d), "XDG_CACHE_HOME": str(d / "cache"), "HOME": str(d), "XDG_RUNTIME_DIR": str(d)},
                       capture_output=True, text=True, timeout=20)
    seg = time.monotonic() - t
    if espera:
        time.sleep(espera)
    log = (d / "log").read_text().splitlines()
    shutil.rmtree(d, ignore_errors=True)
    return nombre, r, seg, log


CASOS = [
    ("ya bloqueada", ("tapada",), (), 0),
    ("lo normal", (), (), 0),
    ("el servicio no arranca", ("no-arranca",), (), 0.6),
    ("arranca pero no tapa", ("no-tapa",), (), 0.6),
    ("nada funciona", ("no-arranca", "sin-hyprlock"), (), 0),
    ("respaldo", (), ("respaldo",), 0),
]
with ThreadPoolExecutor(len(CASOS)) as p:
    res = {n: (r, seg, log) for n, r, seg, log in p.map(lambda c: caso(*c), CASOS)}


def es(que, bien, dato=""):
    global malos
    if not bien:
        malos += 1
        print(f"  mal: {que} {dato}")


def avisos(log):
    return [x.split('\\"')[-2] if '\\"' in x else x.split('"')[-2] for x in log if "bloqueo" in x]


r, seg, log = res["ya bloqueada"]
es("ya bloqueada: termina bien y no toca nada", r.returncode == 0 and not log, log)
r, seg, log = res["lo normal"]
es("lo normal: abre el servicio una vez y espera a que tape", r.returncode == 0 and log.count("start") == 1 and 0.15 < seg < 2, (seg, log))
es("lo normal: pone el velo antes y no llama a hyprlock", avisos(log) == ["poniendo"] and not any(x.startswith("hyprlock") for x in log), log)
r, seg, log = res["el servicio no arranca"]
es("si no arranca, hyprlock con su archivo", r.returncode == 0 and any("hyprlock -c" in x and x.endswith("hyprlock.conf") for x in log) and seg < 2, (seg, log))
es("al abrir con hyprlock, se retira el velo", avisos(log)[-1:] == ["abierto"], log)
r, seg, log = res["arranca pero no tapa"]
es("si en 3 s no tapa, lo detiene y entra hyprlock", r.returncode == 0 and "stop" in log and any(x.startswith("hyprlock") for x in log) and 2.5 < seg < 7, (seg, log))
r, seg, log = res["nada funciona"]
es("si nada funciona, no dice que bloqueó", r.returncode != 0, r.returncode)
r, seg, log = res["respaldo"]
es("«respaldo» abre hyprlock y avisa al terminar", r.returncode == 0 and log[0].startswith("hyprlock") and avisos(log) == ["abierto"], log)
print(f"Puerta del bloqueo: {8 - malos} de 8.")
raise SystemExit(1 if malos else 0)
