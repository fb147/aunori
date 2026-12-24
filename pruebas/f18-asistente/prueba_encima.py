#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Tu voz manda, preguntar con la voz y las señales (13 §10.8 a §10.10), sin micrófono ni bocina.

Una «sala» de mentira en tiempo real: la voz del asistente suena, su eco llega al micrófono con retraso, y
la persona habla cuando toca. Las escenas no dependen entre sí: corren a la vez.
"""

import math
import random
import sys
import threading
import time
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from falsos_voz import (A, F, O, S, Fuente, OidoFalso, OidoVarios, VozFalsa, _pcm, ajustes, es, esperar, silencio, terminar,  # noqa: E402
                        voz)
from aunori import voz as V  # noqa: E402


def habla_de_mentira(seg, semilla=1, amp=3000):
    """Como una voz: sílabas de distinta fuerza y largo, con huecos."""
    r = random.Random(semilla)
    niveles, t = [], 0.0
    while t < seg:
        d = r.uniform(0.09, 0.26)
        niveles.append((t, t + d, r.choice((0.0, 0.25, 0.5, 0.8, 1.0, 1.0))))
        t += d
    out, k = [], 0
    for i in range(int(seg * F)):
        s = i / F
        while k + 1 < len(niveles) and s >= niveles[k][1]:
            k += 1
        a, b, n = niveles[k]
        out.append(amp * n * math.sin(math.pi * (s - a) / (b - a)) * math.sin(2 * math.pi * 210 * s))
    return out


SUYA = {n: habla_de_mentira(2.2, n) for n in range(3)}
_RUIDO = random.Random(4)          # uno solo: con uno nuevo por muestra, la tos era un valor constante, que no suena
PERSONA = {"voz": [x for x in memoryview(voz(0.9, amp=5000)).cast("h")], "tos": [_RUIDO.uniform(-9000, 9000) for _ in range(int(0.3 * F))]}


class Sala:
    """Lo que suena y lo que oye el micrófono, en tiempo real."""

    def __init__(self, eco=0.0, persona=(), retraso=0.12):
        self.eco, self.retraso = eco, retraso
        self.persona = list(persona)            # (segundo desde que el asistente empezó a hablar, qué)
        self.suena = []                         # (inicio, muestras, hasta)
        self.t0 = None
        self.abiertos = self.leidos = 0

    def abrir(self):
        self.abiertos += 1
        sala, ini = self, time.monotonic()

        class Micro:
            i = 0

            def read(self, n):
                m = n // 2
                falta = ini + (self.i + m) / F - time.monotonic()
                if falta > 0:
                    time.sleep(falta)
                t, self.i = ini + self.i / F, self.i + m
                x = [random.uniform(-30, 30) for _ in range(m)]
                if sala.eco:
                    for a, mu, hasta in list(sala.suena):
                        d = int((t - sala.retraso - a) * F)
                        for j in range(max(0, -d), min(m, len(mu) - d)):
                            if a + (d + j) / F < hasta[0]:
                                x[j] += sala.eco * mu[d + j]
                for cuando, que in sala.persona:
                    if sala.t0 is not None:
                        mu, d = PERSONA[que], int((t - sala.t0 - cuando) * F)
                        for j in range(max(0, -d), min(m, len(mu) - d)):
                            x[j] += mu[d + j]
                sala.leidos += 1
                return _pcm(x)
        return Micro()


class VozEnSala(VozFalsa):
    """Dice cada frase (separadas por «#») en 2,2 s, y se calla cuando se lo piden."""

    def __init__(self, sala):
        super().__init__(True)
        self.sala, self.salida, self.dichos, self.fin = sala, V.Salida(), [], 0.0
        self.salida.TARDA = 0.0

    def se_sabe(self):
        return True

    def hablar(self, texto, parar, al_nivel=None):
        self.dichos.append(texto)
        self.falta = ""
        self.salida.limpiar()
        frases = texto.split("#")
        ini = time.monotonic()
        self.sala.t0 = self.sala.t0 or ini
        hasta = [1e18]
        for k in range(len(frases)):
            mu = SUYA[k % 3]
            self.sala.suena.append((ini + k * 2.2, mu, hasta))
            self.salida.agregar(_pcm(mu), F)
        while time.monotonic() < ini + 2.2 * len(frases):
            if parar.is_set():
                self.fin = hasta[0] = time.monotonic()
                self.falta = "#".join(frases[self.salida.va_en(self.fin):])
                return False
            time.sleep(0.01)
        return True


def servicio(sala, textos, **aj):
    s = S.Servicio(fuente_audio=lambda: Fuente(silencio(0.3)), fuente_encima=sala.abrir)
    s.oido, s.voz = OidoVarios(textos), VozEnSala(sala)
    s.oido.largos = []
    pasar = s.oido.transcribir
    s.oido.transcribir = lambda wav, vocab="": (s.oido.largos.append((wav.stat().st_size - 44) / (2 * F)), pasar(wav, vocab))[1]
    s.aj["oido"] = {**(s.aj.get("oido") or {}), "pausa": 0.6, "seguir": 0, **aj}
    s.vio = []
    pub = s.publicar
    s.publicar = lambda **c: (s.vio.append(c["estado"]) if c.get("estado") else None, pub(**c))[1]
    return s


ajustes()
S.asistente.lugar = lambda *a: {"libre": True}
S.asistente.ordenes_locales = lambda *a: []
esc = {}


def escena(fn):
    esc[fn.__name__] = fn
    return fn


def hablar(sala, textos, texto="uno#dos", **aj):
    s = servicio(sala, textos, **aj)
    r = {}
    s.empezar(lambda: r.update(dijo=s._hablar(texto, al_final="respuesta")))
    s.trabajo.join(timeout=15)
    return s, r.get("dijo", "¡colgado!")


@escena
def solo():
    out = []
    for eco in (0.0, 0.5):
        s, dijo = hablar(Sala(eco), ["no debía"], "uno#dos")
        out += [dijo is None, len(s.voz.dichos) == 1, "escuchando" not in s.vio, s.estado["estado"] == "respuesta"]
        out.append(s.eco is not None and (0.2 < s.eco < 1.0 if eco else s.eco < 0.01))      # con audífonos, a veces mide 0.0003
    return [("sin que nadie hable, dice todo (audífonos y bocina), y aprende cuánto eco hay", all(out))]


@escena
def encima():
    sala = Sala(0.0, [(1.6, "voz")])
    s, dijo = hablar(sala, ["mejor el jueves"], "uno#dos#tres")
    tardo = s.voz.fin - sala.t0 - 1.6
    return [("hablarle encima la calla en menos de medio segundo", dijo == "mejor el jueves" and 0 < tardo < 0.5),
            ("y no pierde la primera palabra", s.oido.largos and s.oido.largos[-1] >= 0.9),
            ("de hablar pasa a escuchar y a transcribir", [x for x in s.vio if x != "respuesta"][:3] == ["hablando", "escuchando", "transcribiendo"])]


@escena
def bocina():
    sala = Sala(0.3, [(2.4, "voz")])
    s, dijo = hablar(sala, ["mejor el jueves"], "uno#dos#tres")
    return [("con bocina también, aunque se oiga su eco", dijo == "mejor el jueves" and 0 < s.voz.fin - sala.t0 - 2.4 < 0.7)]


@escena
def tos():
    s, dijo = hablar(Sala(0.0, [(2.6, "tos")]), [""], "uno#dos#tres")
    return [("una tos la deja seguir desde la frase en que iba", dijo is None and s.voz.dichos == ["uno#dos#tres", "dos#tres"])]


@escena
def aja():
    s, dijo = hablar(Sala(0.0, [(1.6, "voz")]), ["ajá"], "uno#dos")
    return [("«ajá» no es un pedido: sigue hablando", dijo is None and s.voz.dichos == ["uno#dos", "uno#dos"])]


@escena
def callate():
    s, dijo = hablar(Sala(0.0, [(1.6, "voz")]), ["Cállate, por favor."], "uno#dos")
    return [("«cállate» la calla y se queda para escuchar", dijo is None and len(s.voz.dichos) == 1 and not s.parar_voz.is_set())]


@escena
def eco_en_palabras():
    s, dijo = hablar(Sala(0.0, [(1.6, "voz")]), ["tienes una junta con el equipo"], "mañana tienes una junta con el equipo#dos")
    return [("si solo se oyó a sí misma, sigue", dijo is None and len(s.voz.dichos) == 2)]


@escena
def apagado():
    a, b = Sala(0.0, [(1.0, "voz")]), Sala(0.0, [(1.0, "voz")])
    s, dijo = hablar(a, ["x"], "uno", interrumpir="no")
    s2 = servicio(b, ["x"])
    s2._jugando = lambda: True
    s2._hablar("uno")
    return [("con «no» el micrófono no se abre", dijo is None and a.abiertos == 0),
            ("con un juego enfrente, tampoco", b.abiertos == 0 and s2.voz.dichos == ["uno"])]


@escena
def cerrar():
    sala = Sala(0.0)
    s = servicio(sala, ["x"])
    s.empezar(lambda: s._hablar("uno#dos#tres"))
    esperar(s, ("hablando",), 5)
    time.sleep(0.6)
    t = s.trabajo
    t1 = time.monotonic()
    s.terminar()
    t.join(timeout=3)
    antes = sala.leidos
    time.sleep(0.3)
    return [("Cerrar mientras habla la calla y cierra el micrófono", not t.is_alive() and time.monotonic() - t1 < 1.2
             and sala.leidos == antes and s.estado["estado"] == "reposo")]


@escena
def tecla():
    sala = Sala(0.0)
    s = servicio(sala, ["x"])
    s.empezar(lambda: s._hablar("uno#dos#tres", al_final="respuesta"))
    esperar(s, ("hablando",), 5)
    time.sleep(0.5)
    s.tecla("abajo", "orden")
    s.soltada = True
    s.trabajo.join(timeout=5)               # el audio de mentira se acaba enseguida: basta con que haya escuchado
    ok = s.vio[:1] == ["hablando"] and "escuchando" in s.vio and len(s.voz.dichos) == 1
    s.terminar()
    return [("la tecla la calla y escucha, como siempre", ok)]


@escena
def conversa():
    """Lo que se dijo encima se atiende enseguida, sin tecla."""
    s = servicio(Sala(0.0, [(1.2, "voz")]), ["y mañana qué tengo"])
    pedidos = []

    def atender(texto, confirmar=None, sigue=None, al_preguntar=None):
        pedidos.append(texto)
        return {"ok": True, "tipo": "respuesta", "decir": "uno#dos" if len(pedidos) == 1 else "tres", "pasos": []}
    s._atiende = atender
    s.empezar(lambda: s._conversar("qué tengo hoy"))
    s.trabajo.join(timeout=15)
    return [("lo dicho encima se atiende enseguida", pedidos == ["qué tengo hoy", "y mañana qué tengo"] and s.voz.dichos == ["uno#dos", "tres"])]


# ── Mientras piensa también oye (13 §10.9) ──
def piensa(persona, textos, segundos=1.6, pasos=0, **aj):
    """Una pregunta que la IA tarda en contestar, y la persona habla mientras."""
    sala = Sala(0.0, persona)
    s = servicio(sala, textos, **aj)
    s.pedidos, s.hechos, s.frases = [], [], []
    pub = s.publicar
    s.publicar = lambda **c: (pub(**c), s.frases.append((s.estado["estado"], s.estado["oigo"], s.estado["texto"])))[0]

    def atender(texto, confirmar=None, sigue=None, al_preguntar=None):
        s.pedidos.append(texto)
        va = lambda: (_ for _ in ()).throw(A.Abandonada("mas")) if (v := sigue()) == "mas" else v or (_ for _ in ()).throw(A.Abandonada())  # noqa: E731
        if al_preguntar:
            al_preguntar()
            sala.t0 = sala.t0 or time.monotonic()
        fin = time.monotonic() + segundos
        while time.monotonic() < fin and not (s.mientras and s.mientras.dijo):     # cortarla la termina ya
            time.sleep(0.01)
        va()
        for n in range(pasos):
            va()
            s._antes_de_hacer({"tipo": "x"})
            s.hechos.append((texto, n))
        return {"ok": True, "tipo": "respuesta", "decir": "", "pasos": [], "fin": True}
    s._atiende = atender
    s.empezar(lambda: s._conversar("qué clima hace"))
    s.trabajo.join(timeout=15)
    return s, sala


@escena
def agrega():
    s, _ = piensa([(0.4, "voz")], ["y también el viernes"], pasos=1)
    i = next((k for k, x in enumerate(s.frases) if x[1]), -1)
    return [("lo que se agrega mientras piensa se suma, y no hace nada con la pregunta a medias",
             s.pedidos == ["qué clima hace", "qué clima hace y también el viernes"] and s.hechos == [("qué clima hace y también el viernes", 0)]),
            ("en cuanto oye a la persona se nota: escuchando, con su voz y su pregunta a la vista", i >= 0 and s.frases[i] == ("escuchando", True, "qué clima hace")),
            ("y suena que la oyó", V.SIGUE in s.sonadas)]


@escena
def agrega_ruido():
    s, _ = piensa([(0.4, "tos")], [""])
    s2, _ = piensa([(0.4, "voz")], ["ajá"])
    return [("un ruido o un «ajá» mientras piensa no cambian la pregunta", s.pedidos == s2.pedidos == ["qué clima hace"])]


@escena
def agrega_espera():
    """La respuesta llega mientras la persona habla: espera a que termine."""
    s, _ = piensa([(0.4, "voz")], ["mejor el jueves"], segundos=0.9, pasos=1)
    return [("si la respuesta llega mientras habla, no hace nada hasta saber qué dijo", s.pedidos[-1] == "qué clima hace mejor el jueves"
             and s.hechos == [("qué clima hace mejor el jueves", 0)])]


@escena
def agrega_fin():
    s, _ = piensa([(0.4, "voz")], ["Gracias."])
    s2, _ = piensa([(0.4, "voz")], ["Espera."])
    return [("«gracias» no se suma: termina", s.pedidos == ["qué clima hace", "Gracias."]),
            ("«espera» deja la pregunta y se queda escuchando", s2.pedidos == ["qué clima hace"] and "escuchando" in s2.vio[s2.vio.index("transcribiendo") + 1:])]


@escena
def agrega_no():
    s, sala = piensa([(0.4, "voz")], ["x"], segundos=0.8, interrumpir="no")
    b = Sala(0.0, [(0.4, "voz")])
    s2 = servicio(b, ["x"])
    s2._atiende = lambda t, confirmar=None, sigue=None, al_preguntar=None: {"ok": True, "tipo": "respuesta", "decir": "", "pasos": [], "fin": True, "oia": al_preguntar}
    s2.empezar(lambda: s2._conversar("hola"))
    s2.trabajo.join(timeout=5)
    s3 = servicio(b, ["x"])
    s3._atiende = lambda t, confirmar=None, sigue=None, al_preguntar=None: (al_preguntar and al_preguntar(), {"ok": True, "tipo": "respuesta", "decir": "", "pasos": [], "fin": True})[1]
    s3.empezar(lambda: s3._una("escrita"))
    s3.trabajo.join(timeout=5)
    return [("con «no», pensando no abre el micrófono", s.pedidos == ["qué clima hace"] and sala.abiertos == 0),
            ("una orden sin IA, o una frase escrita, tampoco lo abre", b.abiertos == 0)]


@escena
def agrega_cierra():
    sala = Sala(0.0)
    s = servicio(sala, ["x"])

    def atender(texto, confirmar=None, sigue=None, al_preguntar=None):
        al_preguntar()
        while sigue():
            time.sleep(0.02)
        raise A.Abandonada("")
    s._atiende = atender
    s.empezar(lambda: s._conversar("hola"))
    time.sleep(0.8)
    t, oia = s.trabajo, sala.leidos
    s.terminar()
    t.join(timeout=3)
    antes = sala.leidos
    time.sleep(0.3)
    return [("cerrar mientras piensa cierra también el micrófono", oia > 5 and not t.is_alive() and sala.leidos == antes and s.estado["estado"] == "reposo")]


# ── Lo que dices se ve mientras lo dices (13 §10.1) ──
@escena
def en_vivo():
    s = S.Servicio(fuente_audio=lambda: Fuente(voz(2.4) + silencio(3), real=True))
    s.oido = OidoVarios([])
    va = iter(["abre la carpeta…", "abre la carpeta de rieg.", "abre la carpeta de riegos y", "abre la carpeta de riegos y"])
    s.oido.transcribir = lambda wav, vocab="", corto=False: next(va, "Abre la carpeta de riegos y léela.")
    s.oido.rapido = lambda: True
    s.aj["oido"] = {**(s.aj.get("oido") or {}), "seguir": 0}
    vio = []
    pub = s.publicar
    s.publicar = lambda **c: (pub(**c), vio.append((time.monotonic(), s.estado["estado"], s.estado["oigo"], s.estado["texto"], s.estado["seguro"])))[0]
    s._atender = lambda t, **_: s.pedidos.append(t) or 0.0
    s.pedidos = []
    ini = time.monotonic()
    s.empezar(lambda: s._escuchar("orden"))
    s.trabajo.join(timeout=10)
    oigo = next((x[0] - ini for x in vio if x[2]), 9)
    primero = next((x[0] - ini for x in vio if x[3]), 9)
    seguros = {x[3]: x[4] for x in vio if x[1] == "escuchando" and x[3]}
    return [("avisa que la oyó en cuanto habla, antes de tener texto", oigo < 0.6 and any(x[2] and not x[3] for x in vio)),
            ("el texto sale mientras habla, sin esperar la pausa", primero < 1.2 and "abre la carpeta" in seguros),
            ("lo que no cambió queda firme; la última palabra, aún no", seguros.get("abre la carpeta de rieg") == len("abre la carpeta")
             and seguros.get("abre la carpeta de riegos y", 0) >= len("abre la carpeta de")),
            ("lo que se atiende es lo que dijo entero", s.pedidos == ["Abre la carpeta de riegos y léela."])]


@escena
def en_vivo_encima():
    sala = Sala(0.0, [(1.0, "voz")])
    s = servicio(sala, [])
    s.oido.transcribir = lambda wav, vocab="", corto=False: "mejor el jueves"
    s.oido.rapido = lambda: True
    vio = []
    pub = s.publicar
    s.publicar = lambda **c: (pub(**c), vio.append((s.estado["estado"], s.estado["oigo"], s.estado["texto"])))[0]
    s.estado["texto"] = "qué tengo hoy"
    s.empezar(lambda: s._hablar("uno#dos", al_final="respuesta"))
    s.trabajo.join(timeout=10)
    i = next((k for k, x in enumerate(vio) if x[0] == "escuchando"), -1)
    return [("al interrumpirla se nota al momento: su frase anterior se quita y suena", i >= 0 and vio[i] == ("escuchando", True, "") and s.sonadas[:1] == [V.SIGUE]),
            ("y lo que se le dice encima se va viendo", ("escuchando", True, "mejor el jueves") in vio)]


@escena
def alcanza():
    t = O.Transcriptor({"oido": {"motor": "openai-whisper"}})
    t.motor = "openai-whisper"
    t._vivo = lambda: True
    t._disp = "cpu"
    a = t.rapido()
    t.tarda["cpu"] = 0.5
    b = t.rapido()
    t._disp = "cuda"
    c = t.rapido()
    t.tarda["cuda"] = 1.2
    d = t.rapido()
    t.en_vivo = "sí"
    e = t.rapido()
    t.en_vivo = "no"
    return [("en vivo solo si el equipo alcanza, salvo que se pida otra cosa", (a, b, c, d, e, t.rapido()) == (False, True, True, False, True, False)),
            ("lo que ya no cambia se cuenta por palabras", S.igual_hasta("abre la car", "Abre la carpeta de") == len("Abre la") and S.igual_hasta("", "hola") == 0)]


def pregunta_a(textos, pasos=None, persona=(), audio=True, tecla=None):
    s = servicio(Sala(0.0, persona), textos)
    if audio:
        s.fuente_audio = lambda: Fuente(silencio(0.35) + voz(0.6) + silencio(1.0), real=True)
    else:
        s.fuente_audio = lambda: Fuente(silencio(0.35), real=True)
    r = {}
    t0 = time.monotonic()
    s.empezar(lambda: r.update(si=s._confirmar(pasos or [{"orden": "Encargar", "decir": "Voy a escribir la carta."}]), t=time.monotonic() - t0))
    if tecla is not None:
        esperar(s, ("confirmando",), 5)
        time.sleep(0.4)
        s.confirmar(tecla)
    s.trabajo.join(timeout=20)
    return s, r


FIRME = [{"tipo": "aunori", "orden": "aunori alm limpiar papelera", "argv": ["alm", "limpiar", "papelera"], "ficha": {"resumen": "Espacio liberado", "deshacible": False}}]


@escena
def si_hablado():
    s, r = pregunta_a(["Sí, hazlo."])
    return [("«sí, hazlo» basta para lo que se puede deshacer", r.get("si") is True and s.voz.dichos == ["Voy a escribir la carta. ¿Lo hago?"])]


@escena
def no_hablado():
    s, r = pregunta_a(["No, mejor no."], FIRME)
    return [("el «no» hablado siempre vale", r.get("si") is False and not s.siguiente and "Enter" in s.voz.dichos[0])]


@escena
def otra_cosa():
    s, r = pregunta_a(["mejor escríbela para el casero"])
    return [("otra frase es un pedido nuevo, no un sí", r.get("si") is False and s.siguiente == "mejor escríbela para el casero")]


@escena
def firme_con_voz():
    S.ESPERA_CONFIRMAR = 8
    s, r = pregunta_a(["sí", "sí", "sí", "sí"], FIRME)
    return [("lo que no se puede deshacer no se acepta con la voz", r.get("si") is False and s.oido.textos == ["sí"])]


@escena
def enter():
    s, r = pregunta_a([], audio=False, tecla=True)
    return [("Enter contesta aunque aún esté preguntando", r.get("si") is True and r["t"] < 1.5)]


@escena
def antes_de_tiempo():
    s, r = pregunta_a(["dale"], persona=[(1.2, "voz")])
    return [("se puede contestar antes de que termine la pregunta", r.get("si") is True and s.voz.fin > 0 and "transcribiendo" not in s.vio)]


@escena
def senales():
    def suena(cuales, jugando=False):
        s = S.Servicio(fuente_audio=lambda: Fuente(silencio(0.4) + voz(0.6)))
        s.oido, s.voz = OidoFalso("hola"), VozFalsa(False)
        s.aj["voz"] = {**(s.aj.get("voz") or {}), "senales": cuales}
        s._jugando = lambda: jugando
        s._oir("orden")
        return s.sonadas
    return [("suena al empezar a escuchar y al dejar de hacerlo", suena("todas") == [V.CAMPANITA, V.CIERRA]),
            ("«escucha»: solo al empezar; «no»: nada", suena("escucha") == [V.CAMPANITA] and suena("no") == []),
            ("con un juego enfrente, solo al empezar", suena("todas", True) == [V.CAMPANITA])]


# ── Palabras ─────────────────────────────────────────────────────────────────────────────
es("sí y no", [A.si_o_no(x) for x in ("Sí.", "claro", "Sí, por favor", "hazlo", "yes, do it", "да", "va bene")] == [True] * 7
   and [A.si_o_no(x) for x in ("No.", "claro que no", "mejor no", "no, en la otra carpeta", "don't", "нет")] == [False] * 6
   and [A.si_o_no(x) for x in ("si pero en otra carpeta", "abre zen", "para el jueves", "")] == [None] * 4)
es("callar y asentir", all(A.coincide("calla", x) for x in ("¡Para!", "espera", "ya, cállate", "Asistente, silencio", "hold on", "basta"))
   and all(A.coincide("asiente", x) for x in ("ajá", "Ok, ok.", "sí, claro", "uh huh"))
   and not any(A.coincide(k, x) for k in ("calla", "asiente") for x in ("para el jueves", "espera a que termine y abre zen", "claro que no", "sigue la canción")))
es("quitar su propio eco", O.quitar_eco("tienes una junta", "mañana tienes una junta a las diez") == ""
   and O.quitar_eco("tienes una junta no, cámbiala", "mañana tienes una junta a las diez") == "no, cámbiala"
   and O.quitar_eco("el informe", "entregar el informe") == "el informe"
   and O.quitar_eco("mejor el jueves en la tarde", "mañana tienes una junta") == "mejor el jueves en la tarde")

# asistente.atender es de módulo: cada escena pone la suya en su servicio
real = S.asistente.atender
S.asistente.atender = lambda texto, **k: getattr(threading.current_thread(), "_atiende", real)(texto, **k)
empieza = S.Servicio.empezar


def empezar(self, fn):
    def con():
        threading.current_thread()._atiende = getattr(self, "_atiende", real)
        fn()
    return empieza(self, con)


S.Servicio.empezar = empezar
res = {}


def corre(n):
    try:
        res[n] = esc[n]()
    except Exception as ex:  # noqa: BLE001
        res[n] = [(f"{n}: {ex!r}", False)]


# de 6 en 6: en tiempo real, con más a la vez el audio de mentira llegaría tarde
cola = list(esc)
candado = threading.Lock()


def obrero():
    while True:
        with candado:
            if not cola:
                return
            n = cola.pop(0)
        corre(n)


hs = [threading.Thread(target=obrero) for _ in range(6)]
[h.start() for h in hs]
[h.join() for h in hs]
for n in esc:
    for nombre, ok in res[n]:
        es(nombre, ok)
terminar("tu voz manda")
