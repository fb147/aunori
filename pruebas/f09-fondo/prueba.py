# SPDX-License-Identifier: GPL-3.0-or-later
"""F9: sonidos, clima (temporada), bloqueo de tres estilos, Plymouth y la validación de
entrada-fondo, sin tocar la sesión ni el sistema (carpetas temporales; nada se reproduce)."""
import datetime as dt
import importlib.machinery
import importlib.util
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "motor"))
sys.path.insert(0, str(REPO / "tema"))
T = Path(tempfile.mkdtemp(prefix="aunori-f9-"))
bien = total = 0


def es(nombre, cond):
    global bien, total
    total += 1
    bien += bool(cond)
    if not cond:
        print("  falla:", nombre)


# Sonidos: diez WAV de 48 kHz, 16 bits, estéreo y cortos
subprocess.run([sys.executable, "-I", str(REPO / "tema/generar_sonidos.py"), str(T / "son")], capture_output=True)
wavs = sorted((T / "son/stereo").glob("*.wav"))
es("diez sonidos", len(wavs) == 10)
for w in wavs:
    with wave.open(str(w)) as f:
        es(f"{w.stem} 48 kHz estéreo 16 bits, < 1 s", f.getframerate() == 48000 and f.getnchannels() == 2
           and f.getsampwidth() == 2 and f.getnframes() / 48000 < 1.0)

# Temporada por mes y hemisferio
from aunori import clima  # noqa: E402
es("diciembre en el norte: invierno", clima.temporada(dt.datetime(2026, 12, 6), 40.0) == "invierno")
es("julio en Guadalajara: lluvias", clima.temporada(dt.datetime(2026, 7, 6), 20.7) == "lluvias")
es("octubre en el sur: primavera", clima.temporada(dt.datetime(2026, 10, 6), -34.6) == "primavera")
es("sin ubicación: algo válido", clima.temporada(dt.datetime(2026, 4, 1), None) in ("primavera", "verano", "otono", "invierno", "lluvias"))
es("códigos WMO", [clima._clima_de(c) for c in (0, 3, 61, 95)] == ["despejado", "nublado", "lluvia", "tormenta"])

# Bloqueo: los tres estilos, con campo, fondo y Bloq Mayús
import generar_apps as ga  # noqa: E402
import generar_paletas as gp  # noqa: E402
p = gp.paleta_dia("tierra", 0, gp.fuente())
for e in ("clasico", "espacial", "minimo"):
    t = ga.hyprlock(p, e)
    es(f"bloqueo {e}", "input-field" in t and "capslock_color" in t and "fondo-actual.png" in t and "Contraseña incorrecta" in t)

# Plymouth: imágenes del emblema
subprocess.run([sys.executable, "-I", str(REPO / "sistema/plymouth/aunori/generar.py"), str(T / "ply")], capture_output=True)
es("Plymouth: emblema y barra", all((T / "ply" / n).exists() for n in ("emblema.png", "barra.png", "campo.png", "punto.png")))

# aunori-raiz entrada-fondo rechaza lo que no es válido (sin ser root: falla antes de escribir)
cargador = importlib.machinery.SourceFileLoader("aunori_raiz", str(REPO / "sistema/aunori-raiz"))
espec = importlib.util.spec_from_loader("aunori_raiz", cargador)
rr = importlib.util.module_from_spec(espec)
cargador.exec_module(rr)
try:
    rr.entrada_fondo(["#zzzzzz"])
    es("colores malos rechazados", False)
except rr.Rechazo:
    es("colores malos rechazados", True)
from aunori.base import validar_accion_raiz  # noqa: E402
es("motor y raiz coinciden", validar_accion_raiz("entrada-fondo", [",".join(["#18130f"] * 8)])[0]
   and not validar_accion_raiz("entrada-fondo", ["../etc"])[0])

print(f"F9: {bien} de {total} bien.")
raise SystemExit(0 if bien == total else 1)
