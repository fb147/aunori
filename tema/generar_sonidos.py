#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Los diez sonidos de Aunori (03 §10): cortos y cálidos, WAV 48 kHz, 16 bits, estéreo, como tema
freedesktop en ~/.local/share/sounds/aunori/. Solo usa la biblioteca estándar. Nunca los reproduce.

  python3 tema/generar_sonidos.py [carpeta]
"""
from __future__ import annotations

import math
import os
import random
import struct
import sys
import wave
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
from textos import t  # noqa: E402

R = 48000


def env(n: int, ataque: float, caida: float) -> list[float]:
    a = max(1, int(ataque * R))
    return [min(1.0, i / a) * math.exp(-i / (caida * R)) for i in range(n)]


def tono(f: float, dur: float, caida: float, armonicos=((1, 1.0),), ataque=0.003, vol=0.5) -> list[float]:
    n = int(dur * R)
    e = env(n, ataque, caida)
    return [vol * e[i] * sum(a * math.sin(2 * math.pi * f * k * i / R) for k, a in armonicos) for i in range(n)]


def ruido(dur: float, caida: float, vol=0.3, grave=0.0) -> list[float]:
    n, e, y, s = int(dur * R), env(int(dur * R), 0.001, caida), 0.0, []
    rnd = random.Random(7)
    for i in range(n):
        y = grave * y + (1 - grave) * rnd.uniform(-1, 1)
        s.append(vol * e[i] * y)
    return s


def unir(*partes: tuple[float, list[float]]) -> list[float]:
    fin = max(int(t * R) + len(p) for t, p in partes)
    out = [0.0] * fin
    for t, p in partes:
        o = int(t * R)
        for i, v in enumerate(p):
            out[o + i] += v
    return out


def guardar(ruta: Path, s: list[float]) -> None:
    pico = max(1e-9, max(abs(x) for x in s))
    k = min(1.0, 0.85 / pico)
    with wave.open(str(ruta), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(R)
        w.writeframes(b"".join(struct.pack("<hh", v, v) for v in (int(x * k * 32767) for x in s)))


MARIMBA = ((1, 1.0), (4, 0.18), (10, 0.05))
CAMPANA = ((1, 1.0), (2.76, 0.35), (5.4, 0.12))

SONIDOS = {
    "audio-volume-change": lambda: tono(880, 0.09, 0.025, MARIMBA, vol=0.45),
    "message-new-instant": lambda: unir((0, tono(1318.5, 0.5, 0.16, CAMPANA, vol=0.35)), (0.09, tono(1760, 0.5, 0.18, CAMPANA, vol=0.28))),
    "dialog-error": lambda: unir((0, tono(110, 0.25, 0.06, ((1, 1), (2, 0.3)), vol=0.6)), (0, ruido(0.08, 0.02, 0.2, 0.9))),
    "camera-shutter": lambda: unir((0, ruido(0.05, 0.012, 0.35, 0.5)), (0.06, ruido(0.06, 0.015, 0.3, 0.6))),
    "power-plug": lambda: unir((0, tono(440, 0.22, 0.08, MARIMBA)), (0.11, tono(587.33, 0.3, 0.11, MARIMBA))),
    "power-unplug": lambda: unir((0, tono(587.33, 0.22, 0.08, MARIMBA)), (0.11, tono(440, 0.3, 0.11, MARIMBA))),
    "device-added": lambda: unir((0, tono(660, 0.07, 0.02, MARIMBA, vol=0.4)), (0.05, tono(990, 0.09, 0.025, MARIMBA, vol=0.4))),
    "device-removed": lambda: unir((0, tono(990, 0.07, 0.02, MARIMBA, vol=0.4)), (0.05, tono(660, 0.09, 0.025, MARIMBA, vol=0.4))),
    "battery-low": lambda: tono(330, 0.5, 0.2, ((1, 1), (2, 0.25), (3, 0.08)), ataque=0.02, vol=0.5),
    "suspend-error": lambda: unir((0, tono(330, 0.3, 0.1, ((1, 1), (2, 0.25)), ataque=0.01)), (0.25, tono(262, 0.4, 0.14, ((1, 1), (2, 0.25)), ataque=0.01))),
    # Acorde cálido de llegada (C4 + G4 + D5 + E5, < 1 s)
    "desktop-login": lambda: unir(
        (0.00, tono(261.63, 0.85, 0.30, ((1, 1.0), (2, 0.25), (3, 0.08)), ataque=0.025, vol=0.32)),
        (0.05, tono(392.00, 0.80, 0.28, MARIMBA, ataque=0.015, vol=0.28)),
        (0.11, tono(587.33, 0.74, 0.24, CAMPANA, ataque=0.012, vol=0.22)),
        (0.17, tono(659.25, 0.70, 0.22, CAMPANA, ataque=0.012, vol=0.20)),
    ),
    # Chispa cristalina al completar una tarea
    "task-complete": lambda: unir(
        (0.00, tono(880.0, 0.14, 0.045, CAMPANA, vol=0.34)),
        (0.06, tono(1318.5, 0.22, 0.08, CAMPANA, vol=0.32)),
    ),
    # Barrido suave al limpiar escritorios y dejar todo en Inicio
    "workspace-clean": lambda: unir(
        (0.00, tono(659.25, 0.16, 0.06, MARIMBA, vol=0.34)),
        (0.07, tono(493.88, 0.18, 0.07, MARIMBA, vol=0.32)),
        (0.14, tono(392.00, 0.24, 0.09, MARIMBA, vol=0.30)),
    ),
    # Toque sutil de marimba (Bloq Mayús, silenciar micrófono)
    "toggle-click": lambda: tono(740.0, 0.055, 0.016, MARIMBA, vol=0.35),
}


def main() -> int:
    if len(sys.argv) > 1 and sys.argv[1].startswith("-"):   # «--help» no es una carpeta
        print("Uso: generar_sonidos.py [CARPETA]  (de fábrica, ~/.local/share/sounds/aunori)")
        return 0 if sys.argv[1] in ("-h", "--help", "--ayuda") else 2
    base = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share")) / "sounds/aunori"
    (base / "stereo").mkdir(parents=True, exist_ok=True)
    (base / "index.theme").write_text("[Sound Theme]\nName=Aunori\nComment=Sonidos de Aunori\nDirectories=stereo\n\n[stereo]\nOutputProfile=stereo\n")
    for nombre, hacer in SONIDOS.items():
        guardar(base / "stereo" / f"{nombre}.wav", hacer())
    print(t("Sonidos: {n} en {destino}.", n=len(SONIDOS), destino=base))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
