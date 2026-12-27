#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""F18, parte de voz (13, fase 2): el detector de voz, el dictado, las frases fantasma y el servicio.

Sin micrófono, sin Whisper y sin IA: el audio es sintético (tonos y ruido), el oído es uno falso que
devuelve un texto fijo y el cerebro es el simulado (AUNORI_SIN_SISTEMA=1). Nada se escribe en ventanas
ni se hace en el equipo: el dictado y las manos se reemplazan por unos que solo anotan.

Con AUNORI_PRUEBA_OIDO=1 se agrega la ida y vuelta real: piper dice una frase y Whisper la escucha.
"""

import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from falsos_voz import *  # noqa: E402, F401, F403 — antes que nada: prepara las carpetas de mentira
from falsos_voz import _pcm  # noqa: E402, F401

# ── El detector de voz ───────────────────────────────────────────────────────────────────
d, t = detectar(silencio(0.5) + voz(1.0) + silencio(2.0))
es("corta tras la pausa cuando alguien habló", d.hablo and d.terminado and abs(t - 2.4) < 0.2)
d, t = detectar(silencio(7))
es("sin voz termina a la espera (6 s) y dice que nadie habló", not d.hablo and d.terminado and abs(t - 6.0) < 0.1)
d, t = detectar(ventilador(7))
es("un ruido parejo (ventilador) no cuenta como voz", not d.hablo and abs(t - 6.0) < 0.1)
d, t = detectar(ventilador(0.5) + voz(1.0, amp=12000, fondo=1500) + ventilador(2.0))
es("la voz se oye por encima del ruido parejo", d.hablo)
d, t = detectar(silencio(0.4) + voz(1.0, amp=330) + silencio(2.0))
es("una voz bajita también se oye, y corta en su pausa", d.hablo and d.terminado and abs(t - 2.3) < 0.25)
d, t = detectar(voz(1.0) + silencio(2.0))
es("empezar a hablar de inmediato, sin silencio antes, también sirve", d.hablo and abs(t - 1.9) < 0.3)
d, t = detectar(silencio(0.4) + voz(1.0, amp=9000) + voz(3.0, amp=600))
es("gente al fondo, mucho más bajito, no alarga la escucha", d.hablo and d.terminado and t < 2.8)
d, t = detectar(voz(0.3) + silencio(3), sordo=0.45, espera=2)
es("la nota que avisa que escucha no cuenta como voz", not d.hablo and abs(t - 2.0) < 0.1)
d, t = detectar(voz(5), maximo=3)
es("nunca escucha más del máximo", d.terminado and abs(t - 3.0) < 0.1)
es("voz_en: reconoce voz en lo ya grabado", O.voz_en(silencio(0.4) + voz(0.6)) and not O.voz_en(silencio(2)))
ev = threading.Event()




abrio = []
pcm, hablo = O.grabar(threading.Event(), O.Detector(espera=1.0), entrada=lambda: Fuente(bytes(int(1.2 * F) * 2) + silencio(0.3) + voz(0.8)),
                      al_abrir=lambda: abrio.append("abre"), al_tardar=lambda: abrio.append("tarda"))
es("un micrófono Bluetooth que tarda: los ceros no gastan la espera, y se avisa", hablo and abrio == ["tarda", "abre"])
niveles = []
pcm, hablo = O.grabar(ev, O.Detector(), al_nivel=niveles.append, entrada=lambda: Fuente(silencio(0.5) + voz(1.0), real=True))
es("grabar: corta solo con el detector, devuelve el audio y si hubo voz", ev.is_set() and hablo and 2.2 < len(pcm) / (2 * F) < 2.6)
es("grabar: avisa el nivel para el orbe", niveles and max(niveles) > 0.2)

# ── Sin micrófono: se dice, y no «No escuché nada» ───────────────────────────────────────
def pw_record_falso(cuerpo):
    d = T / "bin"
    d.mkdir(exist_ok=True)
    (d / "pw-record").write_text("#!/bin/sh\n" + cuerpo)
    (d / "pw-record").chmod(0o755)
    os.environ["PATH"] = f"{d}:{ENV['PATH']}"


# Como el real: con --raw, muestras tal cual; sin --raw, encabezado .snd y los bytes al revés
(T / "voz.raw").write_bytes(silencio(0.4) + voz(1.0) + silencio(2.0))
al_reves = O.array.array("h", (T / "voz.raw").read_bytes())
al_reves.byteswap()
(T / "voz.snd").write_bytes(b".snd" + bytes(20) + al_reves.tobytes())
pw_record_falso(f'case "$*" in *--raw*) cat "{T}/voz.raw";; *) cat "{T}/voz.snd";; esac\n')
pcm, hablo = O.grabar(threading.Event(), O.Detector())
es("lo que entrega pw-record se lee con los bytes en su orden", hablo and (T / "voz.raw").read_bytes().startswith(pcm))


def foto_audio(mic="no", audifonos="yes", otra=False):
    ruta = lambda d, n, a, t: {"direction": d, "name": n, "available": a, "info": [1, "port.type", t]}
    f = [{"id": 46, "info": {"props": {"media.class": "Audio/Device"}, "params": {"EnumRoute": [
            ruta("Input", "mic", mic, "mic"), ruta("Output", "bocinas", "no", "speaker"), ruta("Output", "aud", audifonos, "headphones")]}}},
         {"id": 58, "info": {"props": {"media.class": "Audio/Source", "node.name": "clavija", "device.id": 46}}}]
    return f + ([{"id": 60, "info": {"props": {"media.class": "Audio/Source", "node.name": "usb", "device.id": 47}}}] if otra else [])


es("audífonos que no anuncian su micrófono: se pide esa entrada a mano", O.entrada_sin_anunciar(foto_audio()) == "clavija")
es("sin audífonos, con el micrófono anunciado o con otra entrada: elige el sistema",
   not O.entrada_sin_anunciar(foto_audio(audifonos="no")) and not O.entrada_sin_anunciar(foto_audio(mic="yes"))
   and not O.entrada_sin_anunciar(foto_audio(otra=True)) and not O.entrada_sin_anunciar([]))
sin_anunciar = O.entrada_sin_anunciar
O.entrada_sin_anunciar = lambda foto=None: "clavija"
(T / "callado.raw").write_bytes(silencio(8.0))
pw_record_falso(f'echo "$*" > "{T}/args"; cat "{T}/callado.raw"\n')
try:
    O.grabar(threading.Event(), O.Detector())
    es("audífonos sin voz: dice que quizá no traen micrófono", False)
except O.SinMicrofono as ex:
    es("audífonos sin voz: dice que quizá no traen micrófono",
       "audífonos" in str(ex) and "--target clavija" in (T / "args").read_text())
O.entrada_sin_anunciar = sin_anunciar
pw_record_falso("exit 1\n")                        # sin entrada disponible, falla al abrir
try:
    O.grabar(threading.Event(), O.Detector())
    es("sin micrófono, grabar lo dice", False)
except O.SinMicrofono as ex:
    es("sin micrófono, grabar lo dice", "micrófono disponible" in str(ex))
s = S.Servicio()
s.oido = type("OidoListo", (), {"motor": "falso", "siempre": False, "listo": lambda self: (True, ""), "calentar": lambda self: None, "rapido": lambda self: False})()
s.tecla("abajo", "orden")
s.trabajo.join(timeout=5)
es("sin micrófono, la tarjeta lo dice y no «No escuché nada»",
   s.estado["estado"] == "reposo" and "micrófono disponible" in s.estado["aviso"])
s.publicar(estado="reposo", aviso="")
s.aj["palabra"] = {"activa": True, "pausas": []}
S.ESPERA_MICROFONO, abiertos = 0.2, []
abrir_real = O.abrir_microfono
O.abrir_microfono = lambda que="", destino=None, uso="": abiertos.append(que) or abrir_real(que, destino, uso)
avisos_mic, publicar_real = [], s.publicar
s.publicar = lambda **c: (avisos_mic.append(c["aviso"]) if c.get("aviso") else None, publicar_real(**c))
s.vigilar()
time.sleep(1.2)
s.parar_vigilia.set()
s.vigilia.join(timeout=5)
es("la palabra clave sin micrófono: avisa una vez y lo sigue intentando",
   len(abiertos) >= 3 and len(avisos_mic) == 1 and "micrófono disponible" in avisos_mic[0])
O.abrir_microfono = abrir_real
os.environ["PATH"] = ENV["PATH"]

# ── La voz suena y los medios se pausan (13 §10.2 y §10.4) ────────────────────────────────
from aunori import sonando as M, voz as V   # noqa: E402

(T / "bin" / "piper-tts").write_text("#!/bin/sh\ncat >/dev/null; printf 'PCM-DE-PRUEBA'\n")
(T / "bin" / "piper-tts").chmod(0o755)
# Como el real: sin --raw no reconoce el formato y falla
(T / "bin" / "pw-play").write_text(f'#!/bin/sh\ncase "$*" in *--raw*) cat > "{T}/sono";; *) exit 1;; esac\n')
(T / "bin" / "pw-play").chmod(0o755)
os.environ["PATH"] = f"{T / 'bin'}:{ENV['PATH']}"
buscar_real, V.buscar = V.buscar, lambda v: {"ruta": "x.onnx", "frecuencia": 22050}
v = V.Voz({"voz": {"motor": "piper", "voz": "x"}})
v.hablar("Hola", threading.Event())
es("la voz llega a pw-play en un formato que suena", (T / "sono").is_file() and (T / "sono").read_text() == "PCM-DE-PRUEBA")
V.buscar = buscar_real
# Una voz nueva con sonidos de dos letras: el piper viejo se cae con ellos, así que va con una copia de su ficha sin ellos
nueva = T / "voz-nueva/es_XX-nueva.onnx"
nueva.parent.mkdir(parents=True, exist_ok=True)
nueva.write_bytes(b"x")
Path(f"{nueva}.json").write_text(json.dumps({"phoneme_id_map": {"a": [1], "aɪ": [2]}}), encoding="utf-8")
ordenes = []
for version in ("1.2.0", "1.3.0"):
    (T / "bin" / "piper-tts").write_text(f"#!/bin/sh\necho {version}\n")
    V._piper_viejo.cache_clear()
    ordenes.append(V._orden_piper(V._info(nueva, "propia")))
es("una voz nueva suena también con un piper viejo; con uno nuevo va tal cual", ordenes[1] == ["piper-tts", "-q", "-m", str(nueva)] and ordenes[0][:4] == ordenes[1]
   and ordenes[0][4] == "-c" and json.loads(Path(ordenes[0][5]).read_text(encoding="utf-8"))["phoneme_id_map"] == {"a": [1]})
shutil.rmtree(nueva.parent)
os.environ["PATH"] = ENV["PATH"]

medios = {"video": "Playing", "musica": "Paused"}
mandos = []


def playerctl_falso(*a):
    if a[0] == "-a":
        return "".join(f"{q}\t{e}\n" for q, e in medios.items())
    mandos.append(a[1:])
    medios[a[1]] = {"pause": "Paused", "play": "Playing"}[a[2]]
    return ""


M._playerctl, playerctl_real = playerctl_falso, M._playerctl


class OidoDeMedios:
    motor, siempre = "falso", False
    listo = lambda self: (True, "")
    calentar = cerrar = cuidar = rapido = lambda self: None

    def transcribir(self, wav, vocab="", corto=False):
        vistos.append(("transcribe", medios["video"]))
        return "qué hora es en Tokio"




def con_medios(voz_activa, pausar=True, audio=None):
    s = S.Servicio(fuente_audio=lambda: Fuente(audio if audio is not None else silencio(0.4) + voz(1.0)))
    s.oido, s.voz = OidoDeMedios(), VozFalsa(voz_activa)
    s.voz.dijo = lambda texto: vistos.append(("habla", medios["video"]))
    s.aj["oido"] = {**(s.aj.get("oido") or {}), "pausar_medios": pausar}
    vistos.clear(); mandos.clear(); medios.update(video="Playing", musica="Paused")
    s.tecla("abajo", "orden")
    s.trabajo.join(timeout=15)
    return s


vistos = []
s = con_medios(True)
es("con voz: el video espera pausado hasta que termina de hablar y luego sigue",
   vistos == [("transcribe", "Paused"), ("habla", "Paused")] and medios["video"] == "Playing")
es("lo que ya estaba en pausa no se toca", all(m[0] == "video" for m in mandos) and medios["musica"] == "Paused")
con_medios(False)
es("sin voz: el video sigue en cuanto deja de escuchar", vistos == [("transcribe", "Playing")] and medios["video"] == "Playing")
con_medios(True, audio=silencio(7))
es("si nadie habló, el video también sigue", not vistos and medios["video"] == "Playing")
con_medios(True, pausar=False)
es("con el ajuste apagado no toca los medios", not mandos)
s.pausados = M.pausar()
antes = medios["video"]
s._antes_de_hacer({"tipo": "aunori", "argv": ["sonido", "vol", "50"]})
con_vol = medios["video"]
s._antes_de_hacer({"tipo": "aunori", "argv": ["sonido", "medios", "alternar"]})
medios["video"] = "Paused"                          # lo que haría la orden «pausa el video»
s._seguir_medios()
es("una orden sobre los medios los encuentra como estaban, y su resultado se respeta",
   antes == con_vol == "Paused" and ("video", "play") in mandos and medios["video"] == "Paused")
M._playerctl = playerctl_real

# ── Frases fantasma y vocabulario ────────────────────────────────────────────────────────
es("las frases fantasma de Whisper se descartan",
   O.es_fantasma("Gracias por ver el video.") and O.es_fantasma("¡Gracias!") and O.es_fantasma(" . "))
es("una frase real no es fantasma", not O.es_fantasma("Gracias, sube el volumen"))
es("las fantasmas propias se suman", O.es_fantasma("Hola hola", ["hola hola"]) and not O.es_fantasma("Hola hola"))
es("se quitan las marcas [Música] y [BLANK_AUDIO]", O.limpiar("[Música] Baja el brillo\n [BLANK_AUDIO]") == "Baja el brillo")
vb = O.vocabulario("Jarvis", ["Quickshell"])
es("el vocabulario lleva Aunori, el nombre, palabras de órdenes y las propias",
   vb.startswith("Aunori, Jarvis. Abre la carpeta") and "Quickshell" in vb)

# ── Dictado ──────────────────────────────────────────────────────────────────────────────
es("dictado: los signos hablados", D.procesar("hola coma qué tal punto", False) == [("texto", "hola, qué tal.")])
es("dictado: abre y cierra signo de pregunta",
   D.procesar("abre signo de pregunta vienes mañana cierra signo de pregunta punto", False) == [("texto", "¿vienes mañana?")])
es("dictado: «nueva línea» es Enter fuera de una terminal",
   D.procesar("primera nueva línea segunda", False) == [("texto", "primera"), ("enter", ""), ("texto", "segunda")])
es("dictado: en una terminal nunca hay Enter", ("enter", "") not in D.procesar("ls nueva línea rm -rf", True))
es("dictado: «borra la última frase»", D.procesar("Borra la última frase.", False) == [("borrar", "")])
es("dictado: con los signos apagados se escriben las palabras", D.procesar("hola coma qué tal", False, signos=False)
   == [("texto", "hola coma qué tal")])
es("dictado: reconoce terminales, y la lista es configurable",
   D.es_terminal("kitty") and D.es_terminal("com.mitchellh.ghostty") and not D.es_terminal("firefox")
   and D.es_terminal("mi-term", ["mi-term"]) and not D.es_terminal("kitty", ["mi-term"]))
es("dictado: en las pruebas no escribe en ninguna ventana", D.Escritor({"address": "0x1", "class": "kate"}).escribir("hola")[0] is False)


# ── El servicio, con un oído falso ───────────────────────────────────────────────────────






hechos = []
A.hacer = lambda paso: hechos.append(paso["orden"]) or {"ok": True, "mensaje": "hecho", "datos": {}}

s = servicio(silencio(0.4) + voz(1.0))
r = s.tecla("abajo", "orden")
esperar(s)
e = json.loads(S.ruta_estado().read_text(encoding="utf-8"))
es("tecla → escucha → transcribe → atiende → respuesta",
   r["ok"] and s.estado["estado"] == "respuesta" and s.estado["texto"] == "qué hora es en Tokio" and s.estado["decir"] == "Son las diez.")
es("el modelo se carga mientras se habla, y lleva el vocabulario", s.oido.calentado and s.oido.vocab.startswith("Aunori"))
es("el audio no se guarda", not list(S.carpeta().glob("*.wav")))
es("estado.json: lo que ve el shell, solo para la persona",
   e["estado"] == "respuesta" and e["decir"] == "Son las diez." and stat.S_IMODE(S.ruta_estado().stat().st_mode) == 0o600)

s = servicio(silencio(7))
s.tecla("abajo", "orden")
esperar(s)
es("si nadie habló, lo dice y no transcribe", s.estado["aviso"] == "No escuché nada." and s.oido.segundos < 0)

s = servicio(silencio(0.4) + voz(1.0), texto="")
s.tecla("abajo", "orden")
esperar(s)
es("si Whisper no entendió (o fue una fantasma), lo dice", s.estado["aviso"] == "No entendí lo que dijiste.")

s = servicio(silencio(30), real=True)
s.tecla("abajo", "orden")
time.sleep(0.5)
t0 = time.monotonic()
s.cancelar()
esperar(s, limite=3)
es("Esc cancela la escucha al momento, sin transcribir",
   s.estado["estado"] == "reposo" and time.monotonic() - t0 < 1 and s.oido.segundos < 0 and not s.estado["aviso"])

s = servicio(silencio(0.3) + voz(20), real=True)
s.tecla("abajo", "orden")
time.sleep(0.05)
s.tecla("arriba", "orden")
time.sleep(1.2)
s.tecla("abajo", "orden")
esperar(s)
es("un toque escucha; otro toque termina aunque siga hablando", s.estado["estado"] == "respuesta" and 1.0 < s.oido.segundos < 2.0)

ajustes(oido={"pausa_mantener": 1.5})
con_pausa = silencio(0.3) + voz(0.6) + silencio(1.1) + voz(0.6)
s = servicio(con_pausa, real=True)
s.tecla("abajo", "orden")
time.sleep(0.05)
s.tecla("arriba", "orden")
esperar(s)
es("con un toque, la pausa corta", 1.2 < s.oido.segundos < 2.2)
s = servicio(con_pausa, real=True)
s.tecla("abajo", "orden")
esperar(s, limite=10)
es("mantenida, una pausa normal no corta; y si el soltar no llega, termina con la pausa larga",
   s.estado["estado"] == "respuesta" and 2.9 < s.oido.segundos < 4.5)
s = servicio(con_pausa, real=True)
s.tecla("abajo", "orden")
time.sleep(1.2)
s.tecla("arriba", "orden")
esperar(s)
es("mantenida, al soltar termina", 1.0 < s.oido.segundos < 1.6)
ajustes()

s = servicio(silencio(0.4) + voz(1.0), texto="vacía la papelera")
s.tecla("abajo", "orden")
esperar(s, ("confirmando",))
pend = list(s.estado["pendiente"])
r = s.tecla("abajo", "orden")
s.confirmar(False)
esperar(s)
es("lo que no se puede deshacer espera Enter o Esc, y la tecla no lo salta",
   pend == ["aunori alm limpiar papelera — no se puede deshacer"] and r.get("mensaje") == "confirmando")
es("con Esc no se hace nada", not hechos and s.estado["decir"] == "No hice nada.")
s = servicio(silencio(0.4) + voz(1.0), texto="vacía la papelera")
s.tecla("abajo", "orden")
esperar(s, ("confirmando",))
s.confirmar(True)
esperar(s)
es("con Enter se hace", hechos == ["aunori alm limpiar papelera"])

# ── Sigue la conversación (13 §10.2) ─────────────────────────────────────────────────────


def conversar(audios, textos, seguir=2, orden=None):
    """Cada vez que se abre el micrófono suena el siguiente audio; después, silencio."""
    pistas, estados = list(audios), []
    s = S.Servicio(fuente_audio=lambda: (abiertos.append(1), Fuente(pistas.pop(0) if pistas else silencio(0.1)))[1])
    s.oido = OidoVarios(textos)
    s.aj["oido"] = {**(s.aj.get("oido") or {}), "seguir": seguir}
    publicar = s.publicar
    s.publicar = lambda **c: (publicar(**c), estados.append((s.estado["estado"], s.estado["sigue"], s.estado["decir"])) if "estado" in c else None)[0]
    abiertos.clear()
    orden(s) if orden else s.tecla("abajo", "orden")
    esperar(s)
    return s, estados


abiertos, habla = [], silencio(0.4) + voz(0.8)
s, est = conversar([habla, habla], ["qué hora es en Tokio", "qué hora es en Tokio"])
es("tras responder sigue escuchando: otra frase continúa, y el silencio termina sin avisos",
   len(abiertos) == 3 and [e[0] for e in est].count("pensando") == 2 and s.estado["estado"] == "respuesta" and not s.estado["aviso"])
es("mientras espera, la respuesta sigue a la vista", ("escuchando", True, "Son las diez.") in est and s.estado["sigue"] is False)
s, est = conversar([habla, habla, habla], ["qué hora es en Tokio", "Eso es todo, gracias.", "qué hora es en Tokio"])
es("al despedirse termina, sin IA", len(abiertos) == 2 and s.estado["decir"] == "Aquí estoy cuando me necesites." and not s.estado["cerebro"])
s, est = conversar([habla], ["qué hora es en Tokio"], seguir=0)
es("con «seguir» en 0, una frase y ya", len(abiertos) == 1)
s, est = conversar([habla] * 40, ["qué hora es en Tokio"] * 40, seguir=1)
es("nunca más de 20 frases seguidas sin tecla ni nombre", len(abiertos) == S.VUELTAS + 1)
s, est = conversar([], [], orden=lambda s: s.orden(["frase", "qué hora es en Tokio"]))
es("si se le escribió, no abre el micrófono", not abiertos and s.estado["decir"] == "Son las diez.")
s = S.Servicio(fuente_audio=lambda: Fuente(silencio(30), real=True))
s.oido, s.aj["oido"] = OidoVarios([]), {**(s.aj.get("oido") or {}), "seguir": 1.0}
s.publicar(texto="antes", decir="La respuesta.")
s.empezar(lambda: s._oir("orden", sigue=1.0))
time.sleep(0.5)
s.tecla("abajo", "orden"); time.sleep(0.05); s.tecla("arriba", "orden")
time.sleep(1.0)
es("la tecla mientras espera es un toque normal: escucha con toda la espera", s.estado["estado"] == "escuchando")
s.cancelar()
esperar(s, limite=3)
es("Esc la termina", s.estado["estado"] == "reposo" and not s.estado["aviso"])
A_hacer, A.hacer = A.hacer, lambda paso: {"ok": True, "mensaje": "hecho", "datos": {}}
s = S.Servicio()
s.aj["oido"] = {**(s.aj.get("oido") or {}), "seguir": 8}
es("tras una orden corta espera la mitad", s._atender("baja el brillo") == 4)
atender_real = A.atender
A.atender = lambda t, confirmar=None, sigue=None: {"ok": True, "decir": "Listo.", "pasos": [{"tipo": "aunori", "orden": "x", "argv": ["sonido", "medios", "alternar"], "hecho": {"ok": True}}]}
es("tras una orden sobre los medios no sigue: la persona quiere su música", s._atender("pon la música") == 0)
A.atender, A.hacer = atender_real, A_hacer

# ── La voz natural y el nombre aprendido, con un proceso falso (13 §10.4 y §10.5) ─────────
from aunori import natural as N, palabra as P, pronunciar as PR, voz as V  # noqa: E402

es("los signos que no se dicen no llegan a la voz", PR.para_voz("En «Ajustes › Permisos › Audio», ¡listo! 🎵 → ya") == "En Ajustes, Permisos, Audio, ¡listo!, ya"
   or print(repr(PR.para_voz("En «Ajustes › Permisos › Audio», ¡listo! 🎵 → ya"))))
es("los números van en letras: miles, decimales, horas y unidades", [PR.para_voz(x) for x in (
    "Quedan 595,3 GB.", "Son 1.250 pesos.", "Son las 16:45 y mañana a la 1:20.", "Va al 7 %.", "Hay 21000 y 2.000.000.", "Abrí CONTEXTO Aunori.md")]
   == ["Quedan quinientos noventa y cinco coma tres gigas.", "Son mil doscientos cincuenta pesos.",
       "Son las dieciséis cuarenta y cinco y mañana a la una y veinte.", "Va al siete por ciento.",
       "Hay veintiún mil y dos millones.", "Abrí Contexto Aunori"])
es("todos los números hasta 9999 se escriben sin repetirse", len({PR.en_letras(n) for n in range(10000)}) == 10000)

falso = T / "trabajador_falso.py"
falso.write_text('''
import base64, json, sys, time
papel = sys.argv[-2]
o = sys.stdout.buffer
def di(d, b=b""): o.write((json.dumps(d) + "\\n").encode() + b); o.flush()
di({"listo": True})
for linea in sys.stdin:
    p = json.loads(linea)
    if papel == "voz":
        if p.get("parar"): continue
        open(sys.argv[0] + ".pedido", "w").write(linea)
        for f in p["texto"].split("#"):
            b = ("<" + f + ">").encode(); di({"pcm": len(b)}, b); time.sleep(0.05)
        di({"fin": True, **({"error": "se rompió"} if "rompe" in p["texto"] else {})})
    elif "rasgos" in p: di({"rasgos": [[len(base64.b64decode(p["rasgos"]))]]})
    else: di({"distancias": [abs(r[0][0] - len(base64.b64decode(p["comparar"]))) / 32000 for r in p["con"]]})
''', encoding="utf-8")
N.python().parent.mkdir(parents=True)
N.python().write_text(f'#!/bin/sh\nshift 3\nexec {sys.executable} -I "{falso}" "$@"\n')
N.python().chmod(0o755)
es("sin bajar el modelo, la voz natural no está", not N.hay_voz() and "natural-F2" in V.por_bajar() and not V.Voz({"voz": {"motor": "natural", "voz": "natural-F2"}}).activa())
for f in ("voz/onnx/vector_estimator.onnx", "voz/voice_styles/F2.json", *(f"nombre/{x}" for x in N.RASGOS)):
    (N.carpeta() / f).parent.mkdir(parents=True, exist_ok=True)
    (N.carpeta() / f).write_text("x")
(T / "bin2").mkdir()
(T / "bin2/pw-play").write_text(f'#!/bin/sh\necho "$@" > "{T}/play-args"\nexec cat > "{T}/natural"\n')
(T / "bin2/pw-play").chmod(0o755)
os.environ["PATH"] = f"{T}/bin2:{ENV['PATH']}"
v = V.Voz({"voz": {"motor": "natural", "voz": "natural-F2", "velocidad": 1.25}})
bien_dicho = v.activa() and v.hablar("Uno.#Dos.", threading.Event())
pedido = json.loads(Path(str(falso) + ".pedido").read_text())
es("la voz natural suena frase por frase, en crudo y con su timbre y velocidad",
   bien_dicho and (T / "natural").read_text() == "<Uno.><Dos.>" and "--raw" in (T / "play-args").read_text()
   and pedido["voz"] == "F2" and pedido["velocidad"] == 1.25 and pedido["idioma"] == "es")
par = threading.Event()
threading.Timer(0.2, par.set).start()
t0 = time.monotonic()
cortada = v.hablar("a#" * 100, par)
es("callarla corta al momento, y la siguiente frase sale entera", not cortada and time.monotonic() - t0 < 0.6
   and v.hablar("Sigo.", threading.Event()) and (T / "natural").read_text() == "<Sigo.>")
es("si el motor falla, lo dice y se recupera", not v.hablar("rompe", threading.Event()) and "se rompió" in v.error
   and v.hablar("Bien.", threading.Event()) and not v.error)
os.environ["PATH"] = ENV["PATH"]


def aprender(audio):
    P.olvidar()
    s = S.Servicio(fuente_audio=lambda: Fuente(audio, fin=False))
    s.oido = OidoFalso("")
    r = s.orden(["aprender"])
    esperar(s)
    return s, r


di = silencio(0.8) + voz(0.35)
s, r = aprender(di * 3 + silencio(0.8) + voz(2.4) + di + silencio(0.8) + voz(1.6) + di + silencio(2))
guardado = json.loads(P.archivo().read_text(encoding="utf-8")) if P.archivo().is_file() else {}
es("aprender el nombre: 5 muestras; una frase larga o una distinta no cuentan",
   r["ok"] and len(guardado.get("muestras", [])) == 5 and guardado["palabra"] == "asistente" and s.estado["estado"] == "respuesta"
   and max(m[0][0] for m in guardado["muestras"]) < 1.3 * 2 * F)
es("solo para la persona, y sin audio", stat.S_IMODE(P.archivo().stat().st_mode) == 0o600 and P.archivo().stat().st_size < 4000)
es("cambiar el nombre deja sin efecto lo aprendido", P.aprendido({"nombre": "Asistente"}) and P.aprendido({"nombre": "Viernes"}) is None)
# el modelo grande (más de 1 GB) solo se queda en memoria si hace falta para reconocer el nombre, o si se pidió
carga = []
sv = type("Sv", (), {"aj": {"oido": {"cargado": "al usar"}}, "oido": type("O", (), {"siempre": False})(), "calentar_oido": lambda self: carga.append(1)})()
def a_mano(activa, sabe, cargado="al usar"):
    sv.aj["oido"]["cargado"] = cargado
    S.Servicio._oido_a_mano(sv, activa, sabe)
    time.sleep(0.05)
    return sv.oido.siempre
es("con el nombre aprendido el modelo grande se suelta; sin él, o si se pide, se queda",
   [a_mano(True, {"muestras": [1]}), a_mano(True, None), a_mano(True, {"muestras": [1]}), a_mano(False, None), a_mano(False, None, "siempre")] == [False, True, False, False, True])
es("y se carga solo al empezar a hacer falta", len(carga) == 2)
s, r = aprender(di * 2 + silencio(2))
es("si faltan muestras no guarda nada, y lo dice", not P.archivo().exists() and "no guardé nada" in s.estado["aviso"])
s = S.Servicio(fuente_audio=lambda: Fuente(silencio(30), real=True))
s.orden(["aprender"]); time.sleep(0.6)
en = s.estado["estado"], s.estado["decir"], s.estado["de"]
s.cancelar(); esperar(s, limite=3)
es("la tarjeta dice qué hacer, y Esc lo cancela", en == ("aprendiendo", "Di «Asistente» con tu voz normal.", 5) and s.estado["estado"] == "reposo")

s = S.Servicio()
trozo = silencio(0.5) + voz(0.4) + silencio(0.6)
def nombre(cerca, textos, t=trozo, habla=0.4):
    s.oido = OidoVarios(list(textos))
    antes = len(s.oido.textos)
    N.distancias, real = (lambda pcm, m: [cerca] * 5), N.distancias
    try:
        return s._es_nombre(t, habla, {"muestras": [1] * 5, "dura": 0.5}), antes - len(s.oido.textos)
    finally:
        N.distancias = real
es("suena igual: despierta sin Whisper; distinto: se descarta sin Whisper", nombre(0.05, ["x"]) == ("nombre", 0) and nombre(0.5, ["x"]) == ("", 0)
   and nombre(0.05, [], habla=1.4) == ("sigue", 0))
es("a medias: Whisper desempata", nombre(0.15, ["Hogues, Asistente"]) == ("nombre", 1) and nombre(0.15, ["Existente ya"]) == ("", 1))
es("la sensibilidad mueve el límite", P.parecido([0.12] * 5, {"palabra": {"sensibilidad": "alta"}}) == "sí"
   and P.parecido([0.12] * 5, {}) == "quizá" and P.parecido([0.15] * 5, {"palabra": {"sensibilidad": "baja"}}) == "no")
bt = P.microfono_bluetooth
P.microfono_bluetooth = lambda: False
sin_bt = P.pausas({}, True)
P.microfono_bluetooth = lambda: True
es("con el nombre aprendido escucha aunque suene algo, salvo con micrófono Bluetooth", sin_bt == ["ahorro", "bluetooth"] and "medios" in P.pausas({}, True)
   and "medios" in P.pausas({}, False))
nada = {"medios": lambda: False, "ahorro": lambda: False}
es("con micrófono Bluetooth no escucha aunque nada suene: abrirlo pone los audífonos en modo llamada", P.pausada({}, {**P.COMPROBAR, **nada}) == "bluetooth"
   and P.pausada({}, {**P.COMPROBAR, **nada}, con_nombre=True) == "bluetooth")
es("quien quite «bluetooth» de las pausas sí la tiene", P.pausada({"palabra": {"pausas": ["ahorro"]}}, {**P.COMPROBAR, **nada}) == "")
P.microfono_bluetooth = lambda: False
es("con otro micrófono, escucha", P.pausada({}, {**P.COMPROBAR, **nada}) == "")
suena = lambda oreja: {"medios": lambda: True, "ahorro": lambda: False, "bluetooth": lambda: False, "audifonos": lambda: oreja}  # noqa: E731
cm = lambda v: {"palabra": {"con_musica": v}}  # noqa: E731
es("con música: por audífonos sigue oyendo su nombre; por la bocina, no", P.pausada({}, suena(True)) == "" and P.pausada({}, suena(False)) == "medios")
es("«siempre» y «no» se respetan", P.pausada(cm("siempre"), suena(False)) == "" and P.pausada(cm("no"), suena(True)) == "medios")
es("con audífonos, lo demás sigue pausando", P.pausada({}, {**suena(True), "ahorro": lambda: True}) == "ahorro"
   and P.pausada({}, {**suena(True), "bluetooth": lambda: True}) == "bluetooth")
# el ahorro cuida la batería: enchufada, no hay nada que cuidar y su nombre se sigue escuchando
import subprocess as _sp  # noqa: E402
_con, _run = O.con_corriente, _sp.run
POR_BUS = '{"type":"s","data":"power-saver"}\n{"type":"aa{sv}","data":[{"Profile":{"type":"s","data":"power-saver"}},{"Profile":{"type":"s","data":"balanced"}}]}\n'
_sp.run = lambda a, **k: _sp.CompletedProcess(a, 0, POR_BUS if a[0] == "busctl" else "", "")
O.con_corriente = lambda: True
enchufada = P.ahorrando()
O.con_corriente = lambda: False
con_bateria = P.ahorrando()
por_bus = P.base.perfiles_energia()
_sp.run = lambda a, **k: _sp.CompletedProcess(a, 0, "" if a[0] == "busctl" else "  performance:\n    CpuDriver:\tx\n* power-saver:\n", "")
por_orden = P.base.perfiles_energia()             # un servicio más viejo, sin ese nombre en el bus
O.con_corriente, _sp.run = _con, _run
es("el perfil se lee del bus y, si no está ahí, de su orden", (por_bus, por_orden) == (("power-saver", ["power-saver", "balanced"]), ("power-saver", ["performance", "power-saver"])))
es("en ahorro escucha su nombre si está enchufada, y con batería no", (enchufada, con_bateria) == (False, True))
s = S.Servicio()
dichos = []
_pub = s.publicar
s.publicar = lambda **c: (_pub(**c), dichos.append(c.get("aviso")) if c.get("aviso") else None)[0]
for x in ("", "medios", "", "ahorro", "ahorro", "", "ahorro"):
    s._en_pausa(x)
es("al dejar de escuchar su nombre dice por qué, una vez por causa, y la música no molesta", dichos == [P.motivo("ahorro")] and s.estado["motivo"] == P.motivo("ahorro") != "")
s._en_pausa("")
es("al volver a escuchar, el motivo se quita", s.estado["pausa"] == s.estado["motivo"] == "")
s.publicar(estado="escuchando")
s._en_pausa("bluetooth")
es("una escucha que ya empezó no se tapa con el aviso", s.estado["estado"] == "escuchando" and len(dichos) == 1 and s.estado["motivo"] != "")
# el reconocedor no arranca (una actualización dejó a PyTorch sin una biblioteca): lo dice, no despierta y se recupera solo
import io as _io  # noqa: E402
t_o = O.Transcriptor({"oido": {"motor": "openai-whisper", "aceleracion": "cuda"}})
t_o.motor = t_o.elegido = "openai-whisper"   # como si estuviera instalado, lo esté o no en este equipo
bueno = O.Transcriptor._TRABAJADOR
O.Transcriptor._TRABAJADOR = "raise ImportError('libx.so.9: cannot open shared object file: No such file')"
_err, sys.stderr = sys.stderr, _io.StringIO()
t_o.calentar(); t_o.calentar()
quejas, sys.stderr = sys.stderr.getvalue(), _err
es("si el reconocedor no arranca, dice qué falta, y lo anota una vez", "libx.so.9" in t_o.falla and len(t_o.falla) < 40 and quejas.count("\n") == 1)
es("y no le echa la culpa a la gráfica", not t_o._sin_cuda)
s = S.Servicio()
s.oido, dichos = t_o, []
_pub2 = s.publicar
s.publicar = lambda **c: (_pub2(**c), dichos.append(c.get("aviso")) if c.get("aviso") else None)[0]
cada, S.ESPERA_OIDO = S.ESPERA_OIDO, 0
probado = [0.0]
s._en_pausa(s._sin_oido(probado)); s._en_pausa(s._sin_oido(probado))
es("lo dice en la tarjeta una vez, y no escucha su nombre", s.estado["pausa"] == "oido" and "libx.so.9" in s.estado["motivo"] and dichos == [s.estado["motivo"]])
O.Transcriptor._TRABAJADOR = "import sys; print('listo', flush=True); sys.stdin.read()"
s._en_pausa(s._sin_oido(probado))
es("arreglado el sistema, se recupera sola y lo avisa", s.estado["pausa"] == s.estado["motivo"] == t_o.falla == "" and len(dichos) == 2 and t_o._vivo())
t_o.cerrar()
O.Transcriptor._TRABAJADOR, S.ESPERA_OIDO = bueno, cada
# un micrófono con desfase constante (el interno de una laptop): el fondo es el ruido, no el desfase
import array  # noqa: E402


def _con_desfase(pcm, d=1040):
    a = array.array("h", pcm)
    return array.array("h", [max(-32768, min(32767, x + d)) for x in a]).tobytes()


def _oye_con(d):
    det, n = O.Detector(), 0
    ruido = array.array("h", [(80 if (i // 7) % 2 else -80) for i in range(int(F * 1.0))]).tobytes()
    bajita = array.array("h", [int(x * 0.3) for x in array.array("h", voz(1.0))]).tobytes()
    todo = _con_desfase(ruido + bajita, d)
    for i in range(0, len(todo) - O.BYTES_CUADRO, O.BYTES_CUADRO):
        det.cuadro(todo[i:i + O.BYTES_CUADRO])
        n += 1
        if det.hablo:
            break
    return det.hablo, n


es("con un micrófono con desfase oye igual de bien, y en el mismo momento", _oye_con(0) == _oye_con(1040) and _oye_con(0)[0])
from aunori import sonando as SO  # noqa: E402
sal = lambda v, mute=False: [{"name": "a", "mute": mute, "volume": {"front-left": {"value": v}, "front-right": {"value": v}}}, {"name": "b", "mute": False, "volume": {"mono": {"value": 65536}}}]  # noqa: E731
es("sabe si no se va a oír: en 0 o silenciada; bajito sí se oye, y si no se sabe no lo dice", SO.muda(sal(0), "a") and SO.muda(sal(40000, True), "a")
   and not SO.muda(sal(6000), "a") and not SO.muda(sal(0), "b") and not SO.muda([], "a") and not SO.muda([{"name": "a"}], "a"))
es("Ajustes dice lo que pasa de verdad", (P.con_musica({}), P.con_musica({}, True), P.con_musica(cm("no"))) == ("audifonos", "siempre", "no"))


def salida(nombre, tipo="", forma=None, estado="RUNNING", api="alsa", mute=False):
    return {"name": nombre, "description": nombre, "state": estado, "mute": mute, "active_port": "p" if tipo else None,
            "ports": [{"name": "p", "type": tipo}] if tipo else [], "properties": {"device.api": api, "device.form_factor": forma}}


BOC, JACK, TV = salida("Interno", "Speaker", "internal"), salida("Interno", "Headphones", "internal"), salida("Monitor", "HDMI", estado="IDLE")
es("reconoce los audífonos: con cable, USB y Bluetooth; una bocina, un monitor o una bocina Bluetooth no lo son",
   all(SO.con_audifonos([x]) for x in (JACK, salida("USB", "Headset"), salida("JBL", "Headphones", "headphone", api="bluez5"),
                                       salida("Diadema", "Analog", "headset"), salida("EarPods Estéreo", "Analog"), salida("Galaxy Buds")))
   and not any(SO.con_audifonos([x]) for x in (BOC, salida("Monitor", "HDMI"), salida("Flip", "Speaker", "portable", api="bluez5"), salida("USB Audio", "Analog"), salida("Coche", "", "car"))))
es("manda por dónde suena: si también sale por la bocina, no; un ecualizador de paso o una salida en silencio no cuentan",
   SO.con_audifonos([JACK, TV]) and not SO.con_audifonos([JACK, BOC]) and SO.con_audifonos([JACK, {**BOC, "mute": True}])
   and SO.con_audifonos([JACK, salida("Ecualizador", api=None)]) and not SO.con_audifonos([]))
es("si nada suena en este equipo, decide la salida elegida", SO.con_audifonos([{**JACK, "name": "a", "state": "IDLE"}, {**BOC, "state": "IDLE"}], "a")
   and not SO.con_audifonos([{**JACK, "name": "a", "state": "IDLE"}, {**BOC, "state": "IDLE"}], "Interno"))
P.microfono_bluetooth = bt
for p in (N.VOZ, N.NOMBRE):
    p.cerrar()

escritos = []


class EscritorFalso:
    def __init__(self, ventana, terminales=None, signos=True):
        self.ventana = ventana
        self.juego = False

    def escribir(self, texto):
        escritos.append((self.ventana.get("address"), texto))
        return True, ""


D.Escritor = EscritorFalso
D.ventana_activa = lambda: {"address": "0xabc", "class": "kate"}
s = servicio(silencio(0.4) + voz(1.0), texto="hola coma mundo")
s.tecla("abajo", "dictado")
esperar(s)
es("dictado: escribe en la ventana donde empezó, sin pasar por la IA",
   escritos == [("0xabc", "hola coma mundo")] and s.estado["modo"] == "dictado" and not s.estado["decir"])

dicho = T / "dicho.txt"
ajustes(voz={"motor": "comando", "comando": f"sh -c 'cat > \"{dicho}\"'"})
s = servicio(silencio(0.4) + voz(1.0))
s.tecla("abajo", "orden")
esperar(s)
time.sleep(0.2)
es("la respuesta se dice con la voz elegida (aquí, un comando propio)",
   s.estado["voz"] and dicho.exists() and dicho.read_text(encoding="utf-8") == "Son las diez.")
ajustes(voz={"motor": "comando", "comando": "sleep 20"})
s = servicio(silencio(30), real=True)
s.empezar(lambda: s._hablar("Un texto largo"))
esperar(s, ("hablando",))
t0 = time.monotonic()
s.tecla("abajo", "orden")
callo = s.estado["estado"] == "escuchando" or esperar(s, ("escuchando",), limite=2)
es("la tecla calla la voz y vuelve a escuchar", callo and time.monotonic() - t0 < 2.5)
s.cancelar()
esperar(s, limite=3)
ajustes(voz={"motor": "comando", "comando": "sh -c 'cat >/dev/null; exit 3'"})
s = servicio(silencio(0.4) + voz(1.0))
s.tecla("abajo", "orden")
esperar(s)
time.sleep(0.2)
es("si la voz falla, la tarjeta lo dice (no se queda muda sin avisar)", s.estado["aviso"].startswith("La voz no funcionó"))
ajustes()

# ── El servicio de verdad, por su socket ─────────────────────────────────────────────────
BIN = str(REPO / "motor/bin/aunori-asistente")


def asis(*a, timeout=20):
    r = subprocess.run([BIN, *a], env=ENV, capture_output=True, text=True, timeout=timeout)
    return r


proc = subprocess.Popen([BIN, "servicio"], env=ENV, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
fin = time.monotonic() + 8
while not S.ruta_socket().exists() and time.monotonic() < fin:
    time.sleep(0.05)
r = asis("estado", "--json")
d = json.loads(r.stdout or "{}")
es("el servicio responde por su socket", d.get("ok") and d.get("estado") == "reposo" and d.get("nombre") == "Asistente")
es("el socket es solo de la persona", S.ruta_socket().exists() and stat.S_IMODE(S.ruta_socket().stat().st_mode) == 0o600)
r = asis("confirmar", "si", "--json")
es("confirmar sin nada pendiente no hace nada", json.loads(r.stdout or "{}").get("ok") is False)
proc.send_signal(signal.SIGTERM)
try:
    proc.wait(timeout=5)
    cerro = True
except subprocess.TimeoutExpired:
    proc.kill()
    cerro = False
e = json.loads(S.ruta_estado().read_text(encoding="utf-8"))
es("al detenerlo (SIGTERM) cierra en orden: sin socket y «apagado»", cerro and not S.ruta_socket().exists() and e["estado"] == "apagado")
t0 = time.monotonic()
r = asis("tecla", "abajo", "--json")
d = json.loads(r.stdout or "{}")
es("sin servicio, la tecla lo dice al momento (en las pruebas no arranca la unidad real)",
   d.get("sin_servicio") and time.monotonic() - t0 < 3)

# ── La voz desde la orden ────────────────────────────────────────────────────────────────
r = asis("voces", "--json")
d = json.loads(r.stdout or "{}")
es("voces: lista las instaladas y las que se pueden bajar", d.get("ok") and isinstance(d.get("instaladas"), list)
   and isinstance(d.get("descargables"), list) and d["instaladas"] + d["descargables"])
r = asis("decir", "hola")
es("decir sin voz elegida: dice cómo elegirla", r.returncode == 1 and "aunori-asistente voces" in r.stderr)
asis("voces", "elegir", "ninguna")
aj = json.loads((personal / "ajustes.json").read_text(encoding="utf-8"))
es("elegir «ninguna» queda en la capa personal, sin tocar lo demás", aj["voz"]["motor"] == "ninguna" and aj["cerebros"] == ["simulado"])

# ── Opcional: la ida y vuelta real (piper → Whisper) ─────────────────────────────────────
if os.environ.get("AUNORI_PRUEBA_OIDO") == "1":
    from aunori import voz as V
    calidad = {"high": 0, "medium": 1, "low": 2, "x_low": 3}
    es_voces = sorted((v for v in V.voces() if v["idioma"].startswith("es")), key=lambda v: calidad.get(v["voz"].rsplit("-", 1)[-1], 9))
    sana = next((v["voz"] for v in es_voces if V.funciona(v["voz"])[0]), "")
    if sana and O.motor_disponible():
        wav = V.sintetizar_wav("Baja el brillo a la mitad.", sana, T / "frase.wav")
        r16 = T / "frase16.wav"
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(wav), "-ar", "16000", "-ac", "1", str(r16)], check=True)
        if (CACHE_REAL / "whisper").is_dir():   # el modelo de openai-whisper ya bajado: no otra vez (~460 MB)
            (T / "cache/whisper").symlink_to(CACHE_REAL / "whisper")
        r = asis("oir", str(r16), "--json", timeout=300)
        d = json.loads(r.stdout or "{}")
        print(f"  oído real ({d.get('motor')}, {d.get('segundos')} s): {d.get('texto')!r}")
        es("ida y vuelta real: Whisper entiende lo que dijo piper", "brillo" in (d.get("texto") or "").lower())
    else:
        print("  (sin voces de piper o sin Whisper: se omite la ida y vuelta real)")

terminar("voz")
