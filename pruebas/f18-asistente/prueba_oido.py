#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Los reconocedores de voz (13 §10.1): cuál se usa, bajar Parakeet, su proceso y lo que se corrige del texto.
Sin red, sin modelo y sin micrófono: un servidor de mentira (file://) y un sherpa_onnx de mentira."""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from falsos_voz import *  # noqa: E402, F401, F403
from falsos_voz import _pcm  # noqa: E402
import hashlib  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import subprocess  # noqa: E402
from aunori import asistente_ajustes as AJ, parakeet as K, parakeet_trabajador as W  # noqa: E402

# ── Cuál se usa ──
_which, _py = O.shutil.which, O._hay_openai_whisper
cual = lambda cpp, py, pk, pref="": (setattr(O.shutil, "which", lambda x: "/x" if cpp and x == "whisper-cli" else None), setattr(O, "_hay_openai_whisper", lambda: py),  # noqa: E731
                                     setattr(K, "hay", lambda: pk), O.motor_disponible(pref))[-1]
_hay = K.hay
es("sin elegir, usa el primero que haya", (cual(1, 1, 1), cual(0, 1, 1), cual(0, 0, 1), cual(0, 0, 0)) == ("whisper-cpp", "openai-whisper", "parakeet", ""))
es("elegido y presente, ese; si ya no está, otro y no se queda sorda", (cual(1, 1, 1, "parakeet"), cual(0, 1, 0, "parakeet")) == ("parakeet", "openai-whisper"))


def ajuste(*a):
    try:
        return AJ._oido_motor(list(a))
    except ValueError as ex:
        return "✗ " + str(ex)


cual(0, 1, 0)
es("sin bajar, elegirlo dice cómo bajarlo", "oido bajar" in ajuste("parakeet") and "671" in ajuste("parakeet"))
es("«whisper» es el que esté; «auto», el que haya", (ajuste("whisper"), ajuste("auto")) == ("openai-whisper", ""))
cual(0, 0, 1)
es("sin Whisper, pedirlo lo dice", ajuste("whisper").startswith("✗") and ajuste("parakeet") == "parakeet" and ajuste("otra").startswith("✗"))
es("Ajustes sabe cuáles hay", AJ.estado()["oidos"] == ["parakeet"])
O.shutil.which, O._hay_openai_whisper, K.hay = _which, _py, _hay

# ── Bajarlo ──
lejos = T / "lejos"
lejos.mkdir()
datos = {"tokens.txt": b"a 0\n" * 50, "encoder.int8.onnx": b"x" * 3_000_000}
for n, b in datos.items():
    (lejos / n).write_bytes(b)
K._MODELO, K.ARCHIVOS = lejos.as_uri(), {n: (len(b), hashlib.sha256(b).hexdigest()) for n, b in datos.items()}
_preparar, K.preparar_entorno = K.preparar_entorno, lambda: None
pasos = []
es("antes de bajarlo no está", not K.hay())
K.bajar(pasos.append)
es("lo baja, comprueba cada archivo y dice por dónde va", K.hay() and pasos[-1] == 100 and pasos == sorted(set(pasos)))
(K.modelo() / "encoder.int8.onnx").unlink()
(lejos / "encoder.int8.onnx").write_bytes(b"y" * 3_000_000)
try:
    K.bajar()
    es("algo cambiado en el camino no se acepta", False)
except RuntimeError:
    es("algo cambiado en el camino no se acepta, y no deja restos", not K.hay() and [x.name for x in K.modelo().iterdir()] == ["tokens.txt"])
(lejos / "encoder.int8.onnx").write_bytes(datos["encoder.int8.onnx"])
(lejos / "tokens.txt").unlink()                    # lo que ya estaba no se baja otra vez
K.bajar()
es("si se cortó, sigue desde lo que falta", K.hay())

# ── El entorno, si el sistema cambia de Python ──
hechos = []
K.preparar_entorno = lambda: hechos.append(1)
es("sin entorno, se rehace antes de arrancar", (K.orden()[0].endswith("entorno/bin/python"), hechos) == (True, [1]))
v = subprocess.run(["/usr/bin/python3", "-c", "import sys; print('%d.%d' % sys.version_info[:2])"], capture_output=True, text=True).stdout.strip()
(K.carpeta() / "entorno/bin").mkdir(parents=True)
(K.carpeta() / "entorno/bin/python").write_text("")
(K.carpeta() / "entorno/lib/python2.7/site-packages/sherpa_onnx").mkdir(parents=True)
es("con las bibliotecas de otro Python, también", not K.entorno_sano())
(K.carpeta() / f"entorno/lib/python{v}/site-packages/sherpa_onnx").mkdir(parents=True)
es("si es el mismo, no se toca", K.entorno_sano() and K.orden() and hechos == [1])


# ── El proceso, con un sherpa_onnx de mentira ──
(T / "falso").mkdir()
(T / "falso/sherpa_onnx.py").write_text('''
class _R: text = ""
class _S:
    def __init__(s): s.result = _R()
    def accept_waveform(s, f, x): s.x = x
class OfflineRecognizer:
    @classmethod
    def from_transducer(c, *a, **k): return c()
    def create_stream(s): return _S()
    def decode_stream(s, st):
        n, fuerte = len(st.x), float(abs(st.x).max()) if len(st.x) else 0
        if fuerte > 0.9: raise ValueError("se atoró")
        st.result.text = "" if fuerte == 0 else "Yeah." if n == 8000 else (" Hier estävin  tänään." if n == 32000 else "Cierra esta ventana.") if fuerte < 0.2 else "Abre la carpeta de Aún Ari."
''', encoding="utf-8")


def con_falso():
    return ["env", f"PYTHONPATH={T / 'falso'}", "python3", "-B", str(Path(K.__file__).with_name("parakeet_trabajador.py")), "modelo", "2"]


_orden, K.orden = K.orden, con_falso
cual(0, 1, 1)
t = O.Transcriptor({"nombre": "Nori", "oido": {"motor": "parakeet", "aceleracion": "cuda", "idioma": "es"}})
es("nunca usa la gráfica, aunque la aceleración la pida", t.motor == "parakeet" and t.dispositivo() == "cpu")
es("en vivo espera a que cargue", not t.rapido())
t.calentar()
es("cargado, ya muestra lo que se dice mientras se dice", t._vivo() and t.rapido() and t.falla == "")
wav = lambda seg, amp: O.guardar_wav(_pcm(amp for _ in range(int(seg * F))), T / "x.wav")  # noqa: E731
es("transcribe, y escribe bien las palabras propias", t.transcribir(wav(1, 9000)) == "Abre la carpeta de Aunori.")
es("si sale en otro idioma, lo intenta un poco más rápido", t.transcribir(wav(2, 3000)) == "Cierra esta ventana.")
es("la muletilla que inventa con un ruido no es texto; en inglés sí puede serlo", t.transcribir(wav(0.5, 9000)) == "" and (setattr(t, "idioma", "en"), t.transcribir(wav(0.5, 9000)), setattr(t, "idioma", "es"))[1] == "Yeah.")
es("el silencio y un clic no son texto", t.transcribir(wav(1, 0)) == "" and t.transcribir(wav(0.05, 9000)) == "")
try:
    t.transcribir(wav(1, 32000))
    es("una frase que falla lo dice", False)
except RuntimeError as ex:
    es("una frase que falla lo dice, y la siguiente se transcribe", "se atoró" in str(ex) and t.transcribir(wav(1, 9000)) != "")
t.cerrar()


# ── El elegido no arranca: sigue otro ──
_trabajador, roto = O.Transcriptor._TRABAJADOR, 'import sys; sys.exit("ImportError: libprotobuf.so.37.1.0: cannot open shared object file: No such file")'
O.Transcriptor._TRABAJADOR = roto
nuevo = lambda motor="openai-whisper", **k: O.Transcriptor({"nombre": "Nori", "oido": {"motor": motor, "aceleracion": "cpu", "idioma": "es"}}, **k)  # noqa: E731
cual(0, 1, 1)
t = nuevo()
t.calentar()
es("si el elegido no arranca, mientras hablas se prepara otro", t.motor == "parakeet" and t._vivo() and t.falla == "")
es("y se dice cuál, y qué le falta al tuyo", t.relevo() == "Whisper no arranca (falta libprotobuf.so.37.1.0). Mientras, te entiendo con Parakeet")
t.cerrar()
t = nuevo()
es("sin haberlo preparado, la primera frase tampoco se pierde", t.transcribir(wav(1, 9000)) == "Abre la carpeta de Aunori." and t.relevo() != "")
t.cerrar()
t = nuevo("parakeet")
try:
    t.transcribir(wav(1, 32000))
except RuntimeError:
    pass
es("una frase que falla no cambia de reconocedor", t.motor == "parakeet" and t.relevo() == "" and t._vivo())
t.cerrar()
t = nuevo(solo=True)
t.calentar()
es("al compararlos, cada uno responde por sí mismo", t.motor == "openai-whisper" and "libprotobuf" in t.falla)
cual(0, 1, 0)
t = nuevo()
t.calentar()
es("si no queda con qué, dice por qué y lo intenta otra vez con el elegido", t.motor == "openai-whisper" and "libprotobuf" in t.falla and t.relevo() == "")

# whisper-cpp no se queda abierto: su programa puede no arrancar, y volver a arrancar tras actualizar
binario = T / "bin" / "whisper-cli"
binario.parent.mkdir(exist_ok=True)


def whisper_cli(sano):
    binario.write_text("#!/bin/sh\n" + ("echo 'Abre los ajustes.'" if sano else "echo 'whisper-cli: error while loading shared libraries: libggml.so.0: cannot open shared object file' >&2; exit 127"))
    binario.chmod(0o755)


_ruta, os.environ["PATH"] = os.environ["PATH"], f"{binario.parent}:{os.environ['PATH']}"
_modelo, O.modelo_cpp = O.modelo_cpp, lambda m: binario
whisper_cli(False)
cual(1, 0, 1)
t = nuevo("whisper-cpp")
es("whisper-cpp sin una biblioteca: sigue Parakeet", t.transcribir(wav(1, 9000)) == "Abre la carpeta de Aunori." and "libggml.so.0" in t.relevo())
t.cerrar()
cual(1, 0, 0)
t = nuevo("whisper-cpp")
try:
    t.transcribir(wav(1, 9000))
except RuntimeError:
    pass
t.calentar()
antes = t.falla
whisper_cli(True)
t.calentar()
es("en cuanto vuelve a arrancar, deja de quejarse", "libggml.so.0" in antes and t.falla == "" and t.transcribir(wav(1, 9000)) == "Abre los ajustes.")
O.modelo_cpp = lambda m: T / "no-esta.bin"
cual(1, 0, 1)
es("whisper-cpp sin su modelo no se queda sordo si hay otro", nuevo("whisper-cpp").motor == "parakeet")
O.modelo_cpp, os.environ["PATH"] = _modelo, _ruta

# un reconocedor colgado a media frase no deja sin voz hasta reiniciar
O.Transcriptor._TRABAJADOR = 'import sys, time; print("{}", flush=True); sys.stdin.readline(); time.sleep(60)'
cual(0, 1, 0)
t, dijo = nuevo(), []


def pedir():
    try:
        dijo.append(t.transcribir(wav(1, 9000)))
    except (RuntimeError, OSError) as ex:
        dijo.append(ex)


t.siempre, _tope, O.ATORADO = True, O.ATORADO, 0.3
import threading  # noqa: E402
h = threading.Thread(target=pedir, daemon=True)
h.start()
for _ in range(60):
    time.sleep(0.1)
    if t._pedido and time.monotonic() - t._pedido > 0.4:
        t.cuidar()
        break
h.join(timeout=5)
es("si se cuelga con una frase, se cierra y la siguiente empieza de nuevo", not h.is_alive() and isinstance(dijo[0], Exception) and not t._lock.locked())
O.ATORADO, O.Transcriptor._TRABAJADOR = _tope, roto
cual(0, 1, 1)
t.cerrar()
t = nuevo("parakeet")


def sin_red():
    raise RuntimeError("No se pudo bajar: sin red")


K.orden = sin_red
t.calentar()
es("si el entorno no se puede rehacer (y tampoco hay otro que arranque), dice por qué", "sin red" in t.falla and not t._vivo() and t.motor == "parakeet")
O.Transcriptor._TRABAJADOR = _trabajador
K.orden, K.preparar_entorno = _orden, _preparar
O.shutil.which, O._hay_openai_whisper, K.hay = _which, _py, _hay

# ── Lo que se corrige ──
P = ["Aunori", "Nori", "Zotero"]
es("una palabra propia mal escrita se corrige", [O.arreglar(x, P) for x in ("Abre Aún Ari.", "abre sotero, por favor", "aunori")] == ["Abre Aunori.", "abre Zotero, por favor", "Aunori"])
igual = ["Ahora no riego.", "La memoria está llena, no ríe.", "Un orificio, ¿no?", "¿Y Nora?", ""]
es("lo que solo se parece un poco se queda como está", [O.arreglar(x, P) for x in igual] == igual)
es("sabe qué letras no son de cada idioma", [W.de_otra_lengua(*x) for x in (("tänään", "es"), ("Año, pingüino y café", "es"), ("coração", "pt"), ("Открой", "ru"), ("hello", "ru"), ("Küche", "xx"), ("80 %", "es"))]
   == [True, False, False, False, True, False, False])

terminar("oído")
