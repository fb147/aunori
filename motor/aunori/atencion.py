# SPDX-License-Identifier: GPL-3.0-or-later
"""¿Le hablan a él? (13 §10.11) Lo que se decide en el equipo, sin IA, antes de contestar algo que se oyó.

Tras contestar, el micrófono sigue abierto unos segundos, y ahí cabe cualquier cosa: la tele, alguien que
platica, un «ajá». Contestar a eso estorba más que no contestar. Lo que aquí queda en duda lo decide la IA, que
también puede callarse («silencio», §5.2).
"""

from __future__ import annotations

import re
from typing import Any

from . import asistente, lenguas, palabra

MODOS = ("normal", "nombre", "todo")
_IMPERATIVO = re.compile(r"\w{2,}(?:[aei]|ar|er|ir|ando|iendo)(?:me|te|nos|se)?l[oae]s?$|\w{3,}[ae]me$")     # «ciérrala», «ponlo», «dime»


def juzga(texto: str, aj: dict[str, Any], seguida: bool = False, pregunto: bool = False) -> str:
    """Qué hacer con lo que se oyó:
    «atiende»; «nombre», solo lo llamó; «espera», sigue oyendo callado; «ignora», no era con él: sigue oyendo lo
    que quede; «calla», ahí termina, sin decir nada.
    «seguida»: nadie lo llamó, solo siguió la conversación. «pregunto»: él acaba de preguntar algo."""
    t, mios = texto.strip(), lenguas.mios(aj)
    pal = palabra.la_palabra(aj)
    if not t or lenguas.ajeno(t, mios):
        return "ignora"
    if palabra.solo_nombre(t, pal):
        return "nombre"
    if asistente.coincide("no_contigo", t):
        return "calla"
    if asistente.coincide("espera", t):
        return "espera"
    if not seguida:
        return "ignora" if lenguas.solo_ruido(t, mios) else "atiende"
    if pregunto:                                     # contesta su pregunta: «no sé», «Juegos», «la otra»
        return "ignora" if lenguas.solo_ruido(t, mios) else "atiende"
    if asistente.coincide("calla", t):
        return "calla"
    modo = str((aj.get("oido") or {}).get("atencion") or "normal")
    if modo == "todo" or palabra.lo_nombra(t, pal) or asistente.es_completa(t) or asistente.cambio_de_modo(t):
        return "atiende"
    if asistente.coincide("asiente", t):             # «ajá», «ok», «perfecto»: ya quedó
        return "calla"
    if modo == "nombre" or lenguas.solo_ruido(t, mios):
        return "ignora"
    return "atiende" if len(t.split()) > 2 or _pide(t, mios) else "ignora"


def _pide(t: str, mios: list[str]) -> bool:
    """En una o dos palabras, ¿pide algo? «¿Por qué?», «ciérrala», «la otra»; «Napoleólogo», no."""
    if lenguas.pregunta(t, mios) or asistente.coincide("cortas", t):
        return True
    p = asistente.plano(t).split()
    verbos = "|".join(x for x in (asistente.partes(c).get("verbos") for c in mios) if x)
    return any(_IMPERATIVO.fullmatch(x) or verbos and re.fullmatch(verbos, x) for x in p)
