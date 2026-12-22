# SPDX-License-Identifier: GPL-3.0-or-later
"""Las voces naturales (13 §10.4) y los rasgos del nombre aprendido (§10.5): dónde viven, cómo se bajan
y el proceso aparte que los corre.

El motor (Supertonic y onnxruntime) va en su propio entorno de Python, sin tocar el del sistema:
~/.local/share/aunori/asistente/natural/{entorno,voz,nombre}. Aunori no incluye nada de eso: se baja de
sus autores al elegir una voz o al enseñarle el nombre.
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import threading
import time
import urllib.request
from pathlib import Path
from typing import Any

from . import idioma
from .base import xdg_dir

PAQUETE = "supertonic==1.3.1"
FRECUENCIA = 44100
# voz → (timbre del motor, tono: menos de 1 es más grave)
VOCES: dict[str, tuple[str, float]] = {f"natural-{t}": (t, 1.0) for t in
                                       ("F1", "F2", "F3", "F4", "F5", "M1", "M2", "M3", "M4", "M5")}
_RASGOS = "https://github.com/dscripka/openWakeWord/releases/download/v0.5.1"
RASGOS = {"melspectrogram.onnx": "ba2b0e0f8b7b875369a2c89cb13360ff53bac436f2895cced9f479fa65eb176f",
          "embedding_model.onnx": "70d164290c1d095d1d4ee149bc5e00543250a7316b59f31d056cff7bd3075c1f"}


def carpeta() -> Path:
    return xdg_dir("XDG_DATA_HOME", ".local/share") / "aunori" / "asistente" / "natural"


def python() -> Path:
    return carpeta() / "entorno" / "bin" / "python"


def hay_voz() -> bool:
    return python().exists() and (carpeta() / "voz" / "onnx" / "vector_estimator.onnx").is_file() \
        and (carpeta() / "voz" / "voice_styles").is_dir()


def hay_nombre() -> bool:
    return python().exists() and all((carpeta() / "nombre" / f).is_file() for f in RASGOS)


# ── Bajar ────────────────────────────────────────────────────────────────────────────────

def _correr(cmd: list[str], env: dict[str, str] | None = None) -> None:
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=1800, env={**os.environ, **(env or {})})
    if r.returncode != 0:
        motivo = ((r.stderr or r.stdout or "").strip().splitlines() or [cmd[0]])[-1]
        raise RuntimeError(idioma.t("No se pudo bajar: {motivo}", motivo=motivo[:200]))


def _entorno() -> None:
    """El entorno de Python; si el del sistema cambió de versión y ya no arranca, se rehace."""
    e = carpeta() / "entorno"
    if python().exists() and subprocess.run([str(python()), "-I", "-c", "import supertonic, onnxruntime"],
                                            capture_output=True, timeout=60).returncode == 0:
        return
    nuevo = e.with_name("entorno.parcial")
    for x in (nuevo, e):                     # solo la carpeta que hace este módulo
        shutil.rmtree(x, ignore_errors=True)
    e.parent.mkdir(parents=True, exist_ok=True)
    _correr(["/usr/bin/python3", "-m", "venv", str(e)])
    try:
        _correr([str(python()), "-m", "pip", "install", "--quiet", "--disable-pip-version-check", PAQUETE])
    except (RuntimeError, OSError, subprocess.TimeoutExpired):
        shutil.rmtree(e, ignore_errors=True)
        raise


def bajar_voz() -> None:
    """El motor y su modelo, para las diez voces (unos 550 MB, una sola vez)."""
    _entorno()
    if hay_voz():
        return
    d = carpeta() / "voz"
    d.mkdir(parents=True, exist_ok=True)
    _correr([str(python()), "-I", "-c", "from supertonic import TTS; TTS()"],
            env={"SUPERTONIC_CACHE_DIR": str(d), "HF_HUB_DISABLE_TELEMETRY": "1"})
    if not hay_voz():
        raise RuntimeError(idioma.t("No se pudo bajar: {motivo}", motivo="supertonic"))


def bajar_nombre() -> None:
    """El modelo pequeño que convierte la voz en rasgos (2,4 MB), con su suma comprobada."""
    _entorno()
    d = carpeta() / "nombre"
    d.mkdir(parents=True, exist_ok=True)
    for archivo, suma in RASGOS.items():
        if (d / archivo).is_file():
            continue
        with urllib.request.urlopen(f"{_RASGOS}/{archivo}", timeout=60) as r:  # noqa: S310 — dirección fija
            datos = r.read()
        if hashlib.sha256(datos).hexdigest() != suma:
            raise RuntimeError(idioma.t("No se pudo bajar: {motivo}", motivo=archivo))
        tmp = d / (archivo + ".parcial")
        tmp.write_bytes(datos)
        tmp.replace(d / archivo)


# ── El proceso aparte ────────────────────────────────────────────────────────────────────

class Proceso:
    """natural_trabajador.py con un papel («voz» o «nombre»). Se queda cargado hasta «cerrar» o «cuidar»."""

    def __init__(self, papel: str):
        self.papel = papel
        self.lock = threading.RLock()
        self.ultimo = 0.0
        self.proc: subprocess.Popen[bytes] | None = None
        self._errores: Any = None

    def arrancar(self) -> None:
        with self.lock:
            if self.proc is not None and self.proc.poll() is None:
                return
            self._errores = tempfile.TemporaryFile()
            self.proc = subprocess.Popen(
                [str(python()), "-I", "-B", str(Path(__file__).with_name("natural_trabajador.py")), self.papel,
                 str(carpeta() / self.papel)],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=self._errores,
                env={**os.environ, "HF_HUB_OFFLINE": "1"})
            self.ultimo = time.monotonic()
            if not self.leer().get("listo"):
                motivo = self.motivo()
                self.cerrar()
                raise RuntimeError(idioma.t("El motor de las voces naturales no arranca ({motivo}): vuelve a bajarlo.", motivo=motivo))

    def motivo(self) -> str:
        try:
            self._errores.seek(0)
            return (self._errores.read().decode("utf-8", "replace").strip().splitlines() or ["?"])[-1][:160]
        except (OSError, ValueError, AttributeError):
            return "?"

    def mandar(self, d: dict[str, Any]) -> None:
        assert self.proc and self.proc.stdin
        self.ultimo = time.monotonic()
        self.proc.stdin.write((json.dumps(d, ensure_ascii=False) + "\n").encode("utf-8"))
        self.proc.stdin.flush()

    def leer(self) -> dict[str, Any]:
        """La respuesta que sigue; vacía si el proceso se cerró."""
        assert self.proc and self.proc.stdout
        try:
            return json.loads(self.proc.stdout.readline() or b"{}")
        except ValueError:
            return {}

    def bytes(self, n: int) -> bytes:
        assert self.proc and self.proc.stdout
        return self.proc.stdout.read(n)

    def pedir(self, d: dict[str, Any]) -> dict[str, Any]:
        with self.lock:
            self.arrancar()
            self.mandar(d)
            r = self.leer()
        if not r or "error" in r:
            raise RuntimeError(r.get("error") or self.motivo())
        return r

    def cuidar(self, inactivo: float) -> None:
        if self.proc and self.lock.acquire(blocking=False):      # hablando: no se toca
            try:
                if time.monotonic() - self.ultimo > inactivo:
                    self.cerrar()
            finally:
                self.lock.release()

    def cerrar(self) -> None:
        p, self.proc = self.proc, None
        if p:
            p.terminate()
            try:
                p.wait(timeout=3)
            except subprocess.TimeoutExpired:
                p.kill()


VOZ = Proceso("voz")
NOMBRE = Proceso("nombre")


def rasgos(pcm: bytes) -> list[list[float]]:
    return NOMBRE.pedir({"rasgos": base64.b64encode(pcm).decode()})["rasgos"]


def distancias(pcm: bytes, muestras: list[list[list[float]]]) -> list[float]:
    return NOMBRE.pedir({"comparar": base64.b64encode(pcm).decode(), "con": muestras})["distancias"]
