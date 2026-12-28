#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Despertarlo por su nombre y sus señales (13 §10.5 y §10.10), en tiempo real y sin micrófono ni Whisper:
la señal sale mientras la persona aún habla, y la misma grabación sigue sin perder nada."""

import sys
import threading
import time
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from falsos_voz import F, O, S, Fuente, OidoFalso, VozFalsa, ajustes, es, esperar, silencio, terminar, voz  # noqa: E402
from aunori import voz as V  # noqa: E402

ajustes()


class Micro(Fuente):
    """Entrega cada cuadro a su hora, sin atrasarse aunque el equipo esté ocupado."""

    def __init__(self, pcm):
        super().__init__(pcm)
        self.t0 = time.monotonic()

    def read(self, n):
        falta = self.t0 + (self.i + n) / (2 * F) - time.monotonic()
        if falta > 0:
            time.sleep(falta)
        return super().read(n)


class Oido(OidoFalso):
    """El principio y la frase entera se responden por separado; tarda lo que se le diga."""
    siempre = False

    def __init__(self, principios, frases, tarda=0.0):
        super().__init__("")
        self.principios, self.frases, self.tarda = list(principios), list(frases), tarda
        self.cortos, self.largos = [], []

    def transcribir(self, wav, vocab="", corto=False):
        seg = (wav.stat().st_size - 44) / (2 * F)
        (self.cortos if corto else self.largos).append(round(seg, 2))
        time.sleep(self.tarda)
        lista = self.principios if corto else self.frases
        return lista.pop(0) if len(lista) > 1 else (lista[0] if lista else "")


def llamar(audio, principios, frases=(), tarda=0.0, espera=2.0, hasta=9.0):
    """Corre la escucha de su nombre con ese audio. Devuelve el servicio y cuándo pasó cada cosa (segundos)."""
    abre = []
    s = S.Servicio(fuente_audio=lambda: Micro(silencio(0.3)),
                   fuente_vigilia=lambda: (abre.append(time.monotonic()), Micro(audio))[1])
    s.oido, s.voz = Oido(principios, frases, tarda), VozFalsa(False)
    s.aj = {**s.aj, "palabra": {"activa": True}, "oido": {**(s.aj.get("oido") or {}), "pausa": 0.6, "espera": espera}}
    s.vio, s.pedidos, s.abre = [], [], abre
    pub, t0 = s.publicar, time.monotonic()
    s.publicar = lambda **c: (s.vio.append((round(time.monotonic() - t0, 2), c)), pub(**c))[1]
    s._atender = lambda t, **_: (s.pedidos.append(t), pub(estado="respuesta"), 0.0)[2]
    s.vigilar()
    fin = t0 + hasta
    while time.monotonic() < fin and (s.vigilia.is_alive() or s.ocupado()):
        if not s.ocupado() and time.monotonic() - t0 > len(audio) / 2 / F + 3 * tarda + 0.4:
            break
        time.sleep(0.02)
    s.parar_vigilia.set()
    # desde que el micrófono empezó a oír
    s.cuando = lambda estado: next((t + t0 - abre[0] for t, c in s.vio if c.get("estado") == estado), None)
    return s


esc = {}


def escena(fn):
    esc[fn.__name__] = fn
    return fn


# se generan una vez: hacerlo dentro de cada escena atrasaría a las que corren en tiempo real
_VOZ, _CALLA, _GOLPE = voz(4), silencio(9), voz(0.1, amp=9000)
voz = lambda s, amp=0: _GOLPE if amp else _VOZ[:int(s * F) * 2]  # noqa: E731
silencio = lambda s: _CALLA[:int(s * F) * 2]  # noqa: E731
NOMBRE = voz(0.5)


@escena
def seguido():
    s = llamar(silencio(0.6) + voz(2.6) + silencio(1.5), ["Asistente, baja"], ["Asistente, baja el volumen de la música"])
    t = s.cuando("escuchando")
    return [("la señal sale al segundo de hablar, no al terminar la frase", t is not None and 1.2 < t < 2.1),
            ("suena la nota en ese momento", s.sonadas[:1] == [V.CAMPANITA]),
            ("la orden es lo que sigue al nombre", s.pedidos == ["baja el volumen de la música"]),
            ("la misma grabación sigue: el micrófono se abrió una vez y se oyó la frase entera", len(s.abre) == 1 and max(s.oido.largos) >= 2.9),
            ("primero escuchando, luego transcribiendo", s.cuando("escuchando") < s.cuando("transcribiendo"))]


@escena
def lento():
    s = llamar(silencio(0.6) + voz(2.0) + silencio(1.6), ["Asistente"], ["Asistente, abre Descargas"], tarda=1.2)
    return [("si reconocerlo tarda, lo que se dijo mientras tanto no se pierde", s.pedidos == ["abre Descargas"] and max(s.oido.largos) >= 2.3)]


@escena
def con_pausa():
    s = llamar(silencio(0.6) + NOMBRE + silencio(1.3) + voz(0.8) + silencio(1.2), ["Asistente"], ["Asistente. Qué hora es"])
    t = s.cuando("escuchando")
    return [("solo su nombre: la señal sale al primer respiro", t is not None and t < 1.75),
            ("y espera la orden aunque haya una pausa", s.pedidos == ["Qué hora es"] and len(s.abre) == 1)]


@escena
def de_corrido():
    s = llamar(silencio(0.6) + voz(0.7) + silencio(2.0), ["Asistente, ¿qué hora es?"], ["Asistente, ¿qué hora es?"])
    return [("una orden corta y rápida, dicha con el nombre, no se pierde", s.pedidos == ["¿qué hora es?"])]


@escena
def repetido():
    s = llamar(silencio(0.6) + NOMBRE + silencio(1.4) + voz(0.8) + silencio(1.2), ["Asistente. Asistente. Asistente."], ["Asistente. Abre Zen"])
    return [("si Whisper repite el nombre, sigue siendo solo el nombre", s.pedidos == ["Abre Zen"] and len(s.abre) == 1)]


@escena
def nada_mas():
    s = llamar(silencio(0.6) + NOMBRE + silencio(3.5), ["Asistente"], ["Asistente"], espera=1.5)
    return [("solo su nombre y nada más: quizá ni lo llamaron, así que se cierra callado", not s.pedidos and not s.estado["aviso"] and s.estado["estado"] == "reposo")]


@escena
def solo_nombre_largo():
    s = llamar(silencio(0.6) + voz(1.3) + silencio(1.5), ["Oye, Asistente"], ["Oye, Asistente"], espera=1.0)
    return [("si al final solo dijo su nombre, vuelve a escuchar", not s.pedidos and [c["estado"] for _, c in s.vio if c.get("estado")].count("escuchando") == 2)]


@escena
def otra_persona():
    s = llamar(silencio(0.6) + voz(3.0) + silencio(1.2), ["ya me voy a dormir"])
    return [("si no es su nombre no da ninguna señal", s.cuando("escuchando") is None and not s.sonadas and not s.oido.largos),
            ("y solo mira el principio, dos veces como mucho", 1 <= len(s.oido.cortos) <= 2 and max(s.oido.cortos) <= 2.05)]


@escena
def tarde():
    s = llamar(silencio(0.6) + voz(2.8) + silencio(1.4), ["oye", "oye, Asistente"], ["Oye, Asistente, pausa la música"])
    t = s.cuando("escuchando")
    return [("si el nombre llega un poco después, lo intenta otra vez", t is not None and 2.2 < t < 3.2 and s.pedidos == ["pausa la música"])]


@escena
def dos_frases():
    s = llamar(silencio(0.6) + voz(0.8) + silencio(1.0) + voz(1.6) + silencio(1.2), ["qué calor hace", "Asistente, abre"], ["Asistente, abre Zen"])
    return [("tras una frase ajena, la siguiente se mira de nuevo", s.pedidos == ["abre Zen"])]


@escena
def golpe():
    s = llamar(silencio(0.6) + voz(0.1, amp=9000) + silencio(1.5), ["Asistente"])
    return [("un golpe no se mira siquiera", not s.oido.cortos and s.cuando("escuchando") is None)]


@escena
def cerrar():
    s = S.Servicio(fuente_audio=lambda: Micro(silencio(9)))
    s.oido, s.voz = Oido(["Asistente"], ["x"]), VozFalsa(False)
    cerrado = []
    proc = type("P", (), {"terminate": lambda self: cerrado.append(1), "wait": lambda self, timeout=0: 0, "kill": lambda self: None})()
    s._escuchar_por_palabra(O.Viene([silencio(0.03)] * 40, 40, proc, Micro(silencio(9)), O.Umbral(110)))
    esperar(s, ("escuchando",), 3)
    time.sleep(0.3)
    s.terminar()
    time.sleep(0.3)
    return [("cerrar también suelta el micrófono que venía abierto", cerrado == [1] and s.estado["estado"] == "reposo")]


@escena
def senales():
    s = S.Servicio(fuente_audio=lambda: Micro(b"\0" * int(0.5 * F) * 2 + silencio(0.5) + voz(0.8) + silencio(0.62) + voz(0.8) + silencio(1.6)))
    s.oido, s.voz, s.vio = Oido([], ["abre la carpeta"]), VozFalsa(False), []
    s._atender = lambda t, **_: 0.0
    pub = s.publicar
    s.publicar = lambda **c: (pub(**c), s.vio.append({k: s.estado[k] for k in ("estado", "oyendo", "cierre", "abriendo", "texto")}))[0]
    s.tecla("abajo", "orden")
    s.tecla("arriba", "orden")
    s.trabajo.join(timeout=10)
    v = [x for x in s.vio if x["estado"] == "escuchando"]
    c = [x["cierre"] for x in v]
    sube = next((i for i, x in enumerate(c) if x > 0.3), len(c))
    baja = next((i for i, x in enumerate(c) if i > sube and x == 0), len(c))
    return [("mientras el micrófono se abre, dice que aún no oye", v[0]["oyendo"] is False and any(x["abriendo"] for x in v)),
            ("cuando ya oye, lo dice", any(x["oyendo"] and not x["abriendo"] for x in v)),
            ("la pausa se ve venir, y si sigue hablando se deshace", sube < baja < len(c) and max(c[baja:]) > 0.6),
            ("lo que va entendiendo se ve antes de terminar", any(x["texto"] == "abre la carpeta" for x in v)),
            ("al transcribir ya no oye", all(not x["oyendo"] for x in s.vio if x["estado"] == "transcribiendo"))]


res = {}


def corre(n):
    try:
        res[n] = esc[n]()
    except Exception as ex:  # noqa: BLE001
        res[n] = [(f"{n}: {ex!r}", False)]


# de 5 en 5: en tiempo real, con más a la vez llegarían tarde
cola = list(esc)


def obrero():
    while cola:
        try:
            n = cola.pop(0)
        except IndexError:
            return
        corre(n)


hs = [threading.Thread(target=obrero, daemon=True) for _ in range(5)]
[h.start() for h in hs]
[h.join(timeout=40) for h in hs]
for n in esc:
    for nombre, ok in res.get(n, [(f"{n}: no terminó", False)]):
        es(nombre, ok)
terminar("su nombre")
