#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""La vigilancia de la cámara (05 §2.3), con aparatos fingidos en una carpeta temporal: nunca abre la de verdad."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "motor"))
from aunori import camara  # noqa: E402

mal = []


def ver(que, ok, detalle=""):
    print(f"{'ok  ' if ok else 'MAL '}{que}{'' if ok else ' · ' + str(detalle)}")
    if not ok:
        mal.append(que)


def espera(cond, seg=4.0):
    fin = time.monotonic() + seg
    while time.monotonic() < fin:
        if cond():
            return True
        time.sleep(0.05)
    return False


with tempfile.TemporaryDirectory() as t:
    dev, salida = Path(t) / "dev", Path(t) / "camara.json"
    dev.mkdir()
    (dev / "video0").touch()
    (dev / "videoconsola").touch()
    camara.ASIENTA = 0.3
    v, parar = camara.Vigia(str(dev), salida), threading.Event()
    hilo = threading.Thread(target=v.vigilar, args=(parar,), daemon=True)
    hilo.start()
    usan = lambda: [u["orden"] for u in json.loads(salida.read_text())["usan"]] if salida.exists() else None  # noqa: E731
    ver("sin nadie, vacío", espera(lambda: usan() == []), usan())

    app = Path(t) / "miapp.py"
    app.write_text("import sys, time\nf = open(sys.argv[1]); time.sleep(float(sys.argv[2]))\n")
    p = subprocess.Popen([sys.executable, str(app), str(dev / "video0"), "0.1"])
    p.wait()
    time.sleep(0.8)
    ver("abrir y soltar enseguida no es usarla", usan() == [], usan())
    p = subprocess.Popen([sys.executable, str(app), str(dev / "video0"), "30"])
    ver("dice qué programa la tiene, no el intérprete", espera(lambda: usan() == ["miapp.py"]), usan())
    q = subprocess.Popen([sys.executable, str(app), str(dev / "video0"), "30"])
    time.sleep(0.8)
    ver("dos veces el mismo programa es uno", usan() == ["miapp.py"], usan())
    p.kill(); q.kill(); p.wait(); q.wait()
    ver("al terminar (aunque se caiga), vacío", espera(lambda: usan() == []), usan())

    puente = Path(t) / "wireplumber"
    shutil.copy(shutil.which("sleep"), puente)
    f = open(dev / "video0")
    os.set_inheritable(f.fileno(), True)
    p = subprocess.Popen([str(puente), "30"], close_fds=False)
    f.close()
    time.sleep(0.9)
    ver("PipeWire y compañía no cuentan", usan() == [], usan())
    p.kill(); p.wait()

    (dev / "video1").touch()
    time.sleep(0.6)
    p = subprocess.Popen([sys.executable, str(app), str(dev / "video1"), "30"])
    ver("una cámara recién conectada también se vigila", espera(lambda: usan() == ["miapp.py"]), usan())
    (dev / "video1").unlink()
    ver("si se desconecta, deja de contar", espera(lambda: usan() == []), usan())
    p.kill(); p.wait()
    parar.set()
    hilo.join(timeout=2)

    # Sin hilo, para que nadie lea entre medias: el núcleo junta los avisos iguales y seguidos
    v = camara.Vigia(str(dev), salida)
    def pasa(abre=(), cierra=()):
        for x in cierra:
            x.close()
        nuevos = [open(dev / "video0") for _ in range(abre)] if isinstance(abre, int) else []
        v.leer()
        return nuevos, [u["nombre"] for u in v.mirar()]
    f1, _ = pasa(abre=2)
    ver("dos cierres a la vez no dejan un fantasma", pasa(cierra=f1)[1] == [], v.ocultas)
    f2, _ = pasa(abre=1)
    for _ in range(3):
        f2, dice = pasa(abre=1, cierra=f2)
    ver("abrir y cerrar muchas veces, tampoco", pasa(cierra=f2)[1] == [], v.ocultas)
    real, camara.quienes = camara.quienes, lambda a: ([], {})
    f3, dice = pasa(abre=1)
    ver("si la abre un programa que no se deja mirar, se dice", dice == ["Otro programa"], dice)
    ver("y sigue dicho mientras no la suelte", pasa()[1] == ["Otro programa"], v.ocultas)
    ver("cuando la suelta, se quita", pasa(cierra=f3)[1] == [], v.ocultas)
    camara.quienes = real
print(f"Cámara: {'bien' if not mal else str(len(mal)) + ' mal'}")
sys.exit(bool(mal))
