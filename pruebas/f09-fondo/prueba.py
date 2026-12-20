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


# Sonidos: WAV de 48 kHz, 16 bits, estéreo y cortos
subprocess.run([sys.executable, "-I", str(REPO / "tema/generar_sonidos.py"), str(T / "son")], capture_output=True)
wavs = sorted((T / "son/stereo").glob("*.wav"))
es("sonidos completos", len(wavs) == 14)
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
# con los colores de la sesión (lo que usa aunori-raiz arranque-colores): las 5 líneas del guion
r = subprocess.run([sys.executable, "-I", str(REPO / "sistema/plymouth/aunori/generar.py"), str(T / "ply2"), "--colores",
                    ",".join(["#091824", "#0e415f", "#42cde5", "#8df0da", "#fb9685", "#edf6fb", "#9ab9c9", "#0c1f2d", "#f26b7a", "#e9f6fc", "#d6f8f8"])],
                   capture_output=True, text=True)
lineas = (T / "ply2" / "variables.txt").read_text().splitlines() if r.returncode == 0 else []
es("Plymouth: colores de la sesión", [l.split(" = ")[0] for l in lineas] == ["FONDO_R", "CIELO_R", "TEXTO_R", "SEC_R", "ERROR_R"]
   and lineas[0].startswith("FONDO_R = 0.035;") and (T / "ply2" / "halo.png").exists())
r = subprocess.run([sys.executable, "-I", str(REPO / "sistema/plymouth/aunori/generar.py"), str(T / "ply3"), "--colores", "#zz"], capture_output=True)
es("Plymouth: colores malos rechazados", r.returncode == 2 and not (T / "ply3" / "emblema.png").exists())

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
try:
    rr.arranque_colores([",".join(["#18130f"] * 8)])
    es("arranque: 8 colores rechazados (pide 11)", False)
except rr.Rechazo:
    es("arranque: 8 colores rechazados (pide 11)", True)
partes = [",".join(["#18130f"] * 6), ",".join(["#18130f"] * 5)]
es("arranque: motor y raiz coinciden", validar_accion_raiz("arranque-colores", partes)[0]
   and not validar_accion_raiz("arranque-colores", [",".join(["#18130f"] * 11)])[0]
   and all(r.fullmatch(a) for r, a in zip(rr.RE_COLORES_ARRANQUE, partes)))
es("arranque: cada parte cabe en un argumento", all(len(a) <= rr.MAX_LARGO_ARG for a in partes) and len(partes) <= rr.MAX_ARGS)

print(f"F9: {bien} de {total} bien.")
raise SystemExit(0 if bien == total else 1)
