# SPDX-License-Identifier: GPL-3.0-or-later
"""Parakeet, uno de los reconocedores de voz (13 §10.1): el modelo de NVIDIA (CC-BY-4.0) con sherpa-onnx.

Vive en su propia carpeta, con su propio entorno de Python: no usa PyTorch ni la gráfica, no pide sudo y una
actualización del sistema no lo toca, salvo que cambie la versión de Python; entonces el entorno se rehace solo.
"""
from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path
from typing import Callable

from . import idioma
from .base import xdg_dir

PAQUETES = ("sherpa-onnx==2.0.4", "numpy")
# una revisión fija y la suma de cada archivo: lo que se baja es siempre lo mismo
_MODELO = "https://huggingface.co/csukuangfj/sherpa-onnx-nemo-parakeet-tdt-0.6b-v3-int8/resolve/47ae16ffe8296c615b38407145d645adf5f9e8c0"
ARCHIVOS = {
    "tokens.txt": (93939, "d58544679ea4bc6ac563d1f545eb7d474bd6cfa467f0a6e2c1dc1c7d37e3c35d"),
    "joiner.int8.onnx": (6355277, "cbd02f3696e9944970111fb439d9c3fd365a80374565f13f2b9c7007d253fc98"),
    "decoder.int8.onnx": (11845274, "0222a86147299d4dee90edf95b6d13827edb42ad8b7c9cf0b2582f030937c0b5"),
    "encoder.int8.onnx": (653312901, "269c3819b33395c9a85b68afa6378d76cb52ccb2f38cb9e657285c23e0a1ebe8"),
}
MB = sum(n for n, _ in ARCHIVOS.values()) // 10**6
HILOS = max(1, min(4, (os.cpu_count() or 2) // 2))      # más hilos casi no lo aceleran, y estorban a un juego


def carpeta() -> Path:
    return xdg_dir("XDG_DATA_HOME", ".local/share") / "aunori" / "asistente" / "parakeet"


def python() -> Path:
    return carpeta() / "entorno" / "bin" / "python"


def modelo() -> Path:
    return carpeta() / "modelo"


def hay() -> bool:
    """¿Está bajado completo? El entorno no cuenta: si falta, se rehace al arrancar."""
    try:
        return all((modelo() / f).stat().st_size == n for f, (n, _) in ARCHIVOS.items())
    except OSError:
        return False


def _correr(cmd: list[str]) -> None:
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
    if r.returncode != 0:
        motivo = ((r.stderr or r.stdout or "").strip().splitlines() or [cmd[0]])[-1]
        raise RuntimeError(idioma.t("No se pudo bajar: {motivo}", motivo=motivo[:200]))


def entorno_sano() -> bool:
    """Las bibliotecas van en una carpeta con la versión de Python: si el sistema la cambió, ahí no hay nada."""
    v = subprocess.run(["/usr/bin/python3", "-c", "import sys; print('%d.%d' % sys.version_info[:2])"],
                       capture_output=True, text=True, timeout=20).stdout.strip()
    return python().exists() and (carpeta() / "entorno" / "lib" / f"python{v}" / "site-packages" / "sherpa_onnx").is_dir()


def preparar_entorno() -> None:
    if entorno_sano():
        return
    e = carpeta() / "entorno"
    shutil.rmtree(e, ignore_errors=True)         # solo la carpeta que hace este módulo
    e.parent.mkdir(parents=True, exist_ok=True)
    try:
        _correr(["/usr/bin/python3", "-m", "venv", str(e)])
        _correr([str(python()), "-m", "pip", "install", "--quiet", "--disable-pip-version-check", *PAQUETES])
    except (RuntimeError, OSError, subprocess.TimeoutExpired):
        shutil.rmtree(e, ignore_errors=True)
        raise


def bajar(al_avanzar: Callable[[int], None] | None = None) -> None:
    """El modelo (unos 670 MB, una sola vez) y su entorno. «al_avanzar» recibe el tanto por ciento."""
    preparar_entorno()
    modelo().mkdir(parents=True, exist_ok=True)
    total, van, dicho = sum(n for n, _ in ARCHIVOS.values()), 0, -1
    for archivo, (peso, suma) in ARCHIVOS.items():
        fin = modelo() / archivo
        if fin.is_file() and fin.stat().st_size == peso:
            van += peso
            continue
        parcial, h = fin.with_name(archivo + ".parcial"), hashlib.sha256()
        try:
            with urllib.request.urlopen(f"{_MODELO}/{archivo}", timeout=60) as r, parcial.open("wb") as f:  # noqa: S310 — dirección fija
                while trozo := r.read(1 << 20):
                    f.write(trozo)
                    h.update(trozo)
                    van += len(trozo)
                    if al_avanzar and van * 100 // total != dicho:
                        dicho = van * 100 // total
                        al_avanzar(min(100, dicho))
            if h.hexdigest() != suma:
                raise RuntimeError(idioma.t("No se pudo bajar: {motivo}", motivo=archivo))
            parcial.replace(fin)
        except OSError as ex:
            raise RuntimeError(idioma.t("No se pudo bajar: {motivo}", motivo=str(ex)[:200])) from ex
        finally:
            parcial.unlink(missing_ok=True)


def orden() -> list[str]:
    """Con qué se arranca el proceso que transcribe."""
    if not entorno_sano():
        print("asistente: el entorno de Parakeet no sirve con este Python; se rehace", file=sys.stderr, flush=True)
        preparar_entorno()
    return [str(python()), "-I", "-B", str(Path(__file__).with_name("parakeet_trabajador.py")), str(modelo()), str(HILOS)]
