# SPDX-License-Identifier: GPL-3.0-or-later
"""Lo que comparten las pruebas de voz: carpetas de mentira, audio sintético, un oído y una voz falsos.

Se importa antes que nada: prepara el entorno para que nada toque la configuración ni el equipo.
"""

import json
import math
import os
import random
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
T = Path(tempfile.mkdtemp(prefix="aunori-f18-voz-"))
CACHE_REAL = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache")
H = T / "home"
ENV = {**os.environ, "HOME": str(H), "XDG_CONFIG_HOME": str(T / "config"), "XDG_CACHE_HOME": str(T / "cache"),
       "XDG_STATE_HOME": str(T / "state"), "XDG_DATA_HOME": str(T / "data"), "XDG_RUNTIME_DIR": str(T / "run"),
       "AUNORI_SIN_SISTEMA": "1", "LANG": "es_MX.UTF-8", "AUNORI_ASISTENTE_SIMULADO": str(T / "simulado.json")}
for k in ("HYPRLAND_INSTANCE_SIGNATURE", "AUNORI_IDIOMA"):
    ENV.pop(k, None)
for d in ("home", "run", "config", "state", "cache", "data"):
    (T / d).mkdir()
os.environ.clear()
os.environ.update(ENV)
sys.path.insert(0, str(REPO / "motor"))

from aunori import asistente as A, asistente_servicio as S, dictado as D, oido as O  # noqa: E402

cuenta = {"bien": 0, "total": 0}


def es(nombre, cond):
    cuenta["total"] += 1
    cuenta["bien"] += bool(cond)
    if not cond:
        print("  falla:", nombre)


personal = T / "config/aunori/personal/asistente"
personal.mkdir(parents=True)


def ajustes(**extra):
    # sin seguir la conversación, salvo donde se prueba: el audio falso se repite cada vez que se abre
    extra["oido"] = {"seguir": 0, **extra.get("oido", {})}
    (personal / "ajustes.json").write_text(json.dumps({"cerebros": ["simulado"], "nombre": "Asistente", **extra}), encoding="utf-8")


def simulado(tabla):
    (T / "simulado.json").write_text(json.dumps(tabla, ensure_ascii=False), encoding="utf-8")


ajustes()
simulado({"qué hora es": {"tipo": "respuesta", "decir": "Son las diez.", "acciones": [], "buscar": None, "delegar": None},
          "papelera": {"tipo": "accion", "decir": "Vaciando.", "acciones": ["aunori alm limpiar papelera"], "buscar": None,
                       "delegar": None}})

# ── Audio sintético ──────────────────────────────────────────────────────────────────────
R = random.Random(7)
F = O.FRECUENCIA


def _pcm(muestras):
    import array
    return array.array("h", (max(-32768, min(32767, int(x))) for x in muestras)).tobytes()


def silencio(seg, ruido=40):
    return _pcm(R.uniform(-ruido, ruido) for _ in range(int(seg * F)))


def voz(seg, amp=4000, fondo=0):
    # dos armónicos con una envolvente de sílabas (4 Hz) que nunca baja del 20 %
    return _pcm(amp * (0.6 + 0.4 * math.sin(2 * math.pi * 4 * i / F)) * (math.sin(2 * math.pi * 180 * i / F)
                + 0.5 * math.sin(2 * math.pi * 360 * i / F)) / 1.5 + R.uniform(-fondo, fondo) for i in range(int(seg * F)))


def ventilador(seg, amp=1500):
    return _pcm(R.uniform(-amp, amp) * 1.7 for _ in range(int(seg * F)))


def detectar(pcm, **kw):
    d = O.Detector(**kw)
    for i in range(0, len(pcm) - O.BYTES_CUADRO + 1, O.BYTES_CUADRO):
        if d.cuadro(pcm[i:i + O.BYTES_CUADRO]):
            break
    return d, d.cuadros * O.SEG_CUADRO


# ── Una fuente de audio, un oído y una voz de mentira ────────────────────────────────────
class Fuente:
    """Una fuente de audio: lo dado y luego silencio sin fin; en tiempo real si se pide."""

    def __init__(self, pcm, real=False, fin=True):
        self.pcm, self.real, self.fin, self.i = pcm, real, fin, 0
        self.leido = 0

    def read(self, n):
        if self.real:
            time.sleep(n / (2 * F))
        trozo = self.pcm[self.i:self.i + n]
        self.i += n
        if not trozo and self.fin:
            trozo = silencio(n / (2 * F))[:n]
        self.leido += len(trozo)
        return trozo


class OidoFalso:
    motor, modelo = "prueba", "x"

    def __init__(self, texto):
        self.texto, self.segundos, self.calentado, self.vocab = texto, -1.0, False, ""

    def listo(self):
        return True, ""

    def calentar(self):
        self.calentado = True

    def transcribir(self, wav, vocab="", corto=False):
        self.segundos = (wav.stat().st_size - 44) / (2 * F)
        self.vocab = vocab
        return self.texto

    def rapido(self):
        return False                 # sin texto en vivo, salvo donde se prueba

    def cuidar(self):
        pass

    def cerrar(self):
        pass


def servicio(audio, texto="qué hora es en Tokio", real=False):
    s = S.Servicio(fuente_audio=lambda: Fuente(audio, real=real))
    s.oido = OidoFalso(texto)
    return s


def esperar(s, estados=("reposo", "respuesta"), limite=15.0):
    fin = time.monotonic() + limite
    while time.monotonic() < fin:
        e = s.estado["estado"]
        if e in estados and (e in ("escuchando", "confirmando", "hablando") or not s.ocupado()):
            return True
        time.sleep(0.05)
    return False


class VozFalsa:
    error = falta = ""

    def __init__(self, si):
        self.si = si

    def dijo(self, texto):
        pass

    def activa(self):
        return self.si

    def calentar(self):
        pass

    def se_sabe(self):
        return False

    def hablar(self, texto, parar, al_nivel=None):
        self.dijo(texto)
        return True


class OidoVarios(OidoFalso):
    def __init__(self, textos):
        super().__init__("")
        self.textos = list(textos)

    def transcribir(self, wav, vocab="", corto=False):
        return self.textos.pop(0) if self.textos else ""


def terminar(que):
    print(f"Asistente, {que}: {cuenta['bien']} de {cuenta['total']}.")
    if cuenta["bien"] == cuenta["total"]:
        shutil.rmtree(T, ignore_errors=True)
        raise SystemExit(0)
    print(f"  carpetas de la prueba: {T}")
    raise SystemExit(1)
