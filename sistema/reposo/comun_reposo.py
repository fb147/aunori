# SPDX-License-Identifier: GPL-3.0-or-later
"""Lecturas del equipo que comparten aunori-guardian y aunori-diario (08 §5.6).

Solo leen /sys, /proc y logind; nada aquí cambia el equipo. Se instala junto a ellos en
/usr/lib/aunori/. Ningún nombre de pantalla, sensor o dispositivo está escrito fijo.
"""

from __future__ import annotations

import datetime as dt
import fcntl
import json
import os
import re
import subprocess
import time
from pathlib import Path

LOG_DIR = Path("/var/log/aunori")
DIARIO = LOG_DIR / "reposo.jsonl"
RUN = Path("/run/aunori")
MOTIVO = RUN / "motivo-reposo"
SIN_HIBERNAR = Path("/run/systemd/sleep.conf.d/95-aunori-nucleo.conf")   # la escribe aunori-nucleo
RE_INTERNA = re.compile(r"^(eDP|LVDS|DSI)(-|$)")
SENSORES_CPU = ("k10temp", "coretemp", "zenpower", "cpu_thermal")


def ahora() -> str:
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def leer(ruta: Path) -> str:
    try:
        return ruta.read_text(encoding="utf-8").strip()
    except OSError:
        return ""


def _rotar_log(ruta: Path, limite: int = 5 * 1024 * 1024, viejos: int = 3) -> None:
    try:
        if ruta.stat().st_size < limite:
            return
    except OSError:
        return
    for n in range(viejos, 0, -1):
        viejo = ruta.with_name(f"{ruta.name}.{n}")
        anterior = ruta.with_name(f"{ruta.name}.{n - 1}") if n > 1 else ruta
        if anterior.exists():
            os.replace(anterior, viejo)


def anotar(ruta: Path, datos: dict) -> None:
    """Agrega una línea JSON (0644). Un fallo al anotar nunca detiene al llamador."""
    linea = {"hora": ahora(), **datos}
    try:
        ruta.parent.mkdir(mode=0o755, parents=True, exist_ok=True)
        with open(ruta.with_name(ruta.name + ".lock"), "w", encoding="utf-8") as candado:
            fcntl.flock(candado, fcntl.LOCK_EX)
            _rotar_log(ruta)
            nuevo = not ruta.exists()
            with ruta.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(linea, ensure_ascii=False) + "\n")
            if nuevo:
                os.chmod(ruta, 0o644)
    except OSError:
        pass


def tapa_cerrada() -> bool | None:
    """True cerrada, False abierta, None si el equipo no tiene tapa."""
    estados = [leer(p) for p in Path("/proc/acpi/button/lid").glob("*/state")]
    if not estados:
        return None
    return any("closed" in e for e in estados)


def pantallas_externas() -> int:
    n = 0
    for st in Path("/sys/class/drm").glob("card*-*/status"):
        conector = st.parent.name.split("-", 1)[1]
        if conector.startswith("Writeback") or RE_INTERNA.match(conector):
            continue
        if leer(st) == "connected":
            n += 1
    return n


def temperatura_cpu() -> float | None:
    mejor = None
    for hw in Path("/sys/class/hwmon").glob("hwmon*"):
        if leer(hw / "name") not in SENSORES_CPU:
            continue
        for t in hw.glob("temp*_input"):
            v = leer(t)
            if v.lstrip("-").isdigit():
                c = int(v) / 1000
                mejor = c if mejor is None else max(mejor, c)
    return mejor


def temperatura_gpu() -> float | None:
    if not Path("/usr/bin/nvidia-smi").exists():
        return None
    try:
        r = subprocess.run(["/usr/bin/nvidia-smi", "--query-gpu=temperature.gpu", "--format=csv,noheader,nounits"],
                           capture_output=True, text=True, timeout=5)
        vals = [float(x) for x in r.stdout.split() if x.replace(".", "", 1).isdigit()]
        return max(vals) if vals else None
    except (OSError, subprocess.SubprocessError, ValueError):
        return None


def temperatura() -> float | None:
    """La más alta de CPU y GPU. Nunca desde el gancho de dormir: ahí la GPU ya está guardada y
    preguntarle deja al equipo esperando (5 s al dormir y 2 a 3 s al volver)."""
    vals = [t for t in (temperatura_cpu(), temperatura_gpu()) if t is not None]
    return max(vals) if vals else None


def bateria() -> dict:
    """Porcentaje de la batería del equipo (no la de un ratón) y si hay cargador."""
    pct = None
    cargador = False
    for ps in Path("/sys/class/power_supply").glob("*"):
        tipo = leer(ps / "type")
        if tipo in ("Mains", "USB", "Wireless") and leer(ps / "online") == "1":     # por USB-C no dice «Mains»
            cargador = True
        elif tipo == "Battery" and leer(ps / "scope") != "Device":
            cap = leer(ps / "capacity")
            if cap.isdigit():
                pct = int(cap)
    return {"bateria": pct, "cargador": cargador}


def no_dormir_activo() -> bool:
    """«No dormir» (08 §5.6): un bloqueo de logind a nombre de aunori sobre idle o la tapa."""
    try:
        r = subprocess.run(["busctl", "--json=short", "call", "org.freedesktop.login1", "/org/freedesktop/login1",
                            "org.freedesktop.login1.Manager", "ListInhibitors"],
                           capture_output=True, text=True, timeout=5)
        filas = json.loads(r.stdout)["data"][0]
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, IndexError):
        return False
    for what, who, *_ in filas:
        if who == "aunori" and ("idle" in what or "handle-lid-switch" in what):
            return True
    return False


def puede_hibernar() -> bool:
    """El núcleo acepta hibernar y se va a poder volver. Con el núcleo de Easy Anti-Cheat
    (lockdown=integrity) /sys/power/state no ofrece «disk»; y si se actualizó el núcleo y falta
    reiniciar, el nuevo no puede abrir una sesión guardada por el viejo."""
    return "disk" in leer(Path("/sys/power/state")).split() and not SIN_HIBERNAR.exists()


def dormido_total() -> float:
    """Segundos que el equipo pasó dormido desde que arrancó (BOOTTIME menos MONOTONIC)."""
    return time.clock_gettime(time.CLOCK_BOOTTIME) - time.clock_gettime(time.CLOCK_MONOTONIC)
