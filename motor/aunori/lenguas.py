# SPDX-License-Identifier: GPL-3.0-or-later
"""En qué idiomas entiende el asistente, y en cuál quedó una frase (13 §10.11).

«oido.idiomas» es la lista de la persona, el principal primero; vacía, el de Aunori y el inglés. Lo que se sabe
de cada idioma está en plantillas/asistente/idiomas.json y en su copia personal: agregar uno no toca este código.
Un reconocedor que adivina el idioma (Parakeet) a veces escribe en otro: aquí se nota, para intentarlo otra vez
o no hacerle caso, en vez de contestar algo que nadie dijo.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Any

from . import idioma

_SABE: dict[str, Any] = {"clave": None, "datos": {}}


def _plano(s: str) -> list[str]:
    s = "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")
    return re.findall(r"[^\W\d_]+", s)


def sabidos() -> dict[str, dict[str, Any]]:
    """Los idiomas que hay, con sus palabras; los propios completan o corrigen los de fábrica."""
    from . import asistente
    rutas = (asistente._fabrica() / "idiomas.json", asistente._personal() / "idiomas.json")
    clave = tuple((str(r), r.stat().st_mtime_ns if r.exists() else 0) for r in rutas)
    if _SABE["clave"] != clave:
        datos: dict[str, dict[str, Any]] = {}
        for r in rutas:
            for cod, d in asistente._leer_json(r).items():
                if isinstance(d, dict):
                    datos.setdefault(cod, {}).update({k: set(str(v).split()) if k in ("comunes", "cuelgan", "pregunta", "ruidos") else v
                                                      for k, v in d.items()})
        _SABE.update(clave=clave, datos=datos)
    return _SABE["datos"]


def mios(aj: dict[str, Any]) -> list[str]:
    """Los de la persona, el principal primero."""
    o = aj.get("oido") or {}
    lista = o.get("idiomas")
    if isinstance(lista, list):
        lista = list(dict.fromkeys(str(x) for x in lista if x))
        if lista:
            return lista
    if o.get("idioma"):                              # el ajuste de antes, de uno solo
        return [str(o["idioma"])]
    return list(dict.fromkeys((idioma.activo(), "en")))


def nombre(cod: str) -> str:
    return str((sabidos().get(cod) or {}).get("nombre") or cod)


def comunes(lista: list[str]) -> set[str]:
    return set().union(*((sabidos().get(c) or {}).get("comunes", set()) for c in lista))


def _de_su_alfabeto(letra: str, cod: str) -> bool:
    d = sabidos().get(cod) or {}
    if d.get("alfabeto"):
        return re.fullmatch(f"[{d['alfabeto']}]", letra) is not None
    return "a" <= letra <= "z" or letra in str(d.get("letras") or "")


def cual(texto: str, lista: list[str]) -> str:
    """En cuál de esos idiomas está: el que más palabras suyas tiene; si ninguno se nota, el principal."""
    palabras, sabe = _plano(texto), sabidos()
    cuenta = {c: sum(p in (sabe.get(c) or {}).get("comunes", ()) for p in palabras) for c in lista}
    return max(lista, key=lambda c: (cuenta[c], -lista.index(c))) if lista else ""


def ajeno(texto: str, lista: list[str]) -> bool:
    """¿Quedó en un idioma que no es de esos? Ante la duda, no: un nombre raro o una sola palabra no bastan."""
    sabe = sabidos()
    if not lista or any(c not in sabe for c in lista):
        return False                                 # de alguno no se sabe nada: no hay con qué juzgar
    letras = [c for c in texto.lower() if c.isalpha()]
    if not letras:
        return False
    raras = [c for c in letras if not any(_de_su_alfabeto(c, m) for m in lista)]
    if any("LATIN" not in unicodedata.name(c, "") for c in raras):      # 十, ж: ni siquiera es su escritura
        return True
    palabras = _plano(texto)
    cuenta = {c: sum(p in d.get("comunes", ()) for p in palabras) for c, d in sabe.items()}
    suyas = max(cuenta[c] for c in lista)
    otras = max((n for c, n in cuenta.items() if c not in lista), default=0)
    if raras and not suyas:
        return True
    return otras >= 2 and otras > suyas + (0 if raras else 1)


def a_medias(texto: str, lista: list[str]) -> bool:
    """¿Se quedó a media frase? «Pon música de…», «puedes abrir Zen y»: falta algo, hay que esperarla."""
    t = texto.strip()
    if not t or t.endswith("?"):
        return False
    if t.endswith(("…", "...", ",", "-", "—")):
        return True
    d = sabidos().get(cual(t, lista)) or {}
    p = _plano(t)
    # «a 1.6» termina en un número: ya está completa
    return len(p) >= 2 and p[-1] in d.get("cuelgan", ()) and not re.search(r"\d\W*$", t)


def solo_ruido(texto: str, lista: list[str]) -> bool:
    """«Eh», «mmm», «ay»: suena a voz, pero no dice nada."""
    p, sabe = _plano(texto), sabidos()
    return not p or all(any(x in (sabe.get(c) or {}).get("ruidos", ()) for c in lista) for x in p)


def pregunta(texto: str, lista: list[str]) -> bool:
    p, sabe = _plano(texto), sabidos()
    return "?" in texto or bool(p) and any(p[0] in (sabe.get(c) or {}).get("pregunta", ()) for c in lista)
