#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Cuánto gasta el escritorio en escenas siempre iguales (11 §4). Se corre antes y después de un cambio y se compara.

  consumo.py [--escenas a,b] [--rondas N] [--reposo segundos] [--ciclos] [--si-quieto] [--salida archivo.json]

  reposo       nada: ms de procesador por segundo
  paneles      abrir y cerrar Centro de control, calendario, avisos y Todas las apps
  cambiar      pasar de un panel a otro sin cerrar
  aviso        llega, se ve 2 s y se quita          indicador   tres pulsaciones seguidas, y se va solo
  escritorios  ir y volver entre dos                ventanas    mover una de lado a lado
  abrir        abrir y cerrar una ventana

Da el procesador de Hyprland, de la interfaz (con lo que lanza) y de todo el equipo, y la energía de la gráfica (NVIDIA), por
acción y sin contar el reposo; con «--ciclos», también millones de ciclos (perf), que no cambian con la frecuencia. Usa
ventanas propias, sin sonidos, y al final deja cada pantalla donde estaba. Cierra lo que haya abierto de Aunori."""
import argparse
import ctypes
import json
import os
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path

ESCENAS = "reposo,paneles,cambiar,aviso,indicador,escritorios,ventanas,abrir"
ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--rondas", type=int, default=4)
ap.add_argument("--reposo", type=int, default=8)
ap.add_argument("--escenas", default=ESCENAS)
ap.add_argument("--ciclos", action="store_true")
ap.add_argument("--si-quieto", action="store_true", help="se detiene si la persona toca el puntero o el teclado")
ap.add_argument("--salida")
a = ap.parse_args()
pide = a.escenas.split(",")
if set(pide) - set(ESCENAS.split(",")):
    ap.error("escenas: " + ESCENAS)

RUN = Path(os.environ.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}")
FIRMA = os.environ.get("HYPRLAND_INSTANCE_SIGNATURE") or max((RUN / "hypr").iterdir(), key=lambda p: p.stat().st_mtime).name
TITULO, CLK = "aunori-consumo", os.sysconf("SC_CLK_TCK")


def hypr(orden):
    s = socket.socket(socket.AF_UNIX)
    s.settimeout(5)
    s.connect(str(RUN / "hypr" / FIRMA / ".socket.sock"))
    s.sendall(orden.encode())
    b = b""
    while (x := s.recv(65536)):
        b += x
    s.close()
    return b.decode(errors="replace")


def lua(codigo):
    return hypr("/eval " + codigo)


def lista(que):
    return json.loads(hypr("j/" + que))


def qs(*x):
    subprocess.run(["qs", "-c", "aunori", "ipc", "call", *x], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=10)


def servicio(que):
    return subprocess.run(["systemctl", "--user", "show", "-p", que, "--value", "aunori-shell"], capture_output=True, text=True).stdout.strip()


PH = int(subprocess.run(["pgrep", "-x", "Hyprland"], capture_output=True, text=True).stdout.split()[0])
PS = int(servicio("MainPID") or 0)
if not PS:
    sys.exit("la interfaz (aunori-shell) no está andando")
GRUPO = Path("/sys/fs/cgroup") / servicio("ControlGroup").lstrip("/") / "cpu.stat"
try:
    nv = ctypes.CDLL("libnvidia-ml.so.1")
    nv.nvmlInit_v2()
    GPU = ctypes.c_void_p()
    if nv.nvmlDeviceGetHandleByIndex_v2(0, ctypes.byref(GPU)) != 0:
        nv = None
except OSError:
    nv = None


def lee():
    """Lo acumulado hasta ahora: ms de procesador y joules de la gráfica. El de Hyprland, hilo por hilo: /proc/<n>/stat va de 10 en 10 ms."""
    hilos = [int(x.read_text().split()[0]) for x in Path(f"/proc/{PH}/task").glob("*/schedstat")]
    todo = [int(x) for x in Path("/proc/stat").read_text().split("\n", 1)[0].split()[1:9]]
    mj = ctypes.c_ulonglong()
    gpu = mj.value / 1000 if nv and nv.nvmlDeviceGetTotalEnergyConsumption(GPU, ctypes.byref(mj)) == 0 else 0.0
    return {"t": time.monotonic(), "hyprland": sum(hilos) / 1e6,
            "interfaz": int(GRUPO.read_text().split()[1]) / 1000,
            "equipo": (sum(todo) - todo[3] - todo[4]) * 1000 / CLK, "gpu_J": gpu}


def memoria():
    """MB propios de cada quien."""
    r = {}
    for n, p in (("hyprland", PH), ("interfaz", PS)):
        try:
            lineas, clave = Path(f"/proc/{p}/smaps_rollup").read_text().splitlines(), "Pss_Anon"
        except OSError:                          # Hyprland corre con un permiso que lo cierra
            lineas, clave = Path(f"/proc/{p}/status").read_text().splitlines(), "RssAnon"
        r[n] = round(int(next(x for x in lineas if x.startswith(clave)).split()[1]) / 1024)
    return r


class Ciclos:
    """Millones de ciclos de cada quien mientras dura; los de todo el equipo, solo si perf puede verlos."""
    def __enter__(self):
        self.p = [(n, subprocess.Popen(["perf", "stat", "-x,", "-e", "cycles", *q], stderr=subprocess.PIPE, text=True))
                  for n, q in (("hyprland", ["-p", str(PH)]), ("interfaz", ["-p", str(PS)]), ("equipo", ["-a"]))] if a.ciclos else []
        time.sleep(0.25 if self.p else 0)
        return self

    def __exit__(self, *_):
        self.v = {}
        for _, p in self.p:
            p.send_signal(signal.SIGINT)
        for n, p in self.p:
            x = [y.split(",")[0] for y in p.communicate()[1].splitlines() if ",cycles" in y]
            if x and x[0].isdigit():
                self.v[n] = int(x[0]) / 1e6


def teclas():
    return sum(int(x) for y in Path("/proc/interrupts").read_text().splitlines() if "i8042" in y
               for x in y.split()[1:1 + (os.cpu_count() or 1)] if x.isdigit())


mano = [hypr("/cursorpos"), teclas()]


def mide(acciones, pausa, rondas):
    """Cada acción y su pausa: siempre dura lo mismo."""
    n = 0
    with Ciclos() as c:
        x = lee()
        for _ in range(rondas):
            for f in acciones:
                if a.si_quieto and [hypr("/cursorpos"), teclas()] != mano:
                    raise SystemExit("La persona está usando el equipo: me detengo.")
                t = time.monotonic()
                f()
                n += 1
                time.sleep(max(0, pausa - (time.monotonic() - t)))
        y = lee()
    return {"n": n, "s": y["t"] - x["t"], "ciclos": c.v, **{k: y[k] - x[k] for k in ("hyprland", "interfaz", "equipo", "gpu_J")}}


mias = []


def ventana():
    antes = {c["address"] for c in lista("clients")}
    lua(f"hl.dispatch(hl.dsp.exec_cmd('kitty -o cursor_blink_interval=0 -o confirm_os_window_close=0 --title {TITULO} sleep 900'))")
    for _ in range(100):
        time.sleep(0.1)
        n = [c["address"] for c in lista("clients") if c["address"] not in antes and c["title"] == TITULO]
        if n:
            mias.append(n[0])
            return
    raise SystemExit("no abrió la ventana de prueba")


def cierra():
    if mias:
        lua(f"hl.dispatch(hl.dsp.window.close({{ window = 'address:{mias.pop()}' }}))")


def abre(p):
    return lambda: qs("shell", "abrir", p)


def cierra_panel():
    qs("shell", "cerrar", "")


def fin():
    signal.signal(signal.SIGTERM, signal.SIG_IGN)
    cierra_panel()
    qs("avisos", "borrarDe", TITULO)
    while mias:
        cierra()
    for m, ws in donde.items():
        lua(f"hl.dispatch(hl.dsp.focus({{ monitor = '{m}' }})); hl.dispatch(hl.dsp.focus({{ workspace = {ws}, on_current_monitor = true }}))")
    lua(f"hl.dispatch(hl.dsp.focus({{ monitor = '{foco}' }}))")
    lua(f"hl.config({{ cursor = {{ no_warps = {str(salta).lower()} }} }})")


def mueve(hacia):
    """La última que se abrió, que está a la derecha: así nunca pasa a otra pantalla"""
    return lambda: lua(f"hl.dispatch(hl.dsp.window.move({{ window = 'address:{mias[-1]}', direction = '{hacia}' }}))")


pantallas = lista("monitors")
donde = {m["name"]: m["activeWorkspace"]["id"] for m in pantallas}
foco = next(m["name"] for m in pantallas if m["focused"])
signal.signal(signal.SIGTERM, lambda *_: sys.exit(1))
# Que Hyprland no lleve el puntero a lo que toma el foco: parecería que la persona lo mueve
salta = json.loads(hypr("j/getoption cursor:no_warps")).get("bool", False)
res = {"pantallas": [[m["width"], m["height"], round(m["refreshRate"]), m["scale"]] for m in pantallas]}
PANELES = ("centro", "calendario", "avisos", "apps")
try:
    lua("hl.config({ cursor = { no_warps = true } })")
    qs("llegada", "cerrar")
    cierra_panel()
    time.sleep(1)
    lua("AUNORI.escritorios.ir_libre()")
    time.sleep(0.5)
    lua("AUNORI.escritorios.nuevo()")
    time.sleep(0.3)
    uno = lista("activeworkspace")["id"]
    ventana()
    lua("AUNORI.escritorios.nuevo()")
    time.sleep(0.3)
    dos = lista("activeworkspace")["id"]
    ventana()
    ventana()
    time.sleep(1.5)
    if hypr("/cursorpos") == mano[0]:
        mano[1] = teclas()
    qs("fondo", "quieto", "180")
    r = mide([lambda: None], a.reposo, 1)
    base = {k: r[k] / r["s"] for k in ("hyprland", "interfaz", "equipo", "gpu_J")}
    base_c = {k: v / r["s"] for k, v in r["ciclos"].items()}
    res["reposo"] = {**{k: round(v, 2) for k, v in base.items()}, **({"ciclos": {k: round(v) for k, v in base_c.items()}} if base_c else {})}
    for p in PANELES:                            # la primera vez se crean: no cuenta
        abre(p)()
        time.sleep(0.6)
    cierra_panel()
    time.sleep(0.5)
    HACER = {
        "paneles": ([f for p in PANELES for f in (abre(p), cierra_panel)], 0.5),
        "cambiar": ([abre("centro"), abre("calendario")], 0.5),
        "aviso": ([lambda: (subprocess.run(["notify-send", "-u", "low", "-a", TITULO, "Una prueba", "Dos renglones de texto para ver"]), time.sleep(2)),
                   lambda: qs("avisos", "borrarDe", TITULO)], 0.5),
        "indicador": ([lambda: [(qs("indicador", "teclado", str(v)), time.sleep(0.12)) for v in (40, 45, 50)], lambda: time.sleep(2)], 0.5),
        "escritorios": ([lambda: lua(f"AUNORI.escritorios.ir({uno})"), lambda: lua(f"AUNORI.escritorios.ir({dos})")], 0.5),
        "ventanas": ([mueve("left"), mueve("right")], 0.5),
        "abrir": ([ventana, cierra], 1.0),
    }
    for e in pide:
        if e == "reposo":
            continue
        lua(f"AUNORI.escritorios.ir({dos})")
        time.sleep(0.5)
        r = mide(*HACER[e], a.rondas if e != "paneles" else max(2, a.rondas // 2))
        res[e] = {k: round((r[k] - base[k] * r["s"]) / r["n"], 2) for k in base}
        if r["ciclos"]:
            res[e]["ciclos"] = {k: round((v - base_c.get(k, 0) * r["s"]) / r["n"]) for k, v in r["ciclos"].items()}
        if e == "cambiar":
            cierra_panel()
            time.sleep(0.5)
        print(f"  {e:<12} Hyprland {res[e]['hyprland']:7.1f} ms   interfaz {res[e]['interfaz']:7.1f} ms   equipo {res[e]['equipo']:7.1f} ms"
              + ("   millones de ciclos " + " · ".join(str(v) for v in res[e]["ciclos"].values()) if "ciclos" in res[e] else ""), flush=True)
    res["memoria"] = memoria()
finally:
    fin()
print(f"  {'reposo':<12} Hyprland {base['hyprland']:7.1f} ms/s interfaz {base['interfaz']:7.1f} ms/s equipo {base['equipo']:7.1f} ms/s")
print(f"  {'memoria':<12} Hyprland {res['memoria']['hyprland']:7d} MB   interfaz {res['memoria']['interfaz']:7d} MB")
if a.salida:
    Path(a.salida).write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
