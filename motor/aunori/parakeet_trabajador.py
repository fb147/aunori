# SPDX-License-Identifier: GPL-3.0-or-later
"""El proceso que reconoce la voz con Parakeet (13 §10.1). Corre con el Python de su propio entorno (parakeet.py):
por eso no importa nada de Aunori. Habla por su entrada y su salida, un JSON por línea:

  ← {"listo": true}
  → {"wav": ruta, "idioma": "es", …}     ← {"texto": "…"} o {"error": "…"}
"""
import json
import os
import re
import sys
import wave

# Las letras de cada idioma de Aunori, además de a–z. Parakeet adivina el idioma, y alguna vez se equivoca.
LETRAS = {"es": "áéíóúüñ", "en": "éèêëïöüçñ", "pt": "áâãàçéêíóôõúü", "it": "àèéìíîòóùú"}


def de_otra_lengua(texto, idioma):
    """¿Trae letras que ese idioma no usa? Con uno que no se conoce, nunca."""
    letras = {c for c in texto.lower() if c.isalpha()}
    if idioma == "ru":
        return bool(letras) and not any("а" <= c <= "я" or c == "ё" for c in letras)
    if idioma not in LETRAS:
        return False
    return any(not ("a" <= c <= "z" or c in LETRAS[idioma]) for c in letras)


def main(modelo, hilos):
    import numpy as np
    import sherpa_onnx
    r = sherpa_onnx.OfflineRecognizer.from_transducer(
        *(os.path.join(modelo, x) for x in ("encoder.int8.onnx", "decoder.int8.onnx", "joiner.int8.onnx", "tokens.txt")),
        num_threads=hilos, model_type="nemo_transducer")

    def oye(x):
        s = r.create_stream()
        s.accept_waveform(16000, x.astype(np.float32))
        r.decode_stream(s)
        return re.sub(r"\s+", " ", s.result.text).strip()

    oye(np.zeros(16000))              # la primera vuelta tarda más: que no le toque a la persona
    print(json.dumps({"listo": True}), flush=True)
    for linea in sys.stdin:
        p = json.loads(linea)
        try:
            with wave.open(p["wav"]) as w:
                x = np.frombuffer(w.readframes(w.getnframes()), np.int16) / 32768
            t = oye(x) if len(x) > 1600 else ""
            if t and de_otra_lengua(t, p.get("idioma")):      # un poco más rápido suele salir en el idioma correcto
                otra = oye(np.interp(np.arange(0, len(x), 1.06), np.arange(len(x)), x))
                t = otra if otra and not de_otra_lengua(otra, p["idioma"]) else t
            print(json.dumps({"texto": t}), flush=True)
        except Exception as ex:  # noqa: BLE001 — una frase que falla no cierra el proceso
            print(json.dumps({"error": str(ex)[:300]}), flush=True)


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]))
