#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""F18, la conversación: cerrar es cerrar, adelantarse, cuándo habla y la IA que se queda abierta (13 §4.1, §10)."""

import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from falsos_voz import *  # noqa: E402, F401, F403 — antes que nada: prepara las carpetas de mentira

hechos = []
A.hacer = lambda paso: hechos.append(paso["orden"]) or {"ok": True, "mensaje": "hecho", "datos": {}}
atender_real = A.atender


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

# ── Cerrar es cerrar (13 §2, regla 10, y §10.2) ──────────────────────────────────────────
hechos.clear()
lento = threading.Event()


def atender_lento(t, confirmar=None, sigue=None):
    """Una IA que tarda: contesta cuando la prueba la suelta, y entonces querría hacer algo."""
    lento.wait(6)
    A._AHORA.frase, A._AHORA.sigue = t, sigue
    r = {"ok": True, "pasos": [{"orden": "x", "tipo": "aunori", "argv": ["x"], "prueba": {"ok": True}}], "avisos": [], "decir": "Tarde.", "tipo": "accion"}
    A._manos_hacer(r, False, confirmar)
    return r


def cerrar_en(estado, audio=silencio(0.3) + voz(0.6), orden=("terminar",), texto="qué hora es en Tokio", antes=None):
    """Llega a un estado, cierra, y dice si quedó en reposo al momento y si un toque enseguida escucha otra vez."""
    s = servicio(audio, texto=texto, real=True)
    if antes:
        antes(s)
    s.tecla("abajo", "orden"); s.tecla("arriba", "orden")
    llego = esperar(s, (estado,), limite=8) if estado in ("escuchando", "confirmando", "hablando") else \
        any(s.estado["estado"] == estado or time.sleep(0.02) for _ in range(300))
    t0 = time.monotonic()
    s.orden(list(orden))
    ya = s.estado["estado"] == "reposo" and time.monotonic() - t0 < 0.6 and not s.estado["decir"] and not s.estado["aviso"]
    r = s.tecla("abajo", "orden"); s.tecla("arriba", "orden")
    time.sleep(0.15)
    otra = r["ok"] and s.estado["estado"] == "escuchando"
    s.orden(["terminar"])
    time.sleep(0.1)
    return llego, ya, otra, s


def oido_lento(s):
    s.oido.transcribir = lambda wav, vocab="": (time.sleep(1.2), "qué hora es en Tokio")[1]


def con_voz(s):
    s.voz = VozFalsa(True)
    s.voz.hablar = lambda texto, parar, al_nivel=None: (parar.wait(5), True)[1]


es("cerrar mientras escucha: termina al momento, y se puede volver a llamar", cerrar_en("escuchando", voz(20))[:3] == (True, True, True))
es("cerrar mientras transcribe", cerrar_en("transcribiendo", antes=oido_lento)[:3] == (True, True, True))
es("cerrar mientras habla: se calla", cerrar_en("hablando", antes=con_voz)[:3] == (True, True, True))
v = cerrar_en("confirmando", texto="vacía la papelera")
es("cerrar mientras pide permiso es que no", v[:3] == (True, True, True) and not hechos)
A.atender = atender_lento
v = cerrar_en("pensando")
lento.set(); time.sleep(0.3)
es("cerrar mientras piensa: no hace lo que faltaba, ni lo dice", v[:3] == (True, True, True) and not hechos and v[3].estado["estado"] == "reposo")
lento.clear()
s = servicio(silencio(0.3) + voz(0.6), real=True)
s.tecla("abajo", "orden"); s.tecla("arriba", "orden")
[s.estado["estado"] == "pensando" or time.sleep(0.02) for _ in range(150)]
r = s.tecla("abajo", "orden"); s.tecla("arriba", "orden"); time.sleep(0.1)
es("la tecla mientras piensa deja esa pregunta y escucha otra", r["ok"] and s.estado["estado"] == "escuchando")
lento.set(); time.sleep(0.2)
es("la pregunta vieja no se cuela en la nueva", s.estado["estado"] in ("escuchando", "transcribiendo", "pensando") and s.estado["decir"] == "")
s.orden(["terminar"])
A.atender = atender_real
s, est = conversar([habla, habla], ["qué hora es en Tokio", "pinde la conversación"])
es("«termina la conversación», aunque el oído la escriba casi igual, termina", len(abiertos) == 2 and s.estado["callada"] is True)

# ── Mira la pantalla y avisa (13 §5.5) ───────────────────────────────────────────────────
dichos, estados = [], []


def atender_mirando(frase, **k):
    A.al_mirar("Mirando tu pantalla…", "Miro tu pantalla.")
    time.sleep(0.2)
    return {"ok": True, "tipo": "respuesta", "decir": "Falta el informe.", "pasos": [], "avisos": [], "cerebro": "simulado",
            "segundos": 0.2, "vio": "Vio tu pantalla", "vio_corto": "Vio tu pantalla", "modo": "sistema"}


A.atender = atender_mirando
s = servicio(silencio(0.2), texto="x")
s.voz = VozFalsa(True)
s.voz.hablar = lambda texto, parar, al_nivel=None: (time.sleep(0.3), dichos.append(texto), True)[2]
publica = s.publicar
s.publicar = lambda **c: (publica(**c), estados.append((s.estado["estado"], s.estado["mirando"])))[0]
s.orden(["frase", "mira mi escritorio"])
s.trabajo and s.trabajo.join(5)
es("al mirar lo dice en voz alta, y la respuesta espera a que termine", dichos == ["Miro tu pantalla.", "Falta el informe."])
es("mientras mira, la tarjeta lo dice; al contestar ya no", ("pensando", "Mirando tu pantalla…") in estados and s.estado["mirando"] == "")
es("con la respuesta queda dicho que la vio", s.estado["vio"] == "Vio tu pantalla")
dichos.clear()
os.environ["AUNORI_PRUEBA_JUGANDO"] = "1"
s.orden(["frase", "mira mi escritorio"])
s.trabajo and s.trabajo.join(5)
es("con un juego enfrente no lo dice en voz alta, pero sí se ve", "Miro tu pantalla." not in dichos and estados.count(("pensando", "Mirando tu pantalla…")) >= 2)
os.environ.pop("AUNORI_PRUEBA_JUGANDO")
A.atender = atender_real

# ── Se adelanta (13 §10.1) ───────────────────────────────────────────────────────────────
def cuanto(audio, texto, mantener=False):
    s = servicio(audio, texto=texto, real=True)
    s.oido.veces, uno = [], s.oido.transcribir
    s.oido.transcribir = lambda wav, vocab="": (uno(wav, vocab), s.oido.veces.append(s.oido.segundos))[0]
    t0 = time.monotonic()
    s.tecla("abajo", "orden")
    if not mantener:
        s.tecla("arriba", "orden")
    [s.estado["estado"] in ("pensando", "respuesta", "hablando") or time.sleep(0.02) for _ in range(400)]
    t = time.monotonic() - t0
    esperar(s)
    return t, s.oido.veces, s


corto = silencio(0.3) + voz(0.6)
t1, v1, _ = cuanto(corto, "qué hora es en Tokio")
t2, v2, _ = cuanto(corto, "baja el volumen")
es("transcribe una sola vez, sin esperar toda la pausa", len(v1) == 1 and v1[0] < 1.6)
es("una orden que ya se entiende completa no espera el resto de la pausa", t2 < t1 - 0.25)
t3, v3, _ = cuanto(silencio(0.3) + voz(0.6) + silencio(0.6) + voz(0.6), "qué hora es en Tokio")
es("si siguió hablando, lo adelantado no cuenta: transcribe todo", len(v3) == 2 and v3[1] > 2.4)
t4, v4, _ = cuanto(corto + silencio(0.7) + voz(0.6), "baja el volumen", mantener=True)
es("con la tecla mantenida no se adelanta a terminar", t4 > 2.8)

# ── Cuándo habla y cuándo no (13 §10.7) ──────────────────────────────────────────────────
def dice(r, jugando=False, ordenes=None):
    s = S.Servicio()
    s.voz = VozFalsa(True)
    s.voz.dicho = []
    s.voz.hablar = lambda texto, parar, al_nivel=None: (s.voz.dicho.append(texto), True)[1]
    if ordenes:
        s.aj["voz"] = {**(s.aj.get("voz") or {}), "ordenes": ordenes}
    s._jugando = lambda: jugando
    s.aj["oido"] = {**(s.aj.get("oido") or {}), "seguir": 8}
    A.atender = lambda t, confirmar=None, sigue=None: {"ok": True, "decir": "Texto.", "pasos": [], "tipo": "accion", **r}
    try:
        return s._atender("x"), bool(s.voz.dicho), s.estado["callada"]
    finally:
        A.atender = atender_real


paso = [{"tipo": "aunori", "orden": "x", "argv": ["pantalla", "brillo"], "hecho": {"ok": True}}]
musica = [{"tipo": "aunori", "orden": "x", "argv": ["musica", "volumen", "-20"], "hecho": {"ok": True}}]
es("una orden cumplida no se cuenta", dice({"pasos": paso})[1:] == (False, True))
es("salvo que se quiera oír, o que cuente algo que no se nota", dice({"pasos": paso}, ordenes="voz")[1] and dice({"pasos": paso, "hablar": True})[1])
es("si falla, o es una pregunta, lo dice", dice({"ok": False})[1] and dice({"tipo": "respuesta"})[1:] == (True, False))
es("en un juego: la orden, ni voz ni seguir escuchando", dice({"pasos": musica, "hablar": True}, jugando=True) == (0.0, False, True))
es("en un juego: si falla, tampoco habla; una pregunta sí se contesta, y ahí termina",
   dice({"ok": False}, jugando=True)[1] is False and dice({"tipo": "respuesta"}, jugando=True)[:2] == (0.0, True))
es("tras una orden sobre la música no sigue escuchando", dice({"pasos": musica})[0] == 0.0)
es("despedirse termina en silencio", dice({"tipo": "respuesta", "fin": True})[:2] == (0.0, False))

# ── La IA abierta entre preguntas, con programas falsos (13 §4.1) ────────────────────────
from aunori import cerebros as C  # noqa: E402

falsos = T / "falsos"
falsos.mkdir()
(falsos / "claude").write_text('''#!/usr/bin/env python3
import json, sys, time, os
if "--input-format" not in sys.argv:
    print(json.dumps({"result": "de una vez", "is_error": False})); sys.exit()
n = 0
for l in sys.stdin:
    t = json.loads(l)["message"]["content"]; n += 1
    if "tarda" in t: time.sleep(20)
    if "truena" in t: sys.exit(3)
    print(json.dumps({"type": "system"}), flush=True)
    print(json.dumps({"type": "result", "result": f"{os.getpid()} van {n}"}), flush=True)
''', encoding="utf-8")
(falsos / "agy").write_text('''#!/usr/bin/env python3
import json, sys, os
reg = open(os.environ["HOME"] + "/agy.txt", "a", buffering=1)
MODELOS = ["gemini-4-neon-low", "gemini-4-neon-xhigh", "gemini-helium-low", "gemini-helium-high", "gemini-pro-orchestrator-neon"]
if sys.argv[1] == "models":
    print("Fetching available models..."); [print(x + "\\tUn nombre (High)") for x in MODELOS]; sys.exit()
if sys.argv[1] != "acp":
    reg.write(" ".join(sys.argv[1:]) + "\\n"); print(json.dumps({"result": "de una vez", "conversation_id": "c0"})); sys.exit()
di = lambda **d: print(json.dumps({"jsonrpc": "2.0", **d}), flush=True)
for l in sys.stdin:
    d = json.loads(l); m = d.get("method")
    if m == "session/new": di(result={"sessionId": "ses-1", "models": {"availableModels": [{"modelId": x} for x in MODELOS]}}, id=d["id"])
    elif m == "session/prompt":
        t = d["params"]["prompt"][0]["text"]
        if "tarda" in t:
            while json.loads(sys.stdin.readline()).get("method") != "session/cancel": pass
            di(result={"stopReason": "cancelled"}, id=d["id"]); continue
        di(method="session/update", params={"update": {"sessionUpdate": "agent_thought_chunk", "content": {"text": "pienso"}}})
        di(id=900, method="session/request_permission", params={"toolCall": "rm"})
        no = json.loads(sys.stdin.readline())
        for p in ("con sistema " if "SISTEMA" in t else "sin sistema ", no["result"]["outcome"]["outcome"]):
            di(method="session/update", params={"update": {"sessionUpdate": "agent_message_chunk", "content": {"text": p}}})
        di(result={"stopReason": "end_turn"}, id=d["id"])
    elif "id" in d:
        reg.write(m + " " + json.dumps(d["params"]) + "\\n"); di(result={}, id=d["id"])
''', encoding="utf-8")
(falsos / "opencode").write_text('''#!/usr/bin/env python3
import json, sys, os
reg = open(os.environ["HOME"] + "/opencode.txt", "a", buffering=1)
if sys.argv[1] == "models":
    [print(x) for x in ("opencode/deepseek-v4-flash-free", "opencode/deepseek-v4.1-flash-free", "opencode/deepseek-v3.9-flash-free", "opencode/otro-free")]; sys.exit()
if sys.argv[1] != "acp":
    reg.write(" ".join(sys.argv[1:]) + "\\n")
    if "#medium" in " ".join(sys.argv): sys.exit(1)
    print(json.dumps({"type": "text", "sessionID": "s1", "part": {"type": "text", "text": "de una vez"}})); sys.exit()
for l in sys.stdin:
    d = json.loads(l); m = d.get("method"); r = {}
    if m == "session/new": r = {"sessionId": "ses-2", "configOptions": [{"id": "model"}, {"id": "effort", "options": [{"value": v} for v in ("low", "high", "max", "default")]}]}
    elif m == "session/prompt": print(json.dumps({"method": "session/update", "params": {"update": {"sessionUpdate": "agent_message_chunk", "content": {"text": "bien"}}}}), flush=True)
    elif "id" in d: reg.write(m + " " + json.dumps(d["params"]) + "\\n")
    print(json.dumps({"id": d["id"], "result": r}), flush=True)
''', encoding="utf-8")
for x in ("claude", "agy", "opencode"):
    (falsos / x).chmod(0o755)
ruta_vieja, os.environ["PATH"] = os.environ["PATH"], f"{falsos}:/usr/bin:/bin"
C.solo_simulado, simulado_real = (lambda: False), C.solo_simulado
C.PROGRAMAS, programas = {"claude": "claude", "agy": "agy", "opencode": "opencode"}, C.PROGRAMAS
assert shutil.which("claude") == str(falsos / "claude") and shutil.which("agy") == str(falsos / "agy")
pide = lambda t, c="claude", s="SISTEMA": C.preguntar(c, s, t, timeout=5)
C.mantener(0)
es("sin el servicio no se queda nada abierto", pide("hola").texto == "de una vez" and not C._VIVOS)
C.mantener(60)
C.calentar("claude", "SISTEMA")
a, b = pide("uno").texto, pide("dos").texto
es("abierta contesta varias sin arrancar de nuevo", a.endswith("van 1") and b.endswith("van 2") and a.split()[0] == b.split()[0])
es("con otras instrucciones (otro modo) empieza de nuevo", pide("tres", s="OTRO").texto.endswith("van 1"))
C._VIVOS["claude"].hechas = C.MAX_PREGUNTAS
es("tras 12 preguntas empieza de nuevo", pide("x", s="OTRO").texto.endswith("van 1"))
es("si se cae a media pregunta, se pregunta a la manera de siempre", pide("truena").texto == "de una vez")
pide("lista")
hilo_c, sal = None, []
hilo_c = threading.Thread(target=lambda: sal.append(pide("tarda")))
hilo_c.start(); time.sleep(0.4)
t0 = time.monotonic(); C.cancelar(); hilo_c.join(3)
es("cancelar la corta a media pregunta, y no pregunta otra vez", sal and sal[0].error and time.monotonic() - t0 < 1)
C.empezar_pregunta()
r1, r2 = pide("a", "agy").texto, pide("b", "agy").texto
es("Antigravity: las instrucciones van una vez, y a las herramientas siempre se les dice que no",
   (r1, r2) == ("con sistema cancelled", "sin sistema cancelled"))
abierta = C._VIVOS["agy"].proc.pid
sal.clear()
hilo_c = threading.Thread(target=lambda: sal.append(pide("tarda", "agy")))
hilo_c.start(); time.sleep(0.4)
t0 = time.monotonic(); C.cancelar(); hilo_c.join(3)
tardo_c = time.monotonic() - t0
C.empezar_pregunta()
es("cortar una pregunta no cierra la IA: la siguiente la contesta la misma", sal and sal[0].error and tardo_c < 0.3
   and pide("c", "agy").texto == "sin sistema cancelled" and C._VIVOS["agy"].proc.pid == abierta)
es("una sola IA abierta, en modo de solo lectura", list(C._VIVOS) == ["agy"] and '"modeId": "plan"' in (H / "agy.txt").read_text())
es("su conversación queda anotada hasta que se borra", C._leer_por_borrar() == [["agy", "ses-1"]])
C._VIVOS["agy"].ultimo -= 100
C.cuidar()
[not C._leer_por_borrar() or time.sleep(0.05) for _ in range(80)]
es("sin uso se cierra, y borra su conversación", not C._VIVOS and "conversations clean -y ses-1" in (H / "agy.txt").read_text() and not C._leer_por_borrar())
C._por_borrar("agy", "vieja", True)
C.borrar_pendientes()
es("lo que un apagón dejó sin borrar se borra al arrancar", "clean -y vieja" in (H / "agy.txt").read_text() and not C._leer_por_borrar())

# ── El modelo y el esfuerzo de cada IA (13 §4.3) ─────────────────────────────────────────
def falla(f, *a):
    try:
        f(*a); return ""
    except ValueError as ex:
        return str(ex)


es("un modelo por su nombre corto: el que es, con su nivel", [C.buscar_modelo("agy", x, e) for x, e in (("helium", "high"), ("Gemini Helium", "max"), ("neon", "medium"))]
   == ["gemini-helium-high", "gemini-helium-high", "gemini-4-neon-low"])
es("de varias versiones, la más nueva; una versión dicha, esa", C.buscar_modelo("opencode", "deepseek") == "opencode/deepseek-v4.1-flash-free"
   and C.buscar_modelo("opencode", "deepseek v3.9") == "opencode/deepseek-v3.9-flash-free")
es("Claude Code, por su nombre corto o el completo", C.buscar_modelo("claude", "haiku") == "haiku" and C.buscar_modelo("claude", "claude-haiku-5-5") == "claude-haiku-5-5")
es("uno que no hay lo dice, con los que hay", "gemini-helium" in falla(C.buscar_modelo, "agy", "uranio") and "otro-free" in falla(C.buscar_modelo, "opencode", "gpt"))
es("un nivel que no hay: el más alto por debajo; si tampoco, el siguiente", (C.cercano("medium", ["low", "high"]), C.cercano("max", ["low", "xhigh"]), C.cercano("low", ["high", "max"]), C.cercano("low", []))
   == ("low", "xhigh", "high", ""))
con = {"esfuerzo": {"sistema": "low", "ideas": "medium"}, "esfuerzo_ia": {"claude": "max", "agy": "", "opencode": "raro"}}
es("el de la IA manda sobre el del modo; vacío o raro, el del modo", [A.esfuerzo_de(con, "ideas", c) for c in ("claude", "agy", "opencode")] == ["max", "medium", "medium"])
(H / "agy.txt").write_text(""); (H / "opencode.txt").write_text("")
C.preguntar("agy", "S", "x", "gemini-helium-low", "high", 5)
es("Antigravity abierto: el nivel va en el modelo", '"modelId": "gemini-helium-high"' in (H / "agy.txt").read_text())
r_oc = C.preguntar("opencode", "S", "x", "opencode/deepseek-v4.1-flash-free", "max", 5)
es("opencode abierto: el nivel es una opción de la sesión", r_oc.texto == "bien" and '"configId": "effort", "value": "max"' in (H / "opencode.txt").read_text())
C.mantener(0)
C.preguntar("agy", "S", "x", "gemini-helium-low", "high", 5)
es("de una vez: también", "--effort high --model gemini-helium-high" in (H / "agy.txt").read_text())
r_oc = C.preguntar("opencode", "S", "x", "opencode/otro-free", "medium", 5)
es("si el modelo no tiene ese nivel, pregunta sin él", r_oc.texto == "de una vez" and "--model opencode/otro-free#medium" in (H / "opencode.txt").read_text()
   and "--model opencode/otro-free S" in (H / "opencode.txt").read_text())
C.solo_simulado, C.PROGRAMAS, os.environ["PATH"] = simulado_real, programas, ruta_vieja

terminar("conversar")
