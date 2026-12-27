#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""F18, escribirle (13 §11.1): lo que se teclea en la tarjeta entra al servicio, manda sobre lo que hacía y nunca abre el micrófono."""

import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from falsos_voz import *  # noqa: E402, F401, F403 — antes que nada: prepara las carpetas de mentira

hechos, dichos, teclas, abiertos = [], [], [], []
A.hacer = lambda paso: hechos.append(paso["orden"]) or {"ok": True, "mensaje": "hecho", "datos": {}}
S.teclas_hypr = teclas.append
LARGA = "qué hora es en Tokio"


def nuevo(audio=None, con_voz=False, **aj):
    for x in (hechos, dichos, teclas, abiertos):
        x.clear()
    s = servicio(audio or silencio(0.2), texto=LARGA, real=True)
    fuente = s.fuente_audio
    s.fuente_audio = lambda: (abiertos.append(1), fuente())[1]
    if con_voz:
        s.voz = VozFalsa(True)
        s.voz.hablar = lambda texto, parar, al_nivel=None: (dichos.append(texto), True)[1]
    s.aj["voz"] = {**(s.aj.get("voz") or {}), **aj}
    return s


def fin(s, limite=6.0):
    t = s.trabajo
    if t:
        t.join(limite)
    return s.estado


def llega(s, estado, limite=5.0):
    t0 = time.monotonic()
    while time.monotonic() - t0 < limite:
        if s.estado["estado"] == estado:
            return True
        time.sleep(0.01)
    return False


s = nuevo(con_voz=True)
r = s.orden(["escrito", LARGA])
e = fin(s)
es("una pregunta escrita se contesta en la tarjeta, sin voz y sin micrófono", r["ok"] and e["estado"] == "respuesta" and e["texto"] == LARGA and e["decir"] and not dichos and not abiertos)
es("y se queda para leerla: no es una orden cumplida", e["callada"] is False)
s = nuevo(con_voz=True)
s.orden(["escrito", "baja el volumen"])
e = fin(s)
es("una orden escrita se hace, callada, y la tarjeta se va pronto", hechos and e["callada"] is True and not dichos)
es("y suelta el teclado: lo que abrió puede ser una terminal que pide la contraseña", e["suelta"] is True)
s.orden(["escrito", LARGA])
es("una respuesta que no hizo nada no lo suelta", fin(s)["suelta"] is False)
s = nuevo(con_voz=True, escritas="voz")
s.orden(["escrito", LARGA])
fin(s)
es("con «también decirlo», lo dice; el micrófono sigue cerrado", dichos and not abiertos)

s = nuevo(voz(20))
s.tecla("abajo", "orden"); s.tecla("arriba", "orden")
llega(s, "escuchando")
s.orden(["escrito", ""])
es("abrir el cuadro mientras escucha: deja de escuchar", s.estado["estado"] == "reposo" and not s.ocupado() and teclas[-1] == "")
s = nuevo()
s.publicar(estado="respuesta", decir="Son las diez.")
s.orden(["escrito", ""])
es("abrir el cuadro con una respuesta a la vista no la borra", (s.estado["estado"], s.estado["decir"]) == ("respuesta", "Son las diez."))

# ── Pide permiso ──
s = nuevo(con_voz=True)
s.orden(["escrito", "vacía la papelera"])
llego = llega(s, "confirmando")
es("lo importante se pregunta también por escrito, sin decirlo ni escuchar", llego and not dichos and not abiertos and not hechos)
es("escribiendo no se toman Enter ni Esc: el Enter de una frase a medias no es un «sí»", "confirmar" not in teclas)
s.orden(["confirmar", "si"])
fin(s)
es("Enter con el cuadro vacío es que sí", bool(hechos))
for dijo, hace in (("sí", True), ("no", False), ("Sí, hazlo", True)):
    s = nuevo()
    s.orden(["escrito", "vacía la papelera"])
    llega(s, "confirmando")
    s.orden(["escrito", dijo])
    fin(s)
    es(f"«{dijo}» escrito contesta la pregunta", bool(hechos) is hace)
s = nuevo()
s.orden(["escrito", "vacía la papelera"])
llega(s, "confirmando")
s.orden(["escrito", LARGA])
e = fin(s)
es("otra frase es un pedido nuevo, y lo que preguntaba no se hace", not hechos and e["texto"] == LARGA and e["estado"] == "respuesta")

s = nuevo(silencio(0.3) + voz(0.6), con_voz=True)
s.oido.transcribir = lambda wav, vocab="": "vacía la papelera"
s.tecla("abajo", "orden"); s.tecla("arriba", "orden")
llega(s, "confirmando")
time.sleep(0.1)
s.orden(["escrito", ""])
es("si preguntaba en voz alta y se abre el cuadro, suelta Enter y Esc", teclas[-1] == "" and s.estado["estado"] == "confirmando")
s.orden(["escrito", "no"])
fin(s)
es("y el «no» escrito vale", not hechos)

# ── Lo escrito manda ──
real, suelta = A.atender, threading.Event()


def tarda(t, **k):
    if t == "lenta":
        suelta.wait(5)
        return {"ok": True, "tipo": "respuesta", "decir": "Tarde.", "pasos": [], "avisos": []}
    return real(t, **k)


A.atender = tarda
s = nuevo()
s.orden(["escrito", "lenta"])
llega(s, "pensando")
r = s.orden(["escrito", LARGA])
fin(s)
suelta.set()
time.sleep(0.2)
es("si pensaba en otra cosa, la deja y atiende lo nuevo", r["ok"] and s.estado["texto"] == LARGA and s.estado["decir"] != "Tarde.")
A.atender = real
s = nuevo(silencio(0.3) + voz(0.6), con_voz=True)
s.orden(["escrito", LARGA])
fin(s)
s.tecla("abajo", "orden"); s.tecla("arriba", "orden")
time.sleep(0.05)
s.trabajo and s.trabajo.join(6)
es("después, hablándole, contesta con voz como siempre", bool(dichos) and s.escrita is False)
s.orden(["terminar"])

terminar("escribirle")
