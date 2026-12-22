# SPDX-License-Identifier: GPL-3.0-or-later
"""El proceso aparte de las voces naturales y del nombre aprendido (13 §10.4 y §10.5).

Lo corre el Python de su propio entorno (~/.local/share/aunori/asistente/natural), no el del sistema:
por eso no importa nada de Aunori. Habla por su entrada y su salida, un JSON por línea:

  voz <carpeta del modelo>      {"texto", "voz", "velocidad", "tono", "idioma"} → {"pcm": bytes} y el audio
                                (s16, mono, 44100), una vez por frase; al final {"fin": true}.
                                {"parar": true} deja de hablar en la frase que va.
  nombre <carpeta del modelo>   {"rasgos": pcm en base64} → {"rasgos": [[…]]}
                                {"comparar": pcm en base64, "con": [rasgos…]} → {"distancias": […]}
"""

import base64
import json
import os
import re
import sys
import threading

FRECUENCIA = 44100
VELOCIDAD_NORMAL = 1.05          # la que recomienda el motor de la voz


def _salida():
    """La salida para los datos; lo que impriman las bibliotecas se va a los errores."""
    datos = os.fdopen(os.dup(1), "wb")
    os.dup2(2, 1)
    return datos


def frases(texto, minimo=24):
    """El texto en frases; las muy cortas se juntan con la siguiente («Listo. Bajé el brillo.»)."""
    out = []
    for f in re.split(r"(?<=[.!?…:;])\s+|\n+", texto.strip()):
        f = f.strip()
        if not f:
            continue
        if out and len(out[-1]) < minimo:
            out[-1] += " " + f
        else:
            out.append(f)
    return out


def servir_voz(modelo):
    os.environ["SUPERTONIC_CACHE_DIR"] = modelo
    import numpy as np
    from supertonic import AVAILABLE_LANGUAGES, TTS

    salida = _salida()

    def di(d, datos=b""):
        salida.write((json.dumps(d) + "\n").encode() + datos)
        salida.flush()

    tts = TTS(intra_op_num_threads=max(2, min(6, (os.cpu_count() or 4) // 2)))
    estilos = {}
    pedidos, hay, parar = [], threading.Condition(), threading.Event()

    def leer():
        for linea in sys.stdin:
            p = json.loads(linea)
            if p.get("parar"):
                parar.set()
                continue
            with hay:
                pedidos.append(p)
                hay.notify()
        os._exit(0)                      # se cerró la entrada: el servicio terminó

    def grave(w, r):
        """Más grave: se dijo más rápido y aquí se estira, así dura lo mismo."""
        n = int(len(w) / r)
        x, y = np.fft.rfft(w), np.zeros(n // 2 + 1, np.complex128)
        k = min(len(x), len(y))
        y[:k] = x[:k]
        return np.fft.irfft(y, n) * (n / len(w))

    threading.Thread(target=leer, daemon=True).start()
    di({"listo": True, "frecuencia": FRECUENCIA})
    while True:
        with hay:
            while not pedidos:
                hay.wait()
            p = pedidos.pop(0)
            parar.clear()
        try:
            v, tono = p["voz"], min(1.2, max(0.8, float(p.get("tono") or 1)))
            if v not in estilos:
                estilos[v] = tts.get_voice_style(voice_name=v)
            veloc = min(2.0, max(0.7, VELOCIDAD_NORMAL * float(p.get("velocidad") or 1) / tono))
            lengua = p.get("idioma") if p.get("idioma") in AVAILABLE_LANGUAGES else "na"
            for f in frases(p["texto"]):
                if parar.is_set():
                    break
                try:
                    w, _ = tts.synthesize(f, voice_style=estilos[v], lang=lengua, speed=veloc)
                except ValueError as ex:             # un signo que esta voz no conoce: se dice sin él
                    raros = set(re.findall(r"'(.)'", str(ex))) if "unsupported" in str(ex) else set()
                    f = "".join(" " if c in raros else c for c in f).strip()
                    if not raros or not re.search(r"\w", f):
                        raise
                    w, _ = tts.synthesize(f, voice_style=estilos[v], lang=lengua, speed=veloc)
                w = np.asarray(w, dtype=np.float64).squeeze()
                if tono != 1:
                    w = grave(w, tono)
                w = np.concatenate([w, np.zeros(int(0.12 * FRECUENCIA))])
                pcm = (np.clip(w, -1, 1) * 32767).astype("<i2").tobytes()
                di({"pcm": len(pcm)}, pcm)
            di({"fin": True})
        except Exception as ex:  # noqa: BLE001 — un texto raro no tira el proceso
            di({"fin": True, "error": str(ex)[:300]})


def servir_nombre(modelo):
    import numpy as np
    import onnxruntime as ort

    salida = _salida()
    op = ort.SessionOptions()
    op.intra_op_num_threads = op.inter_op_num_threads = 1
    mel = ort.InferenceSession(os.path.join(modelo, "melspectrogram.onnx"), op)
    emb = ort.InferenceSession(os.path.join(modelo, "embedding_model.onnx"), op)
    n_mel, n_emb = mel.get_inputs()[0].name, emb.get_inputs()[0].name

    def rasgos(b64):
        """Un vector de 96 números cada 40 ms, cada uno sobre 0,76 s de sonido."""
        x = np.frombuffer(base64.b64decode(b64), "<i2").astype(np.float32)[None]
        s = mel.run(None, {n_mel: x})[0].reshape(-1, 32) / 10 + 2
        v = [s[i:i + 76] for i in range(0, len(s) - 75, 4)]
        if not v:
            return np.zeros((0, 96), np.float32)
        e = emb.run(None, {n_emb: np.stack(v)[..., None].astype(np.float32)})[0].reshape(len(v), 96)
        return e / (np.linalg.norm(e, axis=1, keepdims=True) + 1e-9)

    def distancia(ref, x):
        """La muestra entera contra el mejor tramo de x (alineación en el tiempo); 0 es idéntico."""
        if not len(ref) or not len(x):
            return 9.0
        c = 1 - ref @ x.T
        n, m = c.shape
        d, largo = c[0].copy(), np.ones(m)
        for i in range(1, n):
            nd, nl = np.empty(m), np.empty(m)
            for j in range(m):
                a, la = d[j], largo[j]
                if j:
                    if d[j - 1] * la < a * largo[j - 1]:
                        a, la = d[j - 1], largo[j - 1]
                    if nd[j - 1] * la < a * nl[j - 1]:
                        a, la = nd[j - 1], nl[j - 1]
                nd[j], nl[j] = a + c[i, j], la + 1
            d, largo = nd, nl
        return float((d / largo).min())

    def di(d):
        salida.write((json.dumps(d) + "\n").encode())
        salida.flush()

    di({"listo": True})
    guardados = {}
    for linea in sys.stdin:
        try:
            p = json.loads(linea)
            if "rasgos" in p:
                di({"rasgos": [[round(float(v), 4) for v in f] for f in rasgos(p["rasgos"])]})
            else:
                clave = json.dumps(p["con"])
                if clave not in guardados:
                    guardados = {clave: [np.array(r, np.float32).reshape(-1, 96) for r in p["con"]]}
                x = rasgos(p["comparar"])
                di({"distancias": [round(distancia(r, x), 4) for r in guardados[clave]]})
        except Exception as ex:  # noqa: BLE001
            di({"error": str(ex)[:300]})


if __name__ == "__main__":
    {"voz": servir_voz, "nombre": servir_nombre}[sys.argv[1]](sys.argv[2])
